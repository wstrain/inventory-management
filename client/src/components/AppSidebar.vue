<template>
  <aside id="app-sidebar" class="sidebar" :class="{ 'is-open': open }">
    <div class="sidebar-brand">
      <h1 class="brand-name">{{ t('nav.companyName') }}</h1>
      <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
    </div>

    <nav class="sidebar-nav" :aria-label="t('nav.primary')">
      <ul class="nav-list">
        <li v-for="item in navItems" :key="item.to">
          <!-- Root uses exact-active-class so Overview is active only on "/" -->
          <router-link
            v-if="item.exact"
            :to="item.to"
            class="nav-link"
            active-class=""
            exact-active-class="active"
            :title="t(item.label)"
            :aria-label="t(item.label)"
          >
            <svg class="nav-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path :d="item.icon" />
            </svg>
            <span class="nav-label">{{ t(item.label) }}</span>
          </router-link>
          <router-link
            v-else
            :to="item.to"
            class="nav-link"
            active-class="active"
            :title="t(item.label)"
            :aria-label="t(item.label)"
          >
            <svg class="nav-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path :d="item.icon" />
            </svg>
            <span class="nav-label">{{ t(item.label) }}</span>
          </router-link>
        </li>
      </ul>
    </nav>

    <div class="sidebar-footer">
      <LanguageSwitcher />
      <ProfileMenu
        @show-profile-details="emit('show-profile-details')"
        @show-tasks="emit('show-tasks')"
      />
    </div>
  </aside>
</template>

<script setup>
import { useI18n } from '../composables/useI18n'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'

defineProps({
  open: { type: Boolean, default: false }
})
const emit = defineEmits(['show-profile-details', 'show-tasks'])

const { t } = useI18n()

// Icon paths use a 24x24 viewBox, stroke only.
const navItems = [
  { to: '/', label: 'nav.overview', exact: true, icon: 'M3 3h7v9H3zM14 3h7v5h-7zM14 12h7v9h-7zM3 16h7v5H3z' },
  { to: '/inventory', label: 'nav.inventory', icon: 'M21 8l-9-5-9 5 9 5 9-5zM3 8v8l9 5 9-5V8M12 13v8' },
  { to: '/orders', label: 'nav.orders', icon: 'M9 4h6a1 1 0 011 1v1H8V5a1 1 0 011-1zM8 6H6a1 1 0 00-1 1v13a1 1 0 001 1h12a1 1 0 001-1V7a1 1 0 00-1-1h-2M9 12h6M9 16h6' },
  { to: '/spending', label: 'nav.finance', icon: 'M12 2v20M17 6.5C16 5.5 14.2 5 12 5c-2.8 0-4.5 1.2-4.5 3s1.7 2.6 4.5 3.2 4.5 1.4 4.5 3.3-1.7 3-4.5 3c-2.2 0-4-.6-5-1.8' },
  { to: '/demand', label: 'nav.demandForecast', icon: 'M3 17l6-6 4 4 8-8M15 7h6v6' },
  { to: '/restocking', label: 'nav.restocking', icon: 'M21 12a9 9 0 01-15.5 6.2M3 12A9 9 0 0118.5 5.8M18.5 2v4h-4M5.5 22v-4h4' },
  { to: '/reports', label: 'nav.reports', icon: 'M14 3H6a1 1 0 00-1 1v16a1 1 0 001 1h12a1 1 0 001-1V8l-5-5zM14 3v5h5M9 13h6M9 17h6' }
]
</script>

<style scoped>
/*
 * No overflow on the sidebar container itself: the language and profile
 * popovers open to the right of the sidebar and would be clipped.
 * Scrolling is confined to .sidebar-nav instead.
 */
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--sidebar-border);
  z-index: var(--z-sidebar);
  min-width: 0;
}

.sidebar-brand {
  padding: var(--space-6) var(--space-4) var(--space-4);
  border-bottom: 1px solid var(--sidebar-border);
  min-width: 0;
}

.brand-name {
  font-size: 1.125rem;
  font-weight: 700;
  color: #ffffff;
  letter-spacing: -0.025em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-subtitle {
  display: block;
  margin-top: var(--space-1);
  font-size: 0.75rem;
  color: var(--sidebar-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-nav {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-4) var(--space-3);
}

.nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: 6px;
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: 0.938rem;
  font-weight: 500;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.nav-link:hover {
  background: var(--sidebar-hover-bg);
  color: #ffffff;
}

.nav-link.active {
  background: var(--sidebar-active-bg);
  color: var(--sidebar-active-text);
}

/* 3px accent bar on the active item */
.nav-link.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 6px;
  bottom: 6px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--sidebar-active-text);
}

.nav-link:focus-visible {
  outline: 2px solid var(--sidebar-active-text);
  outline-offset: 2px;
}

.nav-icon {
  flex-shrink: 0;
}

.nav-label {
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--sidebar-border);
}

/* Icon rail */
@media (max-width: 1023px) {
  .brand-subtitle,
  .nav-label {
    display: none;
  }

  .sidebar-brand {
    padding: var(--space-4) var(--space-2);
    text-align: center;
  }

  .brand-name {
    font-size: 0.75rem;
  }

  .nav-link {
    justify-content: center;
    padding: var(--space-3);
  }

  /* Collapse footer triggers to icon/avatar only */
  .sidebar-footer :deep(.language-label),
  .sidebar-footer :deep(.profile-name),
  .sidebar-footer :deep(.chevron) {
    display: none;
  }

  .sidebar-footer :deep(.language-button),
  .sidebar-footer :deep(.profile-button) {
    justify-content: center;
    width: 100%;
  }
}

/*
 * Off-canvas drawer. Layers: overlay (110) < drawer (120) < popovers (1000)
 * < modals (2000), so the drawer covers the page and overlay but never a modal.
 */
@media (max-width: 767px) {
  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: var(--sidebar-width);
    z-index: 120;
    transform: translateX(-100%);
    transition: transform 0.2s ease;
  }

  .sidebar.is-open {
    transform: translateX(0);
  }

  /* Restore full labels inside the drawer */
  .brand-subtitle,
  .nav-label {
    display: block;
  }

  .sidebar-brand {
    padding: var(--space-6) var(--space-4) var(--space-4);
    text-align: left;
  }

  .brand-name {
    font-size: 1.125rem;
  }

  .nav-link {
    justify-content: flex-start;
    padding: var(--space-2) var(--space-3);
  }

  .sidebar-footer :deep(.language-label),
  .sidebar-footer :deep(.profile-name),
  .sidebar-footer :deep(.chevron) {
    display: inline;
  }

  .sidebar-footer :deep(.language-button),
  .sidebar-footer :deep(.profile-button) {
    justify-content: flex-start;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sidebar {
    transition: none;
  }
}
</style>
