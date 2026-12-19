<template>
	<v-app-bar
		flat
		:height="isMobile ? 64 : 56"
		:class="[
			'pos-navbar-enhanced elevation-2 pos-themed-card pos-theme-immediate',
			{ 'pos-navbar-enhanced--counter-grid': isCounterGrid },
			{ 'pos-navbar-enhanced--retail': isRetail },
			rtlClasses,
			isRtl ? 'rtl-app-bar' : 'ltr-app-bar',
			isMobile ? 'mobile-navbar' : 'desktop-navbar',
		]"
		:style="[rtlStyles, { flexDirection: isRtl ? 'row-reverse' : 'row' }]"
	>
		<!-- Brand Section (left in LTR, right in RTL) -->
		<div :class="['pos-navbar-brand-section', isRtl ? 'rtl-brand-section' : 'ltr-brand-section']">
			<v-app-bar-nav-icon
				ref="navIcon"
				@click="$emit('nav-click')"
				:aria-label="__('Toggle navigation drawer')"
				:size="isMobile ? 'default' : 'large'"
				:class="['pos-text-primary nav-icon', isRtl ? 'rtl-nav-icon' : 'ltr-nav-icon']"
			/>

			<v-img
				:src="branding.logo || posLogo"
				:alt="branding.name"
				:max-width="isMobile ? 24 : 32"
				:class="['pos-navbar-logo', isRtl ? 'rtl-logo' : 'ltr-logo']"
				loading="lazy"
			/>

			<v-toolbar-title
				@click="$emit('go-desk')"
				@keydown.enter="$emit('go-desk')"
				:class="[
					'text-h6 font-weight-bold text-primary pos-navbar-title',
					isRtl ? 'rtl-title' : 'ltr-title',
				]"
				style="cursor: pointer; text-decoration: none"
				tabindex="0"
				:aria-label="__('Go to Frappe Desk')"
				role="button"
			>
				<template v-if="isMobile">
					<span class="pos-navbar-title-compact">{{ branding.shortName }}</span>
				</template>
				<template v-else>
					<span class="pos-navbar-title-light">{{ branding.name }}</span>
				</template>
			</v-toolbar-title>
			<div v-if="isRetail && posProfile?.name" class="retail-register" data-testid="retail-register">
				<span class="retail-register__icon"><v-icon icon="mdi-storefront-outline" size="20" /></span>
				<span class="retail-register__copy">
					<span class="retail-register__name">{{ posProfile.name }}</span>
					<span class="retail-register__meta">
						<template v-if="openingShiftName">{{ openingShiftName }} · </template>{{
							openingShiftName ? __("Shift open") : __("No open shift")
						}}
					</span>
				</span>
			</div>
		</div>

		<v-spacer />

		<!-- Actions Section (right in LTR, left in RTL) -->
		<div :class="['pos-navbar-actions-section', isRtl ? 'rtl-actions-section' : 'ltr-actions-section']">
			<!-- Mobile: Show only essential items, others in menu -->
			<template v-if="isMobile">
				<!-- Always visible status indicator -->
				<slot name="status-indicator"></slot>

				<!-- Offline Invoices with higher priority on mobile -->
				<div
					:class="[
						'primary-actions-cluster mobile-primary-actions',
						isRtl ? 'rtl-primary-actions' : 'ltr-primary-actions',
					]"
				>
					<v-btn
						icon
						size="small"
						:class="[
							'offline-invoices-btn mobile-btn pos-themed-button',
							isRtl ? 'rtl-offline-btn' : 'ltr-offline-btn',
							{ 'has-pending': pendingInvoices > 0 },
						]"
						:aria-label="__('View invoice sync') + ` (${pendingInvoices})`"
						@click="$emit('show-offline-invoices')"
					>
						<v-badge v-if="pendingInvoices > 0" :content="pendingInvoices" color="error" floating>
							<v-icon class="pos-text-primary">mdi-file-document-multiple-outline</v-icon>
						</v-badge>
						<v-icon v-else class="pos-text-primary">mdi-file-document-multiple-outline</v-icon>
						<v-tooltip activator="parent" location="bottom">
							{{ __("Invoice Sync") }} ({{ pendingInvoices }})
						</v-tooltip>
					</v-btn>

					<!-- Notification bell centered between offline invoices and menu -->
					<div class="notification-wrapper">
						<slot name="notification-bell"></slot>
					</div>

					<!-- Mobile Menu - contains all other items -->
					<div class="menu-wrapper">
						<slot name="menu"></slot>
					</div>
				</div>
			</template>

			<!-- Desktop: Show all items normally -->
			<template v-else>
				<div v-if="isRetail" class="retail-clock" data-testid="retail-clock" aria-live="off">
					<span>{{ retailDate }}</span>
					<span class="retail-clock__sep">/</span>
					<strong>{{ retailTime }}</strong>
				</div>
				<!-- Enhanced connectivity status indicator (kept outside info menu) -->
				<div class="gadget-wrapper status-gadget">
					<slot name="status-indicator"></slot>
				</div>

				<NavbarInfoGadgets
					:class="['info-gadgets-wrapper', isRtl ? 'rtl-info-gadgets' : 'ltr-info-gadgets']"
				>
					<!-- Cache Usage Meter -->
					<template #cache-usage-meter>
						<slot name="cache-usage-meter"></slot>
					</template>

					<!-- Database Usage Gadget -->
					<template #db-usage-gadget>
						<slot name="db-usage-gadget"></slot>
					</template>

					<!-- CPU Load Gadget -->
					<template #cpu-gadget>
						<slot name="cpu-gadget"></slot>
					</template>
				</NavbarInfoGadgets>

				<div :class="['profile-section', isRtl ? 'rtl-profile-section' : 'ltr-profile-section']">
					<v-chip
						v-if="cashierChipLabel"
						variant="outlined"
						:class="[
							'profile-chip cashier-chip pos-themed-card',
							isRtl ? 'rtl-profile-chip' : 'ltr-profile-chip',
						]"
						data-test="cashier-chip"
						tabindex="0"
						role="button"
						@click="$emit('open-employee-switch')"
						@keydown.enter="$emit('open-employee-switch')"
					>
						<v-icon
							:start="!isRtl"
							:end="isRtl"
							:class="['pos-text-primary', isRtl ? 'rtl-profile-icon' : 'ltr-profile-icon']"
						>
							mdi-account-switch-outline
						</v-icon>
						<span
							:class="[
								'profile-chip__content',
								isRtl ? 'rtl-profile-text' : 'ltr-profile-text',
							]"
						>
							<span class="pos-text-primary profile-chip__title">
								{{ cashierChipLabel }}
							</span>
							<span v-if="cashierChipMeta" class="profile-chip__meta">
								{{ cashierChipMeta }}
							</span>
						</span>
					</v-chip>
				</div>

				<div
					:class="[
						'primary-actions-cluster desktop-primary-actions',
						isRtl ? 'rtl-primary-actions' : 'ltr-primary-actions',
					]"
				>
					<v-btn
						icon
						:class="[
							'offline-invoices-btn pos-themed-button',
							isRtl ? 'rtl-offline-btn' : 'ltr-offline-btn',
							{ 'has-pending': pendingInvoices > 0 },
						]"
						:aria-label="__('View invoice sync') + ` (${pendingInvoices})`"
						:aria-describedby="'offline-invoices-tooltip'"
						@click="$emit('show-offline-invoices')"
						tabindex="0"
					>
						<v-badge v-if="pendingInvoices > 0" :content="pendingInvoices" color="error" floating>
							<v-icon class="pos-text-primary">mdi-file-document-multiple-outline</v-icon>
						</v-badge>
						<v-icon v-else class="pos-text-primary">mdi-file-document-multiple-outline</v-icon>
						<v-tooltip
							id="offline-invoices-tooltip"
							activator="parent"
							:location="isRtl ? 'bottom start' : 'bottom end'"
							:open-delay="500"
							:close-delay="200"
						>
							{{ __("Invoice Sync") }} ({{ pendingInvoices }})
						</v-tooltip>
					</v-btn>

					<!-- Notification bell between offline invoices and menu -->
					<div class="notification-wrapper">
						<slot name="notification-bell"></slot>
					</div>

					<!-- Menu component slot -->
					<div class="menu-wrapper">
						<slot name="menu"></slot>
					</div>
				</div>
			</template>
		</div>

		<!-- Glass Morphism Loading Bar -->
		<transition name="loading-fade">
			<div v-if="loadingActive" class="loading-container">
				<div class="glass-card">
					<span class="loading-message">{{ loadingMessage }}</span>
					<div v-if="!loadingIndeterminate" class="progress-badge">{{ loadingProgress }}%</div>
				</div>
				<v-progress-linear
					:model-value="loadingProgress"
					:indeterminate="loadingIndeterminate"
					color="primary"
					height="4"
					absolute
					location="bottom"
					class="glass-progress"
				/>
			</div>
		</transition>
	</v-app-bar>
