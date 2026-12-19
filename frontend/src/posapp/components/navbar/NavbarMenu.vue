<template>
	<v-menu
		v-model="menuOpen"
		:min-width="isMobile ? 240 : 220"
		:close-on-content-click="false"
		:location="isMobile ? 'bottom end' : 'bottom end'"
		:offset="[0, 4]"
		:max-height="isMobile ? '90vh' : undefined"
	>
		<template #activator="{ props }">
			<button
				v-if="isRetail"
				v-bind="props"
				type="button"
				class="retail-user-chip"
				data-testid="retail-user-chip"
				:aria-label="__('Open actions menu')"
				:title="__('Open actions menu')"
			>
				<span class="retail-user-chip__avatar">{{ cashierInitials }}</span>
				<span class="retail-user-chip__copy">
					<span class="retail-user-chip__name">{{ cashierDisplayName }}</span>
					<span class="retail-user-chip__role">{{ __("Cashier") }}</span>
				</span>
				<v-icon icon="mdi-chevron-down" size="20" />
			</button>
			<v-btn
				v-else
				v-bind="props"
				:variant="isMobile ? 'text' : 'elevated'"
				:icon="isMobile"
				:class="[
					'menu-btn-compact pos-themed-button',
					isMobile ? 'mobile-menu-btn' : 'desktop-menu-btn',
				]"
				:aria-label="__('Open actions menu')"
				:title="__('Open actions menu')"
			>
				<template v-if="isMobile">
					<v-icon class="pos-text-primary">mdi-dots-vertical</v-icon>
				</template>
				<template v-else>
					{{ __("Menu") }}
					<v-icon end size="16" class="ml-1 pos-text-primary">mdi-menu-down</v-icon>
				</template>
			</v-btn>
		</template>
		<v-card
			class="menu-card-compact pos-themed-card"
			:class="{ 'menu-card-compact--settings': activePanel === 'settings' }"
			elevation="12"
		>
			<div class="menu-header-compact">
				<button
					v-if="activePanel === 'settings'"
					type="button"
					class="menu-header-back"
					@click="closeSettingsPanel"
					data-test="settings-back-button"
				>
					<v-icon class="pos-text-primary" size="18">mdi-arrow-left</v-icon>
				</button>
				<v-icon v-else class="pos-text-primary" size="20">mdi-flash-outline</v-icon>
				<div class="menu-header-copy">
					<span class="menu-header-text-compact pos-text-primary">{{ panelTitle }}</span>
					<span class="menu-header-subtitle-compact">{{ panelSubtitle }}</span>
				</div>
			</div>

			<div class="menu-content-scrollable">
				<div v-if="activePanel === 'main'" class="menu-panel">
					<div class="menu-profile-card">
						<div class="menu-profile-card__icon">
							<v-icon color="white" size="18">mdi-storefront-outline</v-icon>
						</div>
						<div class="menu-profile-card__copy">
							<div class="menu-profile-card__title">{{ displayUserName }}</div>
							<div class="menu-profile-card__subtitle">
								{{ cashierName ? `${__("Cashier")}: ${cashierName}` : __("Current User") }}
							</div>
						</div>
					</div>

					<div class="menu-section-block">
						<div class="menu-section-heading">
							<div class="menu-section-title">{{ __("Quick Actions") }}</div>
							<div class="menu-section-subtitle">
								{{ __("Daily cashier actions without scrolling.") }}
							</div>
						</div>

						<div class="quick-actions-grid">
							<div
								v-for="(row, rowIndex) in quickActionRows"
								:key="`quick-row-${rowIndex}`"
								class="quick-actions-row"
							>
								<button
									v-for="action in row"
									:key="action.id"
									type="button"
									class="quick-action-card"
									:class="`quick-action-card--${action.tone}`"
									:disabled="action.disabled"
									:data-test="`quick-action-${action.id}`"
									@click="handleAction(action)"
								>
									<div class="quick-action-card__icon">
										<v-icon color="white" size="18">{{ action.icon }}</v-icon>
									</div>
									<div class="quick-action-card__copy">
										<div class="quick-action-card__title">{{ action.label }}</div>
										<div class="quick-action-card__subtitle">{{ action.subtitle }}</div>
									</div>
								</button>
							</div>
						</div>
					</div>

					<button
						type="button"
						class="settings-launch-card"
						data-test="open-settings-panel"
						@click="openSettingsPanel"
					>
						<div class="settings-launch-card__icon">
							<v-icon color="white" size="18">mdi-tools</v-icon>
						</div>
						<div class="settings-launch-card__copy">
							<div class="settings-launch-card__title">{{ __("Quick Tools") }}</div>
							<div class="settings-launch-card__subtitle">
								{{ __("Language, theme, terminal tools, and session controls.") }}
							</div>
						</div>
						<div class="settings-launch-card__meta">{{ settingsActionCount }}</div>
					</button>
				</div>

				<div v-else class="menu-panel menu-panel--settings">
					<div
						v-for="section in settingsSections"
						:key="section.id"
						class="settings-section"
						:data-test="`settings-section-${section.id}`"
					>
						<div class="menu-section-heading">
							<div class="menu-section-title">{{ section.title }}</div>
							<div class="menu-section-subtitle">{{ section.description }}</div>
						</div>

						<div
							class="settings-actions-list"
							:class="{ 'settings-actions-list--danger': section.danger }"
						>
							<button
								v-for="action in section.actions"
								:key="action.id"
								type="button"
								class="settings-action"
								:class="`settings-action--${action.tone}`"
								:disabled="action.disabled"
								:data-test="`settings-action-${action.id}`"
								@click="handleAction(action)"
							>
								<div class="settings-action__icon">
									<v-icon color="white" size="16">{{ action.icon }}</v-icon>
								</div>
								<div class="settings-action__copy">
									<div class="settings-action__title">{{ action.label }}</div>
									<div class="settings-action__subtitle">{{ action.subtitle }}</div>
								</div>
							</button>
						</div>
					</div>

					<div
						v-for="section in supervisorSections"
						:key="section.id"
						class="settings-section settings-section--restricted"
						:data-test="`settings-section-${section.id}`"
					>
						<div class="menu-section-heading menu-section-heading--restricted">
							<div>
								<div class="menu-section-title">{{ section.title }}</div>
								<div class="menu-section-subtitle">{{ section.description }}</div>
							</div>
							<span class="restricted-badge">{{ __("Restricted") }}</span>
						</div>

						<div class="settings-actions-list">
							<button
								v-for="action in section.actions"
								:key="action.id"
								type="button"
								class="settings-action"
								:class="`settings-action--${action.tone}`"
								:disabled="action.disabled"
								:data-test="`settings-action-${action.id}`"
								@click="handleAction(action)"
							>
								<div class="settings-action__icon">
									<v-icon color="white" size="16">{{ action.icon }}</v-icon>
								</div>
								<div class="settings-action__copy">
									<div class="settings-action__title">{{ action.label }}</div>
									<div class="settings-action__subtitle">{{ action.subtitle }}</div>
								</div>
							</button>
						</div>
					</div>
				</div>
			</div>
		</v-card>
	</v-menu>

	<!-- Language Selection Dialog -->
	<v-dialog v-model="showLanguageDialog" max-width="400" persistent>
		<v-card class="pos-themed-card">
			<v-card-title class="text-h6 d-flex align-center">
				<v-icon start color="primary" class="mr-2">mdi-translate</v-icon>
				{{ __("Select Language") }}
			</v-card-title>

			<v-card-text>
				<div class="text-body-2 mb-3">
					{{ __("Choose your preferred language for the POS interface") }}
				</div>

				<v-select
					v-model="selectedLanguage"
					:items="availableLanguages"
					item-title="name"
					item-value="code"
					:label="__('Language')"
					variant="outlined"
					density="compact"
					:loading="loading"
					:disabled="loading"
				>
					<template #item="{ item, props }">
						<v-list-item v-bind="props">
							<template #prepend>
								<v-icon :color="item.raw.code === currentLanguage ? 'primary' : 'grey'">
									{{
										item.raw.code === currentLanguage
											? "mdi-check-circle"
											: "mdi-circle-outline"
									}}
								</v-icon>
							</template>
							<v-list-item-title>
								{{ item.raw.name }} ({{ item.raw.code.toUpperCase() }})
							</v-list-item-title>
							<v-list-item-subtitle v-if="item.raw.code !== 'en'">
								{{ item.raw.native_name }}
							</v-list-item-subtitle>
						</v-list-item>
					</template>
				</v-select>

				<v-switch
					v-model="useWesternNumerals"
					class="mt-3 western-numerals-switch"
					density="compact"
					inset
					:color="useWesternNumerals ? 'success' : 'error'"
					:label="__('Use Western numerals')"
					@update:modelValue="saveWesternPreference"
				></v-switch>

				<v-alert
					v-if="selectedLanguage !== currentLanguage"
					type="info"
					variant="tonal"
					density="compact"
					class="mt-3"
				>
					{{ __("Language will be changed to") }}:
					<strong>{{ selectedLanguageName }}</strong>
				</v-alert>
			</v-card-text>

			<v-card-actions class="pa-4 pt-0">
				<v-spacer />
				<v-btn color="grey" variant="text" @click="closeLanguageDialog" :disabled="changing">
					{{ __("Cancel") }}
				</v-btn>
				<v-btn
					color="primary"
					:loading="changing"
					:disabled="!canChangeLanguage"
					@click="changeLanguage"
				>
					{{ __("Change Language") }}
				</v-btn>
			</v-card-actions>
		</v-card>
	</v-dialog>

	<QzTrayDialog v-model="showQzTrayDialog" />

	<!-- Notification Snackbars -->
	<v-snackbar
		v-model="notification.show"
		:timeout="notification.timeout"
		:color="notification.type"
		location="top right"
	>
		{{ notification.message }}
		<template #actions>
			<v-btn color="white" variant="text" @click="hideNotification">
				{{ __("Close") }}
			</v-btn>
		</template>
	</v-snackbar>
