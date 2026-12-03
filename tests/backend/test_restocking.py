"""
Tests for restocking API endpoints.
"""
from datetime import datetime, timedelta
from statistics import median

import pytest

import main


@pytest.fixture(autouse=True)
def clear_restocking_orders():
    """Submitted orders live in a module-level list, so reset it around every test."""
    main.restocking_orders.clear()
    yield
    main.restocking_orders.clear()


def expected_lead_time_days(client):
    """Independently recompute the median delivery time from the orders API."""
    durations = []
    for order in client.get("/api/orders").json():
        if order["status"] == "Delivered" and order["actual_delivery"]:
            elapsed = datetime.fromisoformat(order["actual_delivery"]) - datetime.fromisoformat(order["order_date"])
            durations.append(elapsed.days)
    return round(median(durations))


class TestRestockingRecommendations:
    """Test suite for the restocking recommendations endpoint."""

    def test_get_recommendations_structure(self, client):
        """Test the response shape of the recommendations endpoint."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        assert response.status_code == 200

        data = response.json()
        for field in ["budget", "items", "total_cost", "remaining_budget", "lead_time_days"]:
            assert field in data
        assert len(data["items"]) > 0

        for item in data["items"]:
            for field in ["sku", "name", "trend", "forecasted_demand", "quantity_on_hand",
                          "shortfall", "unit_cost", "quantity", "line_total"]:
                assert field in item
            assert isinstance(item["quantity"], int)
            assert isinstance(item["unit_cost"], (int, float))

    @pytest.mark.parametrize("budget", [0, 1000, 5000, 20000, 50000])
    def test_recommendations_stay_within_budget(self, client, budget):
        """Test that the total never exceeds the budget and the totals are consistent."""
        data = client.get(f"/api/restocking/recommendations?budget={budget}").json()

        assert data["total_cost"] <= budget
        assert abs(data["total_cost"] + data["remaining_budget"] - budget) < 0.01
        assert abs(sum(i["line_total"] for i in data["items"]) - data["total_cost"]) < 0.01

    def test_zero_budget_recommends_nothing(self, client):
        """Test that a zero budget yields no items."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_larger_budget_never_recommends_fewer_items(self, client):
        """Test that raising the budget does not shrink the recommendation."""
        small = client.get("/api/restocking/recommendations?budget=5000").json()
        large = client.get("/api/restocking/recommendations?budget=50000").json()
        assert len(large["items"]) >= len(small["items"])

    def test_quantity_equals_shortfall(self, client):
        """Test that each recommended quantity covers forecast minus stock on hand."""
        data = client.get("/api/restocking/recommendations?budget=50000").json()

        for item in data["items"]:
            assert item["shortfall"] == item["forecasted_demand"] - item["quantity_on_hand"]
            assert item["shortfall"] > 0
            assert item["quantity"] == item["shortfall"]
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01

    def test_covered_items_are_not_recommended(self, client):
        """Test that items whose stock already covers the forecast are skipped."""
        # PSU-501 (420 on hand vs 252 forecast) and MTR-304 (40 on hand vs 35 forecast)
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        skus = [i["sku"] for i in data["items"]]
        assert "PSU-501" not in skus
        assert "MTR-304" not in skus

    def test_rising_trend_items_come_first(self, client):
        """Test that increasing-trend items are listed before stable ones."""
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        priority = {"increasing": 0, "stable": 1, "decreasing": 2}
        ranks = [priority[i["trend"]] for i in data["items"]]
        assert ranks == sorted(ranks)
        assert "increasing" in [i["trend"] for i in data["items"]]

    def test_item_that_does_not_fit_is_skipped_not_blocking(self, client):
        """Test that a too-expensive top item doesn't stop cheaper items from being picked."""
        everything = client.get("/api/restocking/recommendations?budget=1000000").json()["items"]
        top = everything[0]

        # Just under the top item's cost: it can't fit, but a cheaper item should still be chosen
        budget = top["line_total"] - 1
        data = client.get(f"/api/restocking/recommendations?budget={budget}").json()

        assert top["sku"] not in [i["sku"] for i in data["items"]]
        assert len(data["items"]) > 0
        assert data["total_cost"] <= budget

    def test_lead_time_matches_delivery_history(self, client):
        """Test that lead time is the median order-to-delivery time of delivered orders."""
        data = client.get("/api/restocking/recommendations?budget=1000").json()
        assert data["lead_time_days"] == expected_lead_time_days(client)

    def test_missing_budget_is_rejected(self, client):
        """Test that the budget parameter is required."""
        assert client.get("/api/restocking/recommendations").status_code == 422

    def test_negative_budget_is_rejected(self, client):
        """Test that a negative budget is rejected."""
        assert client.get("/api/restocking/recommendations?budget=-5").status_code == 422