</template>

<script>
import { useRtl } from "../../composables/core/useRtl";
import { resolvePosBranding } from "../../config/branding";
import { isCounterGridTemplate, isRetailTemplate } from "../../utils/posUiTemplate";
import { useUIStore } from "../../stores/uiStore";
import posLogo from "../pos/pos.png";
import NavbarInfoGadgets from "./NavbarInfoGadgets.vue";

export default {
	name: "NavbarAppBar",
	components: {
		NavbarInfoGadgets,
	},
	setup() {
		const { isRtl, rtlStyles, rtlClasses } = useRtl();
		return {
			isRtl,
			rtlStyles,
			rtlClasses,
			posLogo,
		};
	},
	data() {
		return {
			windowWidth: window.innerWidth,
			retailNow: new Date(),
			retailClockTimer: null,
			resizeRafId: null,
		};
	},
	mounted() {
		this.updateWindowWidth();
		window.addEventListener("resize", this.updateWindowWidth, { passive: true });
		this.$el.addEventListener("keydown", this.handleKeyboardNavigation, { passive: false });
	},
	beforeUnmount() {
		if (this.retailClockTimer) window.clearInterval(this.retailClockTimer);
		window.removeEventListener("resize", this.updateWindowWidth);
		if (this.$el && this.$el.removeEventListener) {
			this.$el.removeEventListener("keydown", this.handleKeyboardNavigation);
		}
		if (this.resizeRafId) {
			cancelAnimationFrame(this.resizeRafId);
			this.resizeRafId = null;
		}
	},
	watch: {
		isRetail: {
			immediate: true,
			handler(active) {
				if (this.retailClockTimer) window.clearInterval(this.retailClockTimer);
				this.retailClockTimer = active
					? window.setInterval(() => { this.retailNow = new Date(); }, 20000)
					: null;
			},
		},
		branding: {
			handler(value) {
				if (typeof document !== "undefined") {
					document.title = value.name;
				}
			},
			deep: true,
			immediate: true,
		},
	},
	props: {
		posProfile: {
			type: Object,
			default: () => ({}),
		},
		pendingInvoices: {
			type: Number,
			default: 0,
		},
		loadingProgress: {
			type: Number,
			default: 0,
		},
		loadingActive: {
			type: Boolean,
			default: false,
		},
		loadingIndeterminate: {
			type: Boolean,
			default: false,
		},
		loadingMessage: {
			type: String,
			default: "Loading app data...",
		},
		cashierName: {
			type: String,
			default: "",
		},
	},
	computed: {
		branding() {
			return resolvePosBranding(this.posProfile);
		},
		appBarColor() {
			return this.$theme.isDark ? this.$vuetify.theme.themes.dark.colors.surface : "white";
		},

		displayName() {
			// Show POS profile name if available, otherwise show user name
			if (this.posProfile && this.posProfile.name) {
				return this.posProfile.name;
			}

			// Fallback to Frappe user
			if (frappe.session && frappe.session.user_fullname) {
				return frappe.session.user_fullname;
			}

			if (frappe.session && frappe.session.user) {
				return frappe.session.user;
			}

			return "User";
		},

		cashierChipLabel() {
			return this.cashierName || this.displayName;
		},

		cashierChipMeta() {
			if (!this.cashierName) {
				return "";
			}

			if (this.displayName && this.displayName !== this.cashierName) {
				return this.displayName;
			}

			return "";
		},

		// Mobile breakpoint detection
		isMobile() {
			return this.windowWidth < 768;
		},

		isTablet() {
			return this.windowWidth >= 768 && this.windowWidth < 1024;
		},

		isDesktop() {
			return this.windowWidth >= 1024;
		},

		isRetail() {
			return isRetailTemplate(this.posProfile, this.windowWidth);
		},
		openingShiftName() {
			return String(useUIStore().posOpeningShift?.name || "");
		},
		retailDate() {
			return this.retailNow.toLocaleDateString(undefined, {
				weekday: "short",
				day: "numeric",
				month: "short",
			});
		},
		retailTime() {
			return this.retailNow.toLocaleTimeString(undefined, {
				hour: "2-digit",
				minute: "2-digit",
				hour12: false,
			});
		},
		isCounterGrid() {
			return isCounterGridTemplate(this.posProfile, this.windowWidth);
		},
	},

	methods: {
		updateWindowWidth() {
			if (this.resizeRafId) {
				cancelAnimationFrame(this.resizeRafId);
			}
			this.resizeRafId = requestAnimationFrame(() => {
				this.windowWidth = window.innerWidth;
			});
		},

		// Enhanced accessibility helper
		handleKeyboardNavigation(event) {
			if (event.key === "Tab") {
				// Ensure proper tab order
				const focusableElements = this.$el.querySelectorAll(
					'button, [tabindex="0"], [role="button"]',
				);
				if (focusableElements.length > 0) {
					// Tab navigation is handled by browser, just ensure visibility
					this.$nextTick(() => {
						const activeElement = document.activeElement;
						if (activeElement && this.$el.contains(activeElement)) {
							activeElement.scrollIntoView({
								block: "nearest",
								inline: "nearest",
							});
						}
					});
				}
			}
		},
	},
	emits: ["nav-click", "go-desk", "show-offline-invoices", "open-employee-switch"],
};
</script>