</template>

<script>
const FALLBACK_LANGUAGES = [
	{ code: "en", name: "English", native_name: "English" },
	{ code: "ar", name: "العربية", native_name: "العربية" },
	{ code: "es", name: "Español", native_name: "Español" },
	{ code: "pt", name: "Português", native_name: "Português" },
];

import { workspaceCustomization } from "../../composables/core/workspaceCustomization";
import { useLastInvoicePrinting } from "../../composables/core/useLastInvoicePrinting";
import { isRetailTemplate } from "../../utils/posUiTemplate";
import { useUpdateStore } from "../../stores/updateStore";
import { requestSafeRefresh } from "../../services/safeRefresh";
import { useEmployeeStore } from "../../stores/employeeStore";
import { storeToRefs } from "pinia";
import QzTrayDialog from "./QzTrayDialog.vue";

export default {
	name: "NavbarMenu",
	components: {
		QzTrayDialog,
	},
	props: {
		posProfile: { type: Object, default: () => ({}) },
		cashierName: { type: String, default: "" },
		manualOffline: Boolean,
		networkOnline: Boolean,
		serverOnline: Boolean,
	},
	setup() {
		const { printLastInvoice } = useLastInvoicePrinting();
		const updateStore = useUpdateStore();
		const employeeStore = useEmployeeStore();
		const { currentCashier, currentCashierDisplay } = storeToRefs(employeeStore);
		return { printLastInvoice, updateStore, employeeStore, currentCashier, currentCashierDisplay };
	},
	data() {
		return {
			menuOpen: false,
			activePanel: "main",
			showLanguageDialog: false,
			showQzTrayDialog: false,
			selectedLanguage: "en",
			currentLanguage: "en",
			availableLanguages: FALLBACK_LANGUAGES,
			loading: false,
			changing: false,
			useWesternNumerals: false,
			originalWesternNumerals: false,
			windowWidth: window.innerWidth,
			notification: {
				show: false,
				message: "",
				type: "info",
				timeout: 3000,
			},
		};
	},
	beforeUnmount() {
		// Clean up the event listener
		window.removeEventListener("resize", this.handleResize);
	},
	watch: {
		menuOpen(isOpen) {
			if (!isOpen) {
				this.activePanel = "main";
			}
		},
	},
	computed: {
		canChangeLanguage() {
			return (
				(this.selectedLanguage !== this.currentLanguage ||
					this.useWesternNumerals !== this.originalWesternNumerals) &&
				!this.changing
			);
		},
		selectedLanguageName() {
			const lang = this.availableLanguages.find((l) => l.code === this.selectedLanguage);
			return lang?.name || this.selectedLanguage.toUpperCase();
		},
		// Mobile breakpoint detection
		isRetail() {
			return isRetailTemplate(this.posProfile, this.windowWidth);
		},
		cashierDisplayName() {
			const bootName =
				typeof frappe !== "undefined" ? frappe.session?.user_fullname || frappe.session?.user : "";
			return this.cashierName || bootName || __("Cashier");
		},
		cashierInitials() {
			const words = String(this.cashierDisplayName || "")
				.split(/\s+/)
				.filter(Boolean);
			const initials =
				words.length > 1 ? words[0][0] + words[1][0] : String(words[0] || "?").slice(0, 2);
			return initials.toUpperCase();
		},
		isMobile() {
			return this.windowWidth < 768;
		},
		isTablet() {
			return this.windowWidth >= 768 && this.windowWidth < 1024;
		},
		isDesktop() {
			return this.windowWidth >= 1024;
		},
		panelTitle() {
			return this.activePanel === "settings" ? __("Quick Tools") : __("Quick Actions");
		},
		panelSubtitle() {
			return this.activePanel === "settings"
				? __("Language, appearance, terminal and session actions.")
				: __("Fast cashier actions for active shifts.");
		},
		quickActions() {
			const actions = [
				{
					id: "switch-cashier",
					label: __("Switch Cashier"),
					subtitle: this.cashierName || __("Change terminal cashier"),
					icon: "mdi-account-switch-outline",
					tone: "primary",
					handler: "openEmployeeSwitch",
				},
				{
					id: "lock-screen",
					label: __("Lock Screen"),
					subtitle: __("Pause terminal until next cashier"),
					icon: "mdi-lock-outline",
					tone: "warning",
					handler: "lockPos",
				},
				this.isEnabledSetting(this.posProfile?.posa_allow_print_last_invoice)
					? {
							id: "print-last-invoice",
							label: __("Print Last Invoice"),
							subtitle: __("Reprint previous transaction"),
							icon: "mdi-printer",
							tone: "secondary",
							handler: "printLastInvoiceAction",
						}
					: null,
				this.isEnabledSetting(this.posProfile?.posa_allow_print_last_invoice)
					? {
							id: "share-last-invoice",
							label: __("Share Last Invoice"),
							subtitle: __("Share previous transaction PDF"),
							icon: "mdi-share-variant",
							tone: "secondary",
							handler: "shareLastInvoiceAction",
						}
					: null,
				{
					id: "sync-offline-sales",
					label: __("Sync Offline Sales"),
					subtitle: __("Upload pending transactions"),
					icon: "mdi-sync",
					tone: "info",
					handler: "syncInvoices",
				},
				!this.posProfile?.posa_hide_closing_shift
					? {
							id: "close-shift",
							label: __("Close Shift"),
							subtitle: __("End current session"),
							icon: "mdi-content-save-move-outline",
							tone: "primary",
							handler: "closeShift",
						}
					: null,
			];

			return actions.filter(Boolean);
		},
		quickActionRows() {
			return this.quickActions.map((action) => [action]);
		},
		settingsSections() {
			return [
				{
					id: "personal",
					title: __("Personal"),
					description: __("Cashier identity and appearance preferences."),
					actions: [
						{
							id: "language",
							label: __("Language"),
							subtitle: __("Change interface language"),
							icon: "mdi-translate",
							tone: "primary",
							handler: "openLanguageDialog",
						},
						{
							id: "theme",
							label: this.$theme.isDark.value ? __("Light Mode") : __("Dark Mode"),
							subtitle: __("Switch theme appearance"),
							icon: this.$theme.isDark.value
								? "mdi-white-balance-sunny"
								: "mdi-moon-waning-crescent",
							tone: "info",
							handler: "toggleThemeAction",
						},
					],
				},
				{
					id: "terminal",
					title: __("Terminal"),
					description: __("Customer-facing tools and printer setup."),
					actions: [
						this.posProfile?.name ? {
							id: "terminal-setup",
							label: __("Terminal setup"),
							subtitle: __("Test scanner and review register readiness"),
							icon: "mdi-monitor-dashboard",
							tone: "primary",
							handler: "terminalSetup",
						} : null,
						this.isEnabledSetting(this.posProfile?.posa_enable_customer_display)
							? {
									id: "customer-display",
									label: __("Open Customer Display"),
									subtitle: __("Show cart on customer-facing screen"),
									icon: "mdi-monitor-eye",
									tone: "primary",
									handler: "openCustomerDisplay",
								}
							: null,
						{
							id: "qz-tray-setup",
							label: __("QZ Tray Setup"),
							subtitle: __("Connect printer and manage certificate"),
							icon: "mdi-printer-wireless",
							tone: "primary",
							handler: "openQzTraySetup",
						},
					].filter(Boolean),
				},
				{
					id: "tools",
					title: __("Tools"),
					description: __("Updates and app info that stay out of the cashier flow."),
					actions: [
						{ id: "customize-workspace", label: __("Customize workspace"), subtitle: __("Cards, buttons, columns and table widths"), icon: "mdi-tune-variant", tone: "primary", handler: "customizeWorkspace", disabled: !workspaceCustomization.available.value },
						{ id: "safe-refresh", label: __("Safe Refresh"), subtitle: __("Save cart and review pending work before reloading"), icon: "mdi-refresh", tone: "info", handler: "safeRefresh" },
						{
							id: "check-for-updates",
							label: __("Check for Updates"),
							subtitle: __("Check for new commits"),
							icon: "mdi-update",
							tone: "info",
							handler: "checkForUpdatesAction",
							disabled: this.manualOffline || !this.networkOnline || !this.serverOnline,
						},
						{
							id: "about",
							label: __("About"),
							subtitle: __("App information"),
							icon: "mdi-information-outline",
							tone: "neutral",
							handler: "showAboutAction",
						},
					],
				},
				{
					id: "session",
					title: __("Session"),
					description: __("Sensitive actions kept away from quick taps."),
					danger: true,
					actions: [
						{
							id: "logout",
							label: __("Logout"),
							subtitle: __("Sign out of session"),
							icon: "mdi-logout",
							tone: "danger",
							handler: "logoutAction",
						},
					],
				},
			];
		},
		showSupervisorSection() {
			return Boolean(this.currentCashier?.is_supervisor);
		},
		supervisorSections() {
			if (!this.showSupervisorSection) {
				return [];
			}

			return [
				{
					id: "restricted",
					title: __("Supervisor Tools"),
					description: __("Restricted operational controls for supervisors only."),
					actions: [
						{
							id: "awesome-dashboard",
							label: __("Awesome Dashboard"),
							subtitle: __("View restricted POS insights"),
							icon: "mdi-view-dashboard-outline",
							tone: "primary",
							handler: "openDashboard",
						},
					],
				},
			];
		},
		settingsActionCount() {
			const count =
				this.settingsSections.reduce((total, section) => total + section.actions.length, 0) +
				this.supervisorSections.reduce((total, section) => total + section.actions.length, 0);
			return `${count} ${this.__("options")}`;
		},
		// Display name for mobile menu
		displayUserName() {
			// Show POS profile name if available, otherwise show user name
			if (this.posProfile && this.posProfile.name) {
				return this.posProfile.name;
			}

			// Fallback to Frappe user
			if (typeof frappe !== "undefined" && frappe.session) {
				if (frappe.session.user_fullname) {
					return frappe.session.user_fullname;
				}
				if (frappe.session.user) {
					return frappe.session.user;
				}
			}

			return "User";
		},
	},
	async mounted() {
		this.handleResize = () => {
			this.windowWidth = window.innerWidth;
		};
		window.addEventListener("resize", this.handleResize);
		await this.initializeLanguage();
		this.initializeWesternNumerals();
	},
	methods: {
		openSettingsPanel() {
			this.activePanel = "settings";
		},
		closeSettingsPanel() {
			this.activePanel = "main";
		},
		closeMenu() {
			this.menuOpen = false;
		},
		handleAction(action) {
			if (!action || action.disabled) {
				return;
			}

			switch (action.handler) {
				case "customizeWorkspace": this.closeMenu(); workspaceCustomization.open("cards"); break;
				case "terminalSetup":
					this.closeMenu();
					this.$emit("terminal-setup");
					break;
				case "safeRefresh":
					this.closeMenu(); requestSafeRefresh(); break;
				case "openEmployeeSwitch":
					this.closeMenu();
					this.$emit("open-employee-switch");
					break;
				case "lockPos":
					this.closeMenu();
					this.$emit("lock-pos");
					break;
				case "printLastInvoiceAction":
					this.closeMenu();
					this.printLastInvoice();
					break;
				case "shareLastInvoiceAction":
					this.closeMenu();
					this.$emit("share-last-invoice");
					break;
				case "syncInvoices":
					this.closeMenu();
					this.$emit("sync-invoices");
					break;
				case "closeShift":
					this.closeMenu();
					this.$emit("close-shift");
					break;
				case "openLanguageDialog":
					this.closeMenu();
					this.showLanguageDialog = true;
					break;
				case "toggleThemeAction":
					this.closeMenu();
					this.$emit("toggle-theme");
					break;
				case "openCustomerDisplay":
					this.closeMenu();
					this.$emit("open-customer-display");
					break;
				case "openQzTraySetup":
					this.closeMenu();
					this.showQzTrayDialog = true;
					break;
				case "clearCacheAction":
					this.closeMenu();
					this.$emit("clear-cache");
					break;
				case "checkForUpdatesAction":
					this.closeMenu();
					void this.checkForUpdates();
					break;
				case "showAboutAction":
					this.closeMenu();
					this.$emit("show-about");
					break;
				case "logoutAction":
					this.closeMenu();
					this.$emit("logout");
					break;
				case "refreshCacheUsage":
					this.closeMenu();
					this.$emit("refresh-cache-usage");
					break;
				case "openDashboard":
					this.closeMenu();
					this.openDashboard();
					break;
				default:
					break;
			}
		},
		openDashboard() {
			window.location.href = "/app/posapp/dashboard";
		},
		initializeWesternNumerals() {
			try {
				const stored = localStorage.getItem("use_western_numerals");
				if (stored !== null) {
					this.useWesternNumerals = ["1", "true", "yes"].includes(stored.toLowerCase());
				} else if (window.frappe && window.frappe.boot) {
					const bootVal =
						window.frappe.boot.use_western_numerals ||
						window.frappe.boot.pos_profile?.use_western_numerals;
					if (typeof bootVal !== "undefined") {
						this.useWesternNumerals = Boolean(bootVal);
					}
				}
			} catch {
				this.useWesternNumerals = false;
			}
			this.originalWesternNumerals = this.useWesternNumerals;

			// Force reactivity update
			this.$nextTick(() => {
				this.$forceUpdate();
			});
		},

		saveWesternPreference() {
			try {
				localStorage.setItem("use_western_numerals", this.useWesternNumerals ? "1" : "0");
			} catch {
				/* ignore */
			}
			if (window.frappe && window.frappe.boot) {
				window.frappe.boot.use_western_numerals = this.useWesternNumerals;
			}
			this.showNotification(
				this.useWesternNumerals ? "Western numerals enabled" : "Western numerals disabled",
			);
		},

		async changeLanguage() {
			if (this.selectedLanguage === this.currentLanguage) {
				this.originalWesternNumerals = this.useWesternNumerals;
				this.showNotification("Settings updated. Reloading...", "success");
				this.closeLanguageDialog();
				setTimeout(() => {
					requestSafeRefresh();
				}, 200);
				return;
			}

			this.changing = true;
			try {
				const response = await frappe.call({
					method: "posawesome.posawesome.api.utilities.set_current_user_language",
					args: { lang_code: this.selectedLanguage },
				});

				const result = response?.message || response;

				if (result?.success) {
					this.currentLanguage = this.selectedLanguage;

					if (window.frappe && window.frappe.boot) {
						window.frappe.boot.lang = this.selectedLanguage;
					}

					this.showNotification("Language changed successfully! Reloading...", "success");
					this.closeLanguageDialog();

					setTimeout(() => {
						requestSafeRefresh();
					}, 2000);
				} else {
					const errorMsg = result?.message || "Failed to change language";
					this.showNotification(errorMsg, "error");
				}
			} catch (error) {
				this.showNotification(
					`Failed to change language: ${error.message || "Unknown error"}`,
					"error",
				);
			} finally {
				this.changing = false;
			}
		},

		async initializeLanguage() {
			this.loading = true;
			try {
				const response = await frappe.call({
					method: "posawesome.posawesome.api.utilities.get_current_user_language",
				});

				const result = response?.message || response;

				if (result?.success) {
					Object.assign(this, {
						availableLanguages: result.available_languages,
						currentLanguage: result.language_code,
						selectedLanguage: result.language_code,
					});
				}
			} catch (error) {
				console.error("Error initializing language:", error);
			} finally {
				this.loading = false;
			}
		},

		closeLanguageDialog() {
			this.showLanguageDialog = false;
			this.selectedLanguage = this.currentLanguage;
			this.originalWesternNumerals = this.useWesternNumerals;
		},

		showNotification(message, type = "info", timeout = 3000) {
			Object.assign(this.notification, {
				show: true,
				message: this.__(message),
				type,
				timeout,
			});
		},

		hideNotification() {
			this.notification.show = false;
		},
		isEnabledSetting(value) {
			if (value === undefined || value === null) return false;
			if (typeof value === "string") {
				const normalized = value.trim().toLowerCase();
				return ["1", "true", "yes", "on"].includes(normalized);
			}
			if (typeof value === "number") return value === 1;
			return Boolean(value);
		},

		async checkForUpdates() {
			try {
				await this.updateStore.checkForUpdates(true);
				if (this.updateStore.isUpdateReady) {
					this.updateStore.clearDismissed();
					this.updateStore.resetSnooze();
				} else {
					this.showNotification("You are up to date", "success");
				}
			} catch (error) {
				this.showNotification(
					`Failed to check for updates: ${error?.message || "Unknown error"}`,
					"error",
				);
			}
		},

		__(text) {
			if (window.__) {
				const args = Array.prototype.slice.call(arguments, 1);
				return window.__(text, ...args);
			}
			return text;
		},
	},
	emits: [
		"close-shift",
		"sync-invoices",
		"open-employee-switch",
		"lock-pos",
		"share-last-invoice",
		"open-customer-display",
		"toggle-offline",
		"clear-cache",
		"show-about",
		"terminal-setup",
		"toggle-theme",
		"logout",
		"refresh-cache-usage",
	],
};
</script>

