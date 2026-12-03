# Shell template: sidebar layout for a Vue 3 root component

Adapt names, routes, and translation keys to the project. This is a starting skeleton, not a drop-in file. Keep the project's existing components (language switcher, profile menu, filter bar, modals) and move them; do not rewrite them.

## Template

```vue
<template>
  <div class="app-shell">
    <!-- Mobile-only top bar with the drawer toggle -->
    <header class="mobile-bar">
      <button
        class="icon-button"
        type="button"
        :aria-expanded="drawerOpen"
        aria-controls="app-sidebar"
        :aria-label="t('nav.openMenu')"
        @click="drawerOpen = !drawerOpen"
      >
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true">
          <path d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      </button>
      <span class="mobile-brand">{{ t('nav.companyName') }}</span>
    </header>

    <div v-if="drawerOpen" class="drawer-overlay" @click="drawerOpen = false"></div>

    <aside id="app-sidebar" class="sidebar" :class="{ open: drawerOpen }">
      <div class="sidebar-brand">
        <span class="brand-name">{{ t('nav.companyName') }}</span>
        <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
      </div>

      <nav class="sidebar-nav" :aria-label="t('nav.primary')">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          exact-active-class="active"
          :title="t(item.labelKey)"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path :d="item.icon" />
          </svg>
          <span class="nav-label">{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </aside>

    <div class="app-main">
      <FilterBar />
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <!-- Modals stay at the root so position: fixed covers the sidebar -->
    <ProfileDetailsModal :is-open="showProfileDetails" @close="showProfileDetails = false" />
    <TasksModal :is-open="showTasks" :tasks="tasks" @close="showTasks = false"
      @add-task="addTask" @delete-task="deleteTask" @toggle-task="toggleTask" />
  </div>
</template>
```

## Script additions

```js
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'

// Nav is data-driven so order, labels, and icons live in one place.
// Icon values are single SVG path strings (24x24 viewBox, stroke style).
const navItems = [
  { to: '/',           labelKey: 'nav.overview',       icon: 'M3 12l9-9 9 9M5 10v10h14V10' },
  { to: '/inventory',  labelKey: 'nav.inventory',      icon: 'M21 8l-9-5-9 5 9 5 9-5zM3 8v8l9 5 9-5V8' },
  // ...one entry per existing route, same order as the old top nav
]

const drawerOpen = ref(false)
const route = useRoute()

// Close the mobile drawer after navigating, otherwise it covers the new page
watch(() => route.path, () => { drawerOpen.value = false })

// Escape closes the drawer (keyboard users cannot click the overlay)
const onKeydown = (e) => { if (e.key === 'Escape') drawerOpen.value = false }
onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
```

Return `navItems`, `drawerOpen`, and anything else the template uses from `setup()` if the project uses the Options-style `setup()` return pattern.

## Global CSS skeleton (unscoped, in the root component)

```css
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  background: var(--color-bg);
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  padding: var(--space-6) var(--space-4);
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  overflow-y: auto;
  /* Below dropdowns (1000) and modals (2000), above page content */
  z-index: var(--z-sidebar);
}

.sidebar-brand { display: flex; flex-direction: column; gap: var(--space-1); padding: 0 var(--space-2); }
.brand-name { font-size: var(--text-lg); font-weight: 700; color: var(--color-text); letter-spacing: -0.02em; }
.brand-subtitle { font-size: var(--text-xs); color: var(--color-text-muted); }

.sidebar-nav { display: flex; flex-direction: column; gap: var(--space-1); }

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  font-weight: 500;
  text-decoration: none;
  transition: background 0.15s ease, color 0.15s ease;
}
.nav-item:hover { background: #f1f5f9; color: var(--color-text); }
.nav-item:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
.nav-item.active { background: var(--color-primary-soft); color: var(--color-primary); }
.nav-item.active::before {
  content: '';
  position: absolute;
  left: calc(var(--space-2) * -1);
  top: 20%;
  bottom: 20%;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--color-primary);
}
.nav-icon { flex-shrink: 0; }
/* Long labels in other locales must not wrap or push the icon around */
.nav-label { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.sidebar-footer {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}

/* min-width: 0 stops wide tables from stretching the grid column */
.app-main { min-width: 0; display: flex; flex-direction: column; }

.main-content {
  flex: 1;
  width: 100%;
  max-width: 1440px;
  margin: 0 auto;
  padding: var(--space-6) var(--space-8);
}

.mobile-bar, .drawer-overlay { display: none; }

/* Icon rail */
@media (max-width: 1023px) {
  .app-shell { grid-template-columns: var(--sidebar-width-collapsed) minmax(0, 1fr); }
  .sidebar-brand .brand-subtitle,
  .nav-label { display: none; }
  .nav-item { justify-content: center; }
  .main-content { padding: var(--space-4) var(--space-6); }
}

/* Off-canvas drawer */
@media (max-width: 767px) {
  .app-shell { grid-template-columns: minmax(0, 1fr); }
  .mobile-bar {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    position: sticky;
    top: 0;
    z-index: var(--z-sidebar);
    padding: var(--space-3) var(--space-4);
    background: var(--color-surface);
    border-bottom: 1px solid var(--color-border);
  }
  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    width: var(--sidebar-width);
    transform: translateX(-100%);
    transition: transform 0.2s ease;
    /* Above the mobile bar and overlay, still below dropdowns and modals */
    z-index: calc(var(--z-sidebar) + 2);
  }
  /* The drawer is wide again on mobile, so restore labels hidden by the icon rail rule */
  .sidebar .nav-label,
  .sidebar-brand .brand-subtitle { display: initial; }
  .sidebar .nav-item { justify-content: flex-start; }
  .sidebar.open { transform: translateX(0); }
  .drawer-overlay {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.4);
    z-index: calc(var(--z-sidebar) + 1);
  }
  .main-content { padding: var(--space-4); }
}
```

## Re-anchoring footer dropdowns

Components that dropped down from the top bar (profile menu, language switcher) need their popover to open upward and align to the left edge inside the sidebar:

```css
/* Was: top: calc(100% + 0.5rem); right: 0; */
.dropdown-menu {
  bottom: calc(100% + 0.5rem);
  top: auto;
  left: 0;
  right: auto;
  min-width: 100%;
  z-index: 1000; /* stays above the sidebar */
}
```

Check each popover's actual class name and width. On the icon rail the popover is wider than its trigger, so give it a fixed `min-width` instead of `100%` there.

## Filter bar and other sticky bars

```css
/* Was: top: 70px (the old top nav height). The nav is gone, so pin to the top of the content column. */
.filter-bar { position: sticky; top: 0; z-index: 90; }
```

Remove any `max-width` plus `margin: 0 auto` from the filter bar's inner container if `.main-content` already centers and constrains the page, or the bar and the page will not line up.
