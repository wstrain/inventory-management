<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <!-- Budget control -->
    <div class="card budget-card">
      <div class="budget-header">
        <label for="restocking-budget" class="budget-label">{{ t('restocking.budget') }}</label>
        <div class="budget-value">{{ formattedBudget }}</div>
      </div>
      <input
        id="restocking-budget"
        v-model.number="budget"
        type="range"
        min="0"
        max="50000"
        step="500"
        class="budget-slider"
        :aria-valuetext="formattedBudget"
      />
      <div class="budget-scale">
        <span>{{ formatMoney(0) }}</span>
        <span>{{ formatMoney(50000) }}</span>
      </div>
    </div>

    <!-- Status messages -->
    <div v-if="orderResult" class="banner banner-success" role="status">
      {{ t('restocking.orderPlaced', { orderNumber: orderResult.orderNumber, date: orderResult.date }) }}
    </div>
    <div v-if="orderError" class="banner banner-error" role="alert">{{ orderError }}</div>
    <div v-if="loadError" class="banner banner-error" role="alert">{{ loadError }}</div>

    <!-- Initial load: nothing to show yet -->
    <div v-if="!hasLoaded && loading" class="loading">{{ t('restocking.loading') }}</div>

    <template v-else-if="hasLoaded">
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ summary.totalCost === null ? '-' : formatTotal(summary.totalCost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ summary.remainingBudget === null ? '-' : formatTotal(summary.remainingBudget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.leadTime') }}</div>
          <div class="stat-value">{{ summary.leadTimeDays === null ? '-' : t('restocking.leadTimeDays', { days: summary.leadTimeDays }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="!canPlaceOrder"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <!-- Previous table stays visible but dimmed while a refresh is in flight -->
        <div class="table-container" :class="{ 'is-stale': loading }" :aria-busy="loading">
          <table class="restocking-table">
            <thead>
              <tr>
                <th class="col-sku">{{ t('restocking.columns.sku') }}</th>
                <th class="col-name">{{ t('restocking.columns.name') }}</th>
                <th class="col-trend">{{ t('restocking.columns.trend') }}</th>
                <th class="num">{{ t('restocking.columns.forecast') }}</th>
                <th class="num">{{ t('restocking.columns.onHand') }}</th>
                <th class="num">{{ t('restocking.columns.shortfall') }}</th>
                <th class="num">{{ t('restocking.columns.unitCost') }}</th>
                <th class="num">{{ t('restocking.columns.quantity') }}</th>
                <th class="num">{{ t('restocking.columns.lineTotal') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="items.length === 0">
                <td colspan="9" class="empty-cell">{{ t('restocking.noRecommendations') }}</td>
              </tr>
              <!-- sku is unique per product, so it is used as the key instead of the index -->
              <tr v-for="item in items" :key="item.sku">
                <td class="col-sku"><strong>{{ item.sku }}</strong></td>
                <td class="col-name">{{ translateProductName(item.name) }}</td>
                <td class="col-trend">
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td class="num">{{ item.forecasted_demand.toLocaleString() }}</td>
                <td class="num">{{ item.quantity_on_hand.toLocaleString() }}</td>
                <td class="num">{{ item.shortfall.toLocaleString() }}</td>
                <td class="num">{{ formatUnitCost(item.unit_cost) }}</td>
                <td class="num">{{ item.quantity.toLocaleString() }}</td>
                <td class="num"><strong>{{ formatTotal(item.line_total) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

// Delay before a budget change triggers a request, so dragging the slider does not fire one request per step
const DEBOUNCE_MS = 300

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const budget = ref(10000)
    const items = ref([])
    const summary = ref({ totalCost: null, remainingBudget: null, leadTimeDays: null })
    // Budget the currently displayed items were computed for (may lag behind the slider while debouncing)
    const recommendedBudget = ref(null)
    const loading = ref(false)
    const hasLoaded = ref(false)
    const loadError = ref(null)
    const submitting = ref(false)
    const orderResult = ref(null)
    const orderError = ref(null)

    let debounceTimer = null
    // Stale-response guard: every request takes a new id, and only the latest id may update state.
    // This prevents an older, slower response from overwriting results of a newer budget.
    let latestRequestId = 0

    const formatMoney = (amount) => formatCurrency(amount, currentCurrency.value)

    const formattedBudget = computed(() => formatMoney(budget.value))

    // Unit costs and order totals can have cents, so keep two decimals (JPY formatting ignores decimals).
    // Whole-dollar rounding made the totals look like they exceed the budget (e.g. $8,618 + $1,383 > $10,000).
    const formatUnitCost = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)
    const formatTotal = formatUnitCost

    const canPlaceOrder = computed(() =>
      items.value.length > 0 && !loading.value && !submitting.value
    )

    const formatDeliveryDate = (isoString) => {
      const date = new Date(isoString)
      // Validate before formatting, otherwise an invalid date renders as "Invalid Date"
      if (isNaN(date.getTime())) return '-'
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return date.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    const fetchRecommendations = async (requestedBudget) => {
      const requestId = ++latestRequestId
      loading.value = true
      loadError.value = null
      try {
        const data = await api.getRestockingRecommendations(requestedBudget)
        // A newer request has started; discard this response
        if (requestId !== latestRequestId) return
        items.value = data.items
        summary.value = {
          totalCost: data.total_cost,
          remainingBudget: data.remaining_budget,
          leadTimeDays: data.lead_time_days
        }
        recommendedBudget.value = requestedBudget
        hasLoaded.value = true
      } catch (err) {
        if (requestId !== latestRequestId) return
        loadError.value = t('restocking.loadFailed')
        console.error('Failed to load restocking recommendations:', err)
      } finally {
        // Only the latest request controls the loading flag
        if (requestId === latestRequestId) loading.value = false
      }
    }

    // Debounced reload on budget change; any previous success or error message no longer applies
    watch(budget, (newBudget) => {
      orderResult.value = null
      orderError.value = null
      // Restart the timer on every change so only the settled value sends a request
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(() => fetchRecommendations(newBudget), DEBOUNCE_MS)
    })

    const placeOrder = async () => {
      if (!canPlaceOrder.value) return
      submitting.value = true
      orderResult.value = null
      orderError.value = null
      // Send the budget the displayed items were computed for, not the slider value,
      // which may have moved since the last load and would not match these items
      const payload = {
        items: items.value.map(item => ({ sku: item.sku, quantity: item.quantity })),
        budget: recommendedBudget.value
      }
      try {
        const response = await api.placeRestockingOrder(payload)
        orderResult.value = {
          orderNumber: response.order_number,
          date: formatDeliveryDate(response.expected_delivery)
        }
        // Stock is unchanged server-side, but re-fetch so the table reflects the server's current state
        await fetchRecommendations(budget.value)
      } catch (err) {
        // FastAPI returns a string detail for business-rule rejections (HTTP 400); fall back otherwise
        const detail = err.response?.data?.detail
        orderError.value = typeof detail === 'string' ? detail : t('restocking.orderFailed')
        console.error('Failed to place restocking order:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(() => fetchRecommendations(budget.value))

    onUnmounted(() => clearTimeout(debounceTimer))

    return {
      t,
      budget,
      items,
      summary,
      loading,
      hasLoaded,
      loadError,
      submitting,
      orderResult,
      orderError,
      formattedBudget,
      formatMoney,
      formatUnitCost,
      formatTotal,
      canPlaceOrder,
      placeOrder,
      translateProductName
    }
  }
}
</script>

<style scoped>
/* Budget card reuses global .card (surface, border, radius-lg, shadow) */
.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-4);
  margin-bottom: var(--space-4);
}

.budget-label {
  font-size: 0.938rem;
  font-weight: 600;
  color: var(--color-text);
}

.budget-value {
  font-size: 2rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
  font-variant-numeric: tabular-nums;
}

.budget-slider {
  width: 100%;
  margin: var(--space-2) 0;
  cursor: pointer;
  accent-color: var(--color-primary);
}

.budget-slider:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 4px;
  border-radius: var(--space-1);
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  color: var(--color-text-muted);
  font-size: 0.813rem;
}

.banner {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-md);
  border: 1px solid;
  margin-bottom: var(--space-6);
  font-size: 0.938rem;
}

/* Success and error banner colors have no token; kept as-is */
.banner-success {
  background: #ecfdf5;
  border-color: #a7f3d0;
  color: #065f46;
}

.banner-error {
  background: #fef2f2;
  border-color: #fecaca;
  color: #991b1b;
}

/* Matches global .btn-primary; scoped because the template only carries .place-order-btn */
.place-order-btn {
  padding: var(--space-2) var(--space-4);
  border: 1px solid var(--color-primary);
  background: var(--color-primary);
  color: #ffffff;
  font-size: 0.875rem;
  font-weight: 600;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
  border-color: #1d4ed8;
}

/* Disabled stays clearly visible: muted fill, muted text, no pointer */
.place-order-btn:disabled {
  background: var(--color-border);
  border-color: var(--color-border);
  color: var(--color-text-muted);
  cursor: not-allowed;
}

.table-container {
  transition: opacity 0.2s ease;
}

.table-container.is-stale {
  opacity: 0.5;
}

/* Fixed layout needs a floor width; below it the global .table-container scrolls horizontally */
.restocking-table {
  table-layout: fixed;
  min-width: 960px;
}

.restocking-table th,
.restocking-table td {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.restocking-table .num {
  text-align: right;
}

.col-sku {
  width: 110px;
}

.col-name {
  width: 220px;
}

.col-trend {
  width: 120px;
}

.empty-cell {
  text-align: center;
  color: var(--color-text-muted);
  padding: var(--space-8) var(--space-2);
}

/* Narrow screens: stack the budget header and the action row */
@media (max-width: 640px) {
  .budget-value {
    font-size: 1.5rem;
  }

  .card-header {
    flex-direction: column;
    align-items: stretch;
    gap: var(--space-3);
  }

  .place-order-btn {
    width: 100%;
  }
}
</style>