<style scoped>
/* Elite Menu Button - Refined Navbar Integration */
.menu-btn-compact {
	margin-left: 8px;
	margin-right: 4px;
	padding: 6px 16px;
	border-radius: 20px;
	font-weight: 500;
	text-transform: none;
	font-size: 13px;
	letter-spacing: 0.5px;
	box-shadow: none;
	transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
	background: var(--pos-hover-bg) !important;
	border: 1px solid var(--pos-border);
	backdrop-filter: blur(8px);
	min-width: 90px;
	height: 36px;
	color: var(--pos-primary) !important;
}

/* Mobile Menu Button Styles */
.mobile-menu-btn {
	margin: 0 !important;
	padding: 6px !important;
	border-radius: 12px !important;
	min-width: 36px !important;
	max-width: 36px !important;
	width: 36px !important;
	height: 36px !important;
	background: var(--pos-hover-bg) !important;
	border: 1px solid var(--pos-border) !important;
}

.mobile-menu-btn:hover {
	background: var(--pos-focus-bg) !important;
	border-color: var(--pos-primary) !important;
	transform: translateY(-1px);
}

/* Desktop Menu Button - keep existing styling */
.desktop-menu-btn {
	/* Inherits from .menu-btn-compact */
}

/* Elite menu button text and icon colors */
.menu-btn-compact .v-btn__content {
	color: var(--pos-primary) !important;
	font-weight: 500;
}