<style scoped>
/* Enhanced Navbar Styling */
.pos-navbar-enhanced {
	background-image: none !important;
	background-color: var(--pos-bg-primary) !important;
	border-bottom: 1px solid var(--pos-border) !important;
	box-shadow: var(--pos-elevation-1) !important;
	backdrop-filter: blur(14px);
	transition:
		border-color 160ms ease,
		box-shadow 160ms ease;
	padding-bottom: 2px !important;
	overflow: visible !important;
	color: var(--pos-text-primary) !important;
}

.pos-navbar-enhanced--counter-grid {
	background: #09253d !important;
	background-image: none !important;
	border-bottom: 2px solid #38bdf8 !important;
	box-shadow: 0 3px 0 rgba(5, 20, 34, 0.38) !important;
	color: #ffffff !important;
}

.pos-navbar-enhanced--counter-grid .pos-navbar-title-light,
.pos-navbar-enhanced--counter-grid .pos-navbar-title-compact {
	color: #ffffff !important;
}

.pos-navbar-enhanced--counter-grid .pos-navbar-title-bold {
	color: #39a0ff !important;
}

.pos-navbar-enhanced--counter-grid .nav-icon,
.pos-navbar-enhanced--counter-grid .offline-invoices-btn,
.pos-navbar-enhanced--counter-grid .profile-chip {
	background: #102f4a !important;
	border: 1px solid #315773 !important;
	border-radius: 5px !important;
	box-shadow: none !important;
	color: #ffffff !important;
}