class TestRestockingOrders:
    """Test suite for submitting and listing restocking orders."""

    def test_no_orders_initially(self, client):
        """Test that the order list starts empty."""
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_place_order_from_recommendations(self, client):
        """Test submitting exactly what the recommendations endpoint returned."""
        rec = client.get("/api/restocking/recommendations?budget=10000").json()
        payload = {
            "items": [{"sku": i["sku"], "quantity": i["quantity"]} for i in rec["items"]],
            "budget": 10000,
        }

        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert abs(order["total_cost"] - rec["total_cost"]) < 0.01
        assert order["lead_time_days"] == rec["lead_time_days"]

    def test_expected_delivery_is_created_plus_lead_time(self, client):
        """Test that expected delivery is the creation time plus the lead time."""
        payload = {"items": [{"sku": "FLT-405", "quantity": 10}], "budget": 1000}
        order = client.post("/api/restocking-orders", json=payload).json()

        created = datetime.fromisoformat(order["created_at"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert expected - created == timedelta(days=order["lead_time_days"])

    def test_submitted_order_appears_in_list(self, client):
        """Test that a submitted order is returned by the list endpoint."""
        payload = {"items": [{"sku": "FLT-405", "quantity": 10}], "budget": 1000}
        created = client.post("/api/restocking-orders", json=payload).json()

        orders = client.get("/api/restocking-orders").json()
        assert len(orders) == 1
        assert orders[0]["id"] == created["id"]
        assert orders[0]["items"][0]["sku"] == "FLT-405"

    def test_orders_listed_newest_first(self, client):
        """Test that the list is ordered newest first with incrementing numbers."""
        payload = {"items": [{"sku": "FLT-405", "quantity": 1}], "budget": 1000}
        client.post("/api/restocking-orders", json=payload)
        client.post("/api/restocking-orders", json=payload)

        numbers = [o["order_number"] for o in client.get("/api/restocking-orders").json()]
        assert numbers == ["RST-0002", "RST-0001"]

    def test_prices_come_from_server_not_client(self, client):
        """Test that a client-supplied unit cost is ignored."""
        payload = {
            "items": [{"sku": "FLT-405", "quantity": 10, "unit_cost": 0.01}],
            "budget": 1000,
        }
        order = client.post("/api/restocking-orders", json=payload).json()

        line = order["items"][0]
        assert line["unit_cost"] == 8.25
        assert abs(line["line_total"] - 82.5) < 0.01

    def test_order_over_budget_is_rejected(self, client):
        """Test that an order costing more than the budget returns 400."""
        payload = {"items": [{"sku": "MTR-304", "quantity": 100}], "budget": 100}
        response = client.post("/api/restocking-orders", json=payload)

        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking-orders").json() == []

    def test_unknown_sku_is_rejected(self, client):
        """Test that an unknown SKU returns 400."""
        payload = {"items": [{"sku": "NOPE-000", "quantity": 1}], "budget": 1000}
        response = client.post("/api/restocking-orders", json=payload)

        assert response.status_code == 400
        assert "NOPE-000" in response.json()["detail"]

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_non_positive_quantity_is_rejected(self, client, quantity):
        """Test that zero or negative quantities return 400."""
        payload = {"items": [{"sku": "FLT-405", "quantity": quantity}], "budget": 1000}
        assert client.post("/api/restocking-orders", json=payload).status_code == 400

    def test_empty_order_is_rejected(self, client):
        """Test that an order with no items returns 400."""
        assert client.post("/api/restocking-orders", json={"items": [], "budget": 1000}).status_code == 400

    def test_negative_budget_is_rejected(self, client):
        """Test that a negative budget on submit returns 400."""
        payload = {"items": [{"sku": "FLT-405", "quantity": 1}], "budget": -1}
        assert client.post("/api/restocking-orders", json=payload).status_code == 400

    def test_malformed_body_is_rejected(self, client):
        """Test that a body missing required fields returns 422."""
        assert client.post("/api/restocking-orders", json={"budget": 1000}).status_code == 422

    def test_restocking_orders_do_not_affect_sales_orders(self, client):
        """Test that submitting a restocking order leaves customer orders and the dashboard unchanged."""
        orders_before = len(client.get("/api/orders").json())
        dashboard_before = client.get("/api/dashboard/summary").json()

        payload = {"items": [{"sku": "FLT-405", "quantity": 10}], "budget": 1000}
        client.post("/api/restocking-orders", json=payload)

        assert len(client.get("/api/orders").json()) == orders_before
        assert client.get("/api/dashboard/summary").json() == dashboard_before