.menu-btn-compact .pos-text-primary,
.menu-btn-compact .v-icon {
	color: var(--pos-primary) !important;
	transition: color 0.25s ease;
}

.menu-btn-compact:hover {
	transform: translateY(-1px);
	box-shadow: 0 4px 12px var(--pos-shadow);
	background: var(--pos-focus-bg) !important;
	border-color: var(--pos-primary);
}

.menu-btn-compact:hover .v-btn__content,
.menu-btn-compact:hover .pos-text-primary,
.menu-btn-compact:hover .v-icon {
	color: var(--pos-primary-variant) !important;
}

/* Elite Menu Card - Glass Morphism Design */
.menu-card-compact {
	border-radius: 20px;
	overflow: hidden;
	background: rgba(255, 255, 255, 0.9);
	border: 1px solid rgba(255, 255, 255, 0.2);
	box-shadow:
		0 20px 40px rgba(0, 0, 0, 0.08),
		0 8px 16px rgba(0, 0, 0, 0.04),
		0 0 0 1px rgba(255, 255, 255, 0.3) inset;
	backdrop-filter: blur(20px) saturate(1.2);
	min-width: min(260px, calc(100vw - 24px));
	max-width: min(280px, calc(100vw - 24px));
	margin-top: 2px;
	display: flex;
	flex-direction: column;
	max-height: 85vh;
}