.pos-navbar-enhanced--counter-grid .profile-chip__meta {
	color: #c4d4e1 !important;
}

.pos-navbar-enhanced--counter-grid .pos-text-primary,
.pos-navbar-enhanced--counter-grid .v-icon.pos-text-primary,
.pos-navbar-enhanced--counter-grid .mdi-menu-down,
.pos-navbar-enhanced--counter-grid .v-icon--end.pos-text-primary {
	color: #eaf6ff !important;
}

.pos-navbar-enhanced--counter-grid :deep(.status-btn-enhanced),
.pos-navbar-enhanced--counter-grid :deep(.notification-bell-trigger),
.pos-navbar-enhanced--counter-grid :deep(.menu-btn-compact) {
	background: #102f4a !important;
	border: 1px solid #315773 !important;
	border-radius: 5px !important;
	box-shadow: none !important;
	color: #ffffff !important;
}

.pos-navbar-enhanced--counter-grid :deep(.status-title-inline),
.pos-navbar-enhanced--counter-grid :deep(.menu-btn-compact .v-btn__content),
.pos-navbar-enhanced--counter-grid :deep(.notification-bell-trigger .v-icon),
.pos-navbar-enhanced--counter-grid :deep(.menu-btn-compact .v-icon) {
	color: #ffffff !important;
}