.menu-content-scrollable {
	overflow-y: auto;
	flex: 1;
	-webkit-overflow-scrolling: touch;
	overscroll-behavior: contain;
}

/* Elite Menu Header */
.menu-header-compact {
	padding: 16px 20px 12px;
	background: rgba(248, 249, 250, 0.6);
	backdrop-filter: blur(8px);
	display: flex;
	align-items: center;
	gap: 10px;
	border-bottom: 1px solid rgba(25, 118, 210, 0.08);
	flex-shrink: 0;
}

.menu-header-back {
	width: 30px;
	height: 30px;
	border-radius: 999px;
	border: 1px solid var(--pos-border);
	background: var(--pos-hover-bg);
	display: inline-flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}

.menu-header-copy {
	display: flex;
	flex-direction: column;
	min-width: 0;
}

.menu-header-text-compact {
	font-size: 14px;
	font-weight: 500;
	color: var(--pos-primary);
	letter-spacing: 0.5px;
	opacity: 0.9;
}

.menu-header-subtitle-compact {
	font-size: 11px;
	color: var(--pos-text-secondary);
}

.menu-panel {
	padding: 14px;
	display: flex;
	flex-direction: column;
	gap: 14px;
}

.menu-panel--settings {
	padding-top: 12px;
}

.menu-profile-card {
	display: flex;
	align-items: center;
	gap: 12px;
	padding: 12px;
	border-radius: 16px;
	border: 1px solid var(--pos-border);
	background: linear-gradient(135deg, rgba(25, 118, 210, 0.06), rgba(66, 165, 245, 0.12));
}

.menu-profile-card__icon,
.quick-action-card__icon,
.settings-launch-card__icon,
.settings-action__icon {
	width: 36px;
	height: 36px;
	border-radius: 12px;
	display: inline-flex;
	align-items: center;
	justify-content: center;
	flex-shrink: 0;
}

.menu-profile-card__icon {
	background: linear-gradient(135deg, #0288d1 0%, #4fc3f7 100%);
}

.menu-profile-card__copy,
.quick-action-card__copy,
.settings-launch-card__copy,
.settings-action__copy {
	min-width: 0;
	flex: 1;
	text-align: left;
}

.menu-profile-card__title,
.quick-action-card__title,
.settings-launch-card__title,
.settings-action__title {
	font-size: 13px;
	font-weight: 600;
	color: var(--pos-text-primary);
}

.menu-profile-card__subtitle,
.quick-action-card__subtitle,
.settings-launch-card__subtitle,
.settings-action__subtitle {
	font-size: 11px;
	line-height: 1.35;
	color: var(--pos-text-secondary);
}

.menu-section-block,
.settings-section {
	display: flex;
	flex-direction: column;
	gap: 10px;
}

.menu-section-heading {
	display: flex;
	flex-direction: column;
	gap: 3px;
}

.menu-section-heading--restricted {
	flex-direction: row;
	align-items: flex-start;
	justify-content: space-between;
	gap: 10px;
}

.menu-section-title {
	font-size: 12px;
	font-weight: 700;
	letter-spacing: 0.04em;
	text-transform: uppercase;
	color: var(--pos-text-primary);
}

.menu-section-subtitle {
	font-size: 11px;
	color: var(--pos-text-secondary);
}

.quick-actions-grid {
	display: flex;
	flex-direction: column;
	gap: 10px;
}

.quick-actions-row {
	display: grid;
	grid-template-columns: minmax(0, 1fr);
	gap: 10px;
}

.quick-action-card,
.settings-launch-card,
.settings-action {
	border: 1px solid var(--pos-border);
	background: var(--pos-card-bg);
	border-radius: 16px;
	padding: 12px;
	display: flex;
	align-items: center;
	gap: 12px;
	width: 100%;
	transition:
		transform 0.18s ease,
		box-shadow 0.18s ease,
		border-color 0.18s ease;
}

.quick-action-card:hover,
.settings-launch-card:hover,
.settings-action:hover {
	transform: translateY(-1px);
	box-shadow: 0 6px 16px var(--pos-shadow);
	border-color: var(--pos-primary);
}

.quick-action-card:disabled,
.settings-action:disabled {
	opacity: 0.55;
	cursor: not-allowed;
	transform: none;
	box-shadow: none;
}

.quick-action-card--primary .quick-action-card__icon,
.settings-action--primary .settings-action__icon,
.settings-launch-card__icon {
	background: linear-gradient(135deg, #1976d2 0%, #42a5f5 100%);
}

.quick-action-card--secondary .quick-action-card__icon,
.settings-action--secondary .settings-action__icon {
	background: linear-gradient(135deg, #7b1fa2 0%, #ba68c8 100%);
}

.quick-action-card--warning .quick-action-card__icon,
.settings-action--warning .settings-action__icon {
	background: linear-gradient(135deg, #ff9800 0%, #ffc107 100%);
}

.quick-action-card--info .quick-action-card__icon,
.settings-action--info .settings-action__icon {
	background: linear-gradient(135deg, #0288d1 0%, #4fc3f7 100%);
}

.quick-action-card--neutral .quick-action-card__icon,
.settings-action--neutral .settings-action__icon {
	background: linear-gradient(135deg, #616161 0%, #9e9e9e 100%);
}

.settings-action--danger .settings-action__icon {
	background: linear-gradient(135deg, #d32f2f 0%, #f44336 100%);
}

.settings-launch-card {
	align-items: center;
}

.settings-launch-card__meta {
	font-size: 11px;
	font-weight: 700;
	color: var(--pos-primary);
	flex-shrink: 0;
}

.settings-actions-list {
	display: flex;
	flex-direction: column;
	gap: 8px;
}

.settings-actions-list--danger {
	padding: 10px;
	border-radius: 16px;
	background: rgba(211, 47, 47, 0.04);
	border: 1px dashed rgba(211, 47, 47, 0.28);
}

.settings-section--restricted {
	padding-top: 4px;
}

.restricted-badge {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	padding: 4px 8px;
	border-radius: 999px;
	font-size: 10px;
	font-weight: 700;
	color: #8a4b00;
	background: rgba(255, 193, 7, 0.18);
	border: 1px solid rgba(255, 193, 7, 0.28);
}

/* Compact Menu List */
.menu-list-compact {
	padding: 8px 6px 12px;
	background: var(--pos-card-bg);
}

/* Compact Menu Items */
.menu-item-compact {
	border-radius: 12px;
	margin: 3px 0;
	padding: 12px 16px;
	transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
	cursor: pointer;
	position: relative;
	overflow: hidden;
	min-height: 56px;
	display: flex;
	align-items: center;
	gap: 12px;
}

.menu-item-compact::before {
	content: "";
	position: absolute;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	background: transparent;
	transition: all 0.3s ease;
	z-index: 0;
	border-radius: 12px;
}

.menu-item-compact:hover::before {
	background: linear-gradient(135deg, rgba(25, 118, 210, 0.05) 0%, rgba(66, 165, 245, 0.08) 100%);
}

.menu-item-compact:hover {
	transform: translateX(3px) scale(1.01);
	box-shadow: 0 3px 12px rgba(0, 0, 0, 0.08);
}

.profile-info-mobile--static {
	cursor: default;
}

.profile-info-mobile--static::before {
	background: linear-gradient(135deg, rgba(25, 118, 210, 0.03) 0%, rgba(66, 165, 245, 0.05) 100%);
}

.profile-info-mobile--static:hover {
	transform: none;
	box-shadow: none;
}

/* Compact Icon Wrapper */
.menu-icon-wrapper-compact {
	width: 32px;
	height: 32px;
	border-radius: 10px;
	display: flex;
	align-items: center;
	justify-content: center;
	transition: all 0.3s ease;
	position: relative;
	z-index: 1;
	flex-shrink: 0;
}

/* Compact Content Wrapper */
.menu-content-compact {
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 2px;
	position: relative;
	z-index: 1;
}

/* Compact Icon Colors */
.primary-icon {
	background: linear-gradient(135deg, #1976d2 0%, #42a5f5 100%);
	box-shadow: 0 2px 6px rgba(25, 118, 210, 0.2);
}

.secondary-icon {
	background: linear-gradient(135deg, #7b1fa2 0%, #ba68c8 100%);
	box-shadow: 0 2px 6px rgba(123, 31, 162, 0.2);
}

.info-icon {
	background: linear-gradient(135deg, #0288d1 0%, #4fc3f7 100%);
	box-shadow: 0 2px 6px rgba(2, 136, 209, 0.2);
}

.neutral-icon {
	background: linear-gradient(135deg, #616161 0%, #9e9e9e 100%);
	box-shadow: 0 2px 6px rgba(97, 97, 97, 0.2);
}

.danger-icon {
	background: linear-gradient(135deg, #d32f2f 0%, #f44336 100%);
	box-shadow: 0 2px 6px rgba(211, 47, 47, 0.2);
}

.warning-icon {
	background: linear-gradient(135deg, #ff9800 0%, #ffc107 100%);
	box-shadow: 0 2px 6px rgba(255, 152, 0, 0.2);
}

/* Compact Text Styling */
.menu-item-title-compact {
	font-weight: 600;
	font-size: 14px;
	color: var(--pos-text-primary);
	line-height: 1.2;
	margin-bottom: 1px;
}

.menu-item-subtitle-compact {
	font-size: 11px;
	color: var(--pos-text-secondary, #666666);
	line-height: 1.3;
	font-weight: 400;
}

/* Compact Section Divider */
.menu-section-divider-compact {
	margin: 8px 10px;
	opacity: 0.12;
	border-color: var(--pos-border);
}

/* Compact Hover Effects */
.primary-action:hover .primary-icon {
	transform: scale(1.1) rotate(5deg);
	box-shadow: 0 3px 8px rgba(25, 118, 210, 0.25);
}

.secondary-action:hover .secondary-icon {
	transform: scale(1.1) rotate(-5deg);
	box-shadow: 0 3px 8px rgba(123, 31, 162, 0.25);
}

.info-action:hover .info-icon {
	transform: scale(1.1) rotate(360deg);
	box-shadow: 0 3px 8px rgba(2, 136, 209, 0.25);
}

.neutral-action:hover .neutral-icon {
	transform: scale(1.1);
	box-shadow: 0 3px 8px rgba(97, 97, 97, 0.25);
}

.danger-action:hover .danger-icon {
	transform: scale(1.1) rotate(-5deg);
	box-shadow: 0 3px 8px rgba(211, 47, 47, 0.25);
}

.danger-action:hover::before {
	background: linear-gradient(135deg, rgba(211, 47, 47, 0.05) 0%, rgba(244, 67, 54, 0.08) 100%) !important;
}

.warning-action:hover .warning-icon {
	transform: scale(1.1) rotate(-5deg);
	box-shadow: 0 3px 8px rgba(255, 152, 0, 0.25);
}

.warning-action:hover::before {
	background: linear-gradient(135deg, rgba(255, 152, 0, 0.05) 0%, rgba(255, 193, 7, 0.08) 100%) !important;
}

/* Compact Responsive Design */
@media (max-width: 768px) {
	.menu-card-compact {
		min-width: min(280px, calc(100vw - 20px));
		max-width: min(320px, calc(100vw - 20px));
		border-radius: 14px;
		min-height: 300px;
	}

	.menu-item-compact {
		padding: 10px 14px;
		min-height: 52px;
		gap: 10px;
	}

	.quick-actions-row {
		grid-template-columns: 1fr;
	}

	.menu-icon-wrapper-compact {
		width: 30px;
		height: 30px;
	}

	.menu-header-compact {
		padding: 10px 14px 8px;
	}

	.menu-btn-compact {
		margin-left: 6px;
		padding: 5px 14px;
		min-width: 85px;
		height: 34px;
		font-size: 12px;
	}
}

@media (max-width: 480px) {
	.menu-card-compact {
		min-width: min(260px, calc(100vw - 16px));
		max-width: min(300px, calc(100vw - 16px));
	}

	.menu-item-compact {
		padding: 9px 12px;
		min-height: 48px;
		gap: 9px;
	}

	.menu-header-compact {
		padding: 9px 12px 7px;
	}

	.menu-btn-compact {
		min-width: 80px;
		height: 32px;
	}
}

/* Compact Animation for Menu Appearance */
.v-overlay__content {
	animation: menuSlideInCompact 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes menuSlideInCompact {
	from {
		opacity: 0;
		transform: translateY(-8px) scale(0.95);
	}

	to {
		opacity: 1;
		transform: translateY(0) scale(1);
	}
}

/* Compact Focus States */
.menu-item-compact:focus-visible {
	outline: 1px solid #1976d2;
	outline-offset: 1px;
}

.menu-btn-compact:focus-visible {
	outline: 1px solid #1976d2;
	outline-offset: 2px;
}

/* Dark Theme Adjustments */
/* Theme-aware compact menu styling */
.menu-btn-compact {
	background: linear-gradient(135deg, #90caf9 0%, #42a5f5 100%);
	color: var(--pos-text-primary) !important;
}

.menu-btn-compact:hover {
	background: linear-gradient(135deg, #64b5f6 0%, #1976d2 100%);
	box-shadow: 0 4px 12px rgba(144, 202, 249, 0.3);
}

.menu-card-compact {
	background: var(--pos-card-bg) !important;
	border: 1px solid var(--pos-border);
	box-shadow:
		0 8px 24px var(--pos-shadow-dark),
		0 2px 6px var(--pos-shadow);
}

.menu-header-compact {
	background: var(--pos-navbar-bg) !important;
	border-bottom: 1px solid var(--pos-border);
}

.menu-header-text-compact {
	color: var(--pos-primary) !important;
}

.menu-list-compact {
	background: var(--pos-card-bg) !important;
}

.menu-item-title-compact {
	color: var(--pos-text-primary) !important;
}

.menu-item-subtitle-compact {
	color: var(--pos-text-secondary) !important;
}

.menu-section-divider-compact {
	border-color: var(--pos-border) !important;
}

:deep([data-theme="dark"]) .menu-item-compact:hover::before,
:deep(.v-theme--dark) .menu-item-compact:hover::before {
	background: linear-gradient(
		135deg,
		rgba(144, 202, 249, 0.05) 0%,
		rgba(144, 202, 249, 0.08) 100%
	) !important;
}

/* Dark mode icon adjustments */
:deep([data-theme="dark"]) .primary-icon,
:deep(.v-theme--dark) .primary-icon {
	background: linear-gradient(135deg, #90caf9 0%, #42a5f5 100%);
	box-shadow: 0 2px 6px rgba(144, 202, 249, 0.3);
}

:deep([data-theme="dark"]) .secondary-icon,
:deep(.v-theme--dark) .secondary-icon {
	background: linear-gradient(135deg, #ce93d8 0%, #ba68c8 100%);
	box-shadow: 0 2px 6px rgba(206, 147, 216, 0.3);
}

:deep([data-theme="dark"]) .info-icon,
:deep(.v-theme--dark) .info-icon {
	background: linear-gradient(135deg, #81d4fa 0%, #4fc3f7 100%);
	box-shadow: 0 2px 6px rgba(129, 212, 250, 0.3);
}

:deep([data-theme="dark"]) .neutral-icon,
:deep(.v-theme--dark) .neutral-icon {
	background: linear-gradient(135deg, #bdbdbd 0%, #9e9e9e 100%);
	box-shadow: 0 2px 6px rgba(189, 189, 189, 0.3);
}

:deep([data-theme="dark"]) .danger-icon,
:deep(.v-theme--dark) .danger-icon {
	background: linear-gradient(135deg, #ef5350 0%, #f44336 100%);
	box-shadow: 0 2px 6px rgba(239, 83, 80, 0.3);
}

:deep([data-theme="dark"]) .warning-icon,
:deep(.v-theme--dark) .warning-icon {
	background: linear-gradient(135deg, #ffb74d 0%, #ffc107 100%);
	box-shadow: 0 2px 6px rgba(255, 183, 77, 0.3);
}

/* Western Numerals Switch Custom Colors */
.western-numerals-switch :deep(.v-switch__track) {
	background-color: #f44336 !important;
	opacity: 1 !important;
}

.western-numerals-switch :deep(.v-switch--inset .v-switch__track) {
	background-color: #f44336 !important;
	opacity: 1 !important;
}

.western-numerals-switch :deep(.v-switch__thumb) {
	background-color: white !important;
}

.western-numerals-switch.v-input--is-focused :deep(.v-switch__track),
.western-numerals-switch:hover :deep(.v-switch__track) {
	background-color: #d32f2f !important;
}

/* Active state - Green */
.western-numerals-switch :deep(.v-selection-control--dirty .v-switch__track) {
	background-color: #4caf50 !important;
	opacity: 1 !important;
}

.western-numerals-switch :deep(.v-selection-control--dirty .v-switch--inset .v-switch__track) {
	background-color: #4caf50 !important;
	opacity: 1 !important;
}

.western-numerals-switch.v-input--is-focused :deep(.v-selection-control--dirty .v-switch__track),
.western-numerals-switch:hover :deep(.v-selection-control--dirty .v-switch__track) {
	background-color: #388e3c !important;
}

/* Dark theme adjustments for the switch */
:deep([data-theme="dark"]) .western-numerals-switch .v-switch__track,
:deep(.v-theme--dark) .western-numerals-switch .v-switch__track {
	background-color: #f44336 !important;
}

:deep([data-theme="dark"]) .western-numerals-switch .v-selection-control--dirty .v-switch__track,
:deep(.v-theme--dark) .western-numerals-switch .v-selection-control--dirty .v-switch__track {
	background-color: #4caf50 !important;
}
</style>