/* RTL/LTR App Bar Layout */
.rtl-app-bar {
	direction: rtl;
}

.ltr-app-bar {
	direction: ltr;
}

/* Brand Section Styling */
.pos-navbar-brand-section {
	display: flex;
	align-items: center;
	gap: 12px;
	flex-direction: row;
	/* Default to normal row */
	flex: 1 1 auto;
	min-width: 0;
	max-width: 100%;
}

.pos-navbar-title-compact {
	font-weight: 600;
	font-size: 1.05rem;
	letter-spacing: 0.03em;
}

.rtl-brand-section {
	flex-direction: row-reverse;
}

.ltr-brand-section {
	flex-direction: row;
	/* Explicit normal row for LTR */
}

/* Actions Section Styling */
.pos-navbar-actions-section {
	display: flex;
	align-items: center;
	gap: 8px;
	flex-direction: row;
	/* Default to normal row */
	min-width: 0;
}

.rtl-actions-section {
	flex-direction: row-reverse;
}

.ltr-actions-section {
	flex-direction: row;
	/* Explicit normal row for LTR */
}

.primary-actions-cluster {
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 8px;
	flex-shrink: 0;
	min-width: 0;
}

.mobile-primary-actions {
	gap: 6px;
}

.rtl-primary-actions {
	flex-direction: row-reverse;
}

.ltr-primary-actions {
	flex-direction: row;
}

.primary-actions-cluster .offline-invoices-btn,
.primary-actions-cluster .notification-wrapper,
.primary-actions-cluster .menu-wrapper {
	order: 0;
}

.notification-wrapper,
.menu-wrapper {
	display: flex;
	align-items: center;
	justify-content: center;
}

/* LTR Actions ordering for proper sequence */
.status-gadget {
	order: 1;
}

.ltr-info-gadgets {
	order: 2;
}

.ltr-actions-section .profile-section {
	order: 3;
}

.ltr-actions-section .primary-actions-cluster {
	order: 4;
}

/* RTL adjustments for gadgets - reverse the order */
.rtl-info-gadgets {
	order: 4;
}

.rtl-actions-section .profile-section {
	order: 3;
}

.rtl-actions-section .primary-actions-cluster {
	order: 1;
}

.pos-navbar-enhanced:hover {
	box-shadow: var(--pos-elevation-1) !important;
}

/* Logo Styling */
.pos-navbar-logo {
	transition: transform 160ms ease;
}

.rtl-logo {
	margin-left: 12px;
	margin-right: 0;
}

.ltr-logo {
	margin-right: 12px;
	margin-left: 0;
	order: 0;
}

.pos-navbar-logo:hover {
	transform: scale(1.02);
}

@media (max-width: 960px) {
	.pos-navbar-brand-section {
		gap: 8px;
		min-width: 0;
	}
	.pos-navbar-actions-section {
		gap: 6px;
	}
}

@media (max-width: 768px) {
	.mobile-navbar .pos-navbar-brand-section {
		flex: 1;
	}
	.mobile-navbar .pos-navbar-actions-section {
		gap: 4px;
	}
	.pos-navbar-title-compact {
		max-width: 100%;
		overflow: hidden;
		text-overflow: ellipsis;
	}
}

@media (max-width: 600px) {
	.pos-navbar-title {
		font-size: 1rem !important;
	}
	.nav-icon {
		margin-inline-end: 0;
	}
}

/* Brand Title Styling */
.pos-navbar-title {
	text-decoration: none !important;
	border-bottom: none !important;
	transition: color 160ms ease;
	white-space: nowrap;
	overflow: hidden !important;
	text-overflow: ellipsis;
	display: flex;
	align-items: center;
	min-width: 0;
	max-width: 100%;
	flex: 1 1 auto;
	/* Use same blue as Menu button - matching gradient blue */
	color: var(--pos-primary) !important;
}

.pos-navbar-title:hover {
	text-decoration: none !important;
	opacity: 0.8;
}

.rtl-title {
	text-align: right;
	order: -1;
	/* Moves title before logo in RTL */
	flex-direction: row-reverse;
}

.ltr-title {
	text-align: left;
	order: 0;
	/* Normal order in LTR */
	flex-direction: row;
}

/* Title Text Styling */
.pos-navbar-title-light {
	font-weight: 500 !important;
	letter-spacing: 0.5px;
	margin-right: 2px;
	display: inline-block;
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
}

.pos-navbar-title-bold {
	font-weight: 750 !important;
	letter-spacing: 0.25px;
	display: inline-block;
	white-space: nowrap;
	overflow: hidden;
	text-overflow: ellipsis;
}

/* RTL Title Spacing */
.rtl-title .pos-navbar-title-light {
	margin-left: 2px;
	margin-right: 0;
}

.rtl-title .pos-navbar-title-bold {
	margin-right: 2px;
	margin-left: 0;
}

/* Navigation Icon - Elite Style */
.nav-icon {
	border-radius: var(--pos-radius-sm);
	padding: 8px;
	transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
	min-width: 40px;
	min-height: 40px;
	color: var(--pos-primary) !important;
	background: var(--pos-primary-container) !important;
	border: 1px solid var(--pos-border-light);
}

.nav-icon:hover {
	background: color-mix(in srgb, var(--pos-primary-container) 82%, var(--pos-primary)) !important;
	color: var(--pos-primary-variant) !important;
	border-color: var(--pos-primary);
	transform: translateY(-1px);
	box-shadow: var(--pos-elevation-1);
}

.rtl-nav-icon {
	order: 3;
	/* Last in brand section for RTL */
}

.ltr-nav-icon {
	order: 0;
	/* Normal order for LTR */
}

/* Gadget Wrapper Styling for Consistency */
.gadget-wrapper {
	display: flex;
	align-items: center;
	min-height: 40px;
	transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.gadget-wrapper:empty {
	display: none;
}

/* Profile Section */
.profile-section {
	margin: 0;
	order: 2;
	/* Second to last in actions section */
}

.profile-chip {
	color: var(--pos-primary) !important;
	border-color: var(--pos-border) !important;
	background: var(--pos-surface-muted) !important;
}

.rtl-profile-section {
	order: 2;
}

.ltr-profile-section {
	order: 2;
}

.profile-chip {
	font-weight: 500;
	padding: 8px 16px;
	border-radius: var(--pos-radius-sm);
	transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
	display: flex;
	align-items: center;
	gap: 8px;
}

.profile-chip__content {
	display: flex;
	flex-direction: column;
	gap: 1px;
	min-width: 0;
}

.profile-chip__title {
	font-weight: 600;
	line-height: 1.1;
}

.profile-chip__meta {
	font-size: 0.72rem;
	line-height: 1.1;
	color: var(--pos-text-secondary);
	white-space: nowrap;
}

.profile-chip:hover {
	transform: translateY(-1px);
	background: var(--pos-primary-container) !important;
	border-color: var(--pos-primary) !important;
	box-shadow: var(--pos-elevation-1);
}

/* RTL Profile Chip Styling */
.rtl-profile-chip {
	flex-direction: row-reverse;
	text-align: right;
}

.ltr-profile-chip {
	flex-direction: row;
	text-align: left;
}

/* Profile Icon Positioning */
.rtl-profile-icon {
	margin-left: 8px;
	margin-right: 0;
	order: 2;
}

.ltr-profile-icon {
	margin-right: 8px;
	margin-left: 0;
	order: 0;
	/* Keep normal order for LTR */
}

/* Profile Text Positioning */
.rtl-profile-text {
	order: 1;
	text-align: right;
	margin-right: 4px;
}

.ltr-profile-text {
	order: 0;
	/* Keep normal order for LTR */
	text-align: left;
	margin-left: 4px;
}

/* Override Vuetify's default chip styles for better RTL spacing */
.rtl-profile-chip :deep(.v-chip__content) {
	flex-direction: row-reverse;
	gap: 8px;
}

.ltr-profile-chip :deep(.v-chip__content) {
	flex-direction: row;
	gap: 8px;
}

/* Force proper icon spacing in Vuetify chips */
.rtl-profile-chip :deep(.v-icon) {
	margin-left: 6px !important;
	margin-right: 0 !important;
}

.ltr-profile-chip :deep(.v-icon) {
	margin-right: 6px !important;
	margin-left: 0 !important;
}

/* Offline Invoices Button Enhancement - Elite Style */
.offline-invoices-btn {
	position: relative;
	transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
	padding: 4px;
	min-width: 40px;
	min-height: 40px;
	background: var(--pos-primary-container) !important;
	border: 1px solid var(--pos-border-light);
	border-radius: var(--pos-radius-sm);
}

.offline-invoices-btn .pos-text-primary {
	color: var(--pos-primary) !important;
}

/* Elite styling for navbar text and icons */
.pos-navbar-enhanced .pos-text-primary {
	color: var(--pos-primary) !important;
}

/* Ensure profile text and icons use elite colors */
.profile-chip .pos-text-primary,
.profile-chip .ltr-profile-text,
.profile-chip .rtl-profile-text {
	color: var(--pos-primary) !important;
	font-weight: 500;
}

/* Navbar icons with refined styling */
.pos-navbar-enhanced .v-icon.pos-text-primary,
.pos-navbar-enhanced .mdi-menu-down,
.pos-navbar-enhanced .v-icon--end.pos-text-primary {
	color: var(--pos-primary) !important;
	transition: color 0.25s ease;
}

.pos-navbar-enhanced .v-icon.pos-text-primary:hover {
	color: var(--pos-primary-variant) !important;
}

.rtl-offline-btn {
	order: 3;
	/* Last in actions section for RTL */
}

.ltr-offline-btn {
	order: 3;
	/* Last in actions section for LTR */
}

.offline-invoices-btn:hover {
	transform: translateY(-1px);
	background: rgba(25, 118, 210, 0.12) !important;
	border-color: rgba(25, 118, 210, 0.2);
	box-shadow: 0 4px 12px rgba(25, 118, 210, 0.15);
}

.offline-invoices-btn:hover .pos-text-primary {
	color: #1565c0 !important;
}

.offline-invoices-btn.has-pending {
	animation: pulse 2s infinite;
}

@keyframes pulse {
	0% {
		box-shadow: 0 0 0 0 rgba(244, 67, 54, 0.4);
	}

	70% {
		box-shadow: 0 0 0 10px rgba(244, 67, 54, 0);
	}

	100% {
		box-shadow: 0 0 0 0 rgba(244, 67, 54, 0);
	}
}

/* ===== GLASS MORPHISM LOADING BAR ===== */
.loading-container {
	position: absolute;
	bottom: 0;
	left: 0;
	right: 0;
	z-index: 1000;
}

.glass-card {
	position: absolute;
	top: -40px;
	left: 12px;
	right: 12px;
	display: flex;
	justify-content: space-between;
	align-items: center;
	padding: 8px 16px;

	/* Glass morphism effect */
	background: color(from Canvas r g b / 0.8);
	backdrop-filter: blur(20px);
	border-radius: 12px;
	border: 1px solid color(from Canvas r g b / 0.1);

	/* System shadows */
	box-shadow:
		0 8px 32px color(from CanvasText r g b / 0.1),
		0 1px 0 color(from Canvas r g b / 0.5) inset;
}

.loading-message {
	font-size: 12px;
	font-weight: 500;
	color: AccentColor;
	flex: 1;
}

.progress-badge {
	font-size: 11px;
	font-weight: 600;
	color: Canvas;
	background: AccentColor;
	padding: 2px 8px;
	border-radius: 8px;
	min-width: 32px;
	text-align: center;
}

.glass-progress {
	border-radius: 0 !important;
	backdrop-filter: blur(10px);
}

.glass-progress :deep(.v-progress-linear__background) {
	background: color(from CanvasText r g b / 0.1) !important;
}

.glass-progress :deep(.v-progress-linear__determinate) {
	background: AccentColor !important;
	box-shadow: 0 0 12px color(from AccentColor r g b / 0.3);
}

/* Smooth transitions */
.loading-fade-enter-active,
.loading-fade-leave-active {
	transition: all 0.3s ease;
}

.loading-fade-enter-from {
	opacity: 0;
	transform: translateY(8px);
}

.loading-fade-leave-to {
	opacity: 0;
	transform: translateY(-4px);
}

/* Dark theme fallback for older browsers */
@media (prefers-color-scheme: dark) {
	.glass-card {
		background: rgba(30, 30, 30, 0.8);
		border-color: rgba(255, 255, 255, 0.1);
		box-shadow:
			0 8px 32px rgba(0, 0, 0, 0.2),
			0 1px 0 rgba(255, 255, 255, 0.1) inset;
	}

	.loading-message {
		color: var(--pos-primary);
	}

	.progress-badge {
		background: var(--pos-primary);
		color: var(--pos-text-primary);
	}
}

/* Mobile Navbar Styles */
.mobile-navbar {
	padding: 0 8px !important;
}

.mobile-navbar .pos-navbar-brand-section {
	gap: 8px;
	flex-shrink: 0;
}

.mobile-navbar .pos-navbar-logo {
	max-width: 28px !important;
}

.mobile-navbar .pos-navbar-title {
	font-size: 1rem !important;
}

.mobile-navbar .pos-navbar-title-light,
.mobile-navbar .pos-navbar-title-bold {
	font-size: 0.9rem !important;
}

.mobile-navbar .pos-navbar-actions-section {
	gap: 6px;
}

.mobile-navbar .mobile-btn {
	min-width: 36px !important;
	min-height: 36px !important;
	padding: 6px !important;
}

.mobile-navbar .nav-icon {
	min-width: 36px !important;
	min-height: 36px !important;
	padding: 6px !important;
}

/* Desktop Navbar Styles */
.desktop-navbar {
	padding: 0 16px 4px !important;
}

/* Enhanced mobile responsiveness */
@media (max-width: 480px) {
	.mobile-navbar {
		padding: 0 4px !important;
		height: 56px !important;
	}

	.mobile-navbar .pos-navbar-brand-section {
		gap: 6px;
	}

	.mobile-navbar .pos-navbar-logo {
		max-width: 24px !important;
	}

	.mobile-navbar .pos-navbar-title {
		font-size: 0.9rem !important;
	}

	.mobile-navbar .pos-navbar-title-light {
		display: none !important; /* Hide "POS" part on very small screens */
	}

	.mobile-navbar .mobile-btn,
	.mobile-navbar .nav-icon {
		min-width: 32px !important;
		min-height: 32px !important;
		padding: 4px !important;
	}

	/* Hide hamburger icon text on very small screens */
	.mobile-navbar .v-app-bar-nav-icon .v-icon {
		font-size: 20px !important;
	}
}

/* Touch-friendly interactions for mobile */
@media (hover: none) and (pointer: coarse) {
	.nav-icon,
	.offline-invoices-btn,
	.mobile-btn {
		min-width: 44px !important;
		min-height: 44px !important;
		-webkit-tap-highlight-color: rgba(25, 118, 210, 0.1);
	}

	.pos-navbar-title {
		min-height: 44px;
		display: flex;
		align-items: center;
	}
}

/* Reduced motion accessibility */
@media (prefers-reduced-motion: reduce) {
	.pos-navbar-enhanced,
	.nav-icon,
	.offline-invoices-btn,
	.profile-chip,
	.pos-navbar-logo,
	.gadget-wrapper {
		transition: none !important;
		animation: none !important;
	}

	.offline-invoices-btn.has-pending {
		animation: none !important;
	}
}

/* Tablet optimizations */
@media (min-width: 768px) and (max-width: 1023px) {
	.pos-navbar-actions-section {
		gap: 6px;
	}

	.profile-chip {
		padding: 6px 12px !important;
		font-size: 0.9rem !important;
	}
}

/* Original responsive adjustments for loading bar */
@media (max-width: 768px) {
	.glass-card {
		padding: 6px 12px;
		left: 8px;
		right: 8px;
	}

	.loading-message {
		font-size: 11px;
	}

	.progress-badge {
		font-size: 10px;
		padding: 1px 6px;
		min-width: 28px;
	}
}

/* High DPI display adjustments */
@media (-webkit-min-device-pixel-ratio: 2), (min-resolution: 192dpi) {
	.mobile-navbar .pos-navbar-logo,
	.mobile-navbar .v-icon {
		image-rendering: -webkit-optimize-contrast;
		image-rendering: crisp-edges;
	}
}

/* Landscape mobile adjustments */
@media (max-height: 500px) and (orientation: landscape) {
	.mobile-navbar {
		height: 48px !important;
	}

	.mobile-navbar .pos-navbar-title {
		font-size: 0.8rem !important;
	}

	.mobile-navbar .mobile-btn,
	.mobile-navbar .nav-icon {
		min-width: 28px !important;
		min-height: 28px !important;
	}
}
</style>
