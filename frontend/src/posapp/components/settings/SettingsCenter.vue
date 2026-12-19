<template>
	<div class="settings-center">
		<header class="settings-header">
			<span class="settings-logo" aria-hidden="true">P</span>
			<div>
				<p class="eyebrow">{{ __("POS Awesome / Administration") }}</p>
				<h1>{{ __("Settings Center") }}</h1>
			</div>
			<div class="settings-links">
				<a href="/app/pos-awesome">{{ __("Workspace") }} ↗</a>
				<button type="button" class="back-pos" :disabled="saving || dirty" @click="returnToPos">
					<span aria-hidden="true">←</span> {{ __("Back to POS") }}
				</button>
			</div>
		</header>
		<div class="settings-context">
			<label
				>{{ __("Company")
				}}<select
					v-model="company"
					aria-label="Company"
					:disabled="busy || !online || dirty || saving"
					@change="selectCompany"
				>
					<option v-for="item in companies" :key="item">{{ item }}</option>
				</select></label
			>
			<label
				>{{ __("Selling setup")
				}}<select
					v-model="profileName"
					aria-label="Selling setup"
					:disabled="busy || !online || dirty || saving"
					@change="loadSettings"
				>
					<option v-for="profile in companyProfiles" :key="profile.name">{{ profile.name }}</option>
				</select></label
			>
			<label
				>{{ __("Settings scope")
				}}<select v-model="scope" @change="changeScope" aria-label="Settings scope">
					<option value="all">{{ __("All scopes") }}</option>
					<option value="setup">{{ __("Selling setup") }}</option>
					<option value="company">{{ __("Company") }}</option>
					<option value="personal">{{ __("My preferences") }}</option>
					<option v-if="snapshot?.device" value="device">{{ __("Registered terminal") }}</option>
					<option value="terminal">{{ __("This browser") }}</option>
					<option value="app">{{ __("App / site") }}</option>
				</select></label
			>
			<button type="button" :disabled="busy || !online || dirty || saving" @click="loadContext">
				{{ __("Refresh settings") }}
			</button>
		</div>
		<p v-if="!online" class="settings-notice" role="status">
			{{
				__(
					"Connect to the server to view current settings. Unsaved changes stay in this tab until you leave.",
				)
			}}
		</p>
		<p v-else-if="error" class="settings-error" role="alert">{{ error }}</p>
		<p v-else-if="busy" class="settings-notice" role="status">{{ __("Loading authorized settings…") }}</p>
		<p v-else-if="!profiles.length" class="settings-notice">
			{{ __("No authorized selling setups are available.") }}
		</p>
		<template v-else-if="snapshot">
			<div class="settings-notice" role="status">
				{{
					notice ||
					(snapshot.read_only
						? __("View settings here. Use the original forms for changes.")
						: __(
								"Review one settings group at a time. Save or discard changes before switching groups.",
							))
				}}
			</div>
			<div v-if="dirty" class="draft-bar">
				<span v-if="siteDraft">{{ __("Site changes · all companies") }}</span>
				<strong
					>{{ edits.length }}
					{{ edits.length === 1 ? __("unsaved change") : __("unsaved changes") }}</strong
				>
				<button :disabled="saving" @click="discard">{{ __("Discard") }}</button>
				<span v-if="creditConflict" role="alert">{{
					__(
						"Enable Allow Partial Payment in Payments & Currency or turn off Allow Credit Sale in Customers & Credit.",
					)
				}}</span>
				<span v-else-if="exchangeConflict" role="alert">{{
					__("Enable Allow Return before enabling Item Exchange.")
				}}</span>
				<span v-else-if="invalid" role="alert">{{ __(validationError) }}</span>
				<button :disabled="invalid" class="review" @click="review?.showModal()">
					{{ __("Review changes") }}
				</button>
			</div>
			<dialog ref="review" class="review-panel" @cancel="saving && $event.preventDefault()">
				<h2>{{ __("Review changes") }}</h2>
				<p v-if="siteDraft" role="alert">
					{{
						__(
							"These site defaults apply across all companies. Profile return settings take precedence.",
						)
					}}
				</p>
				<p v-else-if="edits[0]?.scope === 'device'">
					{{ __("Verified terminal") }} · {{ snapshot.device?.reference }} ·
					{{ snapshot.profile.company }} / {{ snapshot.profile.name }}
				</p>
				<p v-else-if="edits[0]?.localKey">
					{{ __("Only this browser") }} · {{ edits[0]?.ui_section }}
				</p>
				<p v-else-if="edits[0]?.scope === 'personal'">
					{{ __("My preferences") }} · {{ snapshot.account?.user }}
				</p>
				<p v-else>{{ snapshot.profile.company }} / {{ snapshot.profile.name }}</p>
				<p v-if="activeProfile && activeProfile !== snapshot.profile.name && 'posa_ui_template' in draft" role="alert">
					{{ __("Your open shift uses") }} {{ activeProfile }}.
					{{ __("This change applies only to") }} {{ snapshot.profile.name }}.
				</p>
				<p v-if="minimumWidth" role="alert">
					{{ __("This window will use Classic until it is wide enough.") }}
					{{ __("Current width") }} {{ screenWidth }} px · {{ __("Required width") }} {{ minimumWidth }} px
				</p>
				<div v-for="row in edits" :key="row.id" class="difference">
					<strong
						>{{ __(snapshot.categories[row.category] || row.category) }} · {{ row.label }}</strong
					>
					<span
						>{{ __(settingValue(row)) }} →
						{{ __(settingValue({ ...row, value: draft[row.field] })) }}</span
					>
				</div>
				<p>
					{{
						__(
							"Returning to POS loads your active setup when online. On other registers, finish the sale before reloading. Language changes require a page reload.",
						)
					}}
				</p>
				<p
					v-if="edits.some((row) => row.columns && (draft[row.field] as SettingRow[]).length === 0)"
					role="alert"
				>
					{{
						__(
							"Clearing a list can remove restrictions or restore profile defaults. Check the empty lists before saving.",
						)
					}}
				</p>
				<p v-if="edits.some((row) => row.category === 'offline')">
					{{
						__(
							"Saving keeps pending invoices and cached data on this device. Cashier access duration changes the next time access is prepared online.",
						)
					}}
				</p>
				<p v-if="saveError" role="alert" class="settings-error">{{ saveError }}</p>
				<button :disabled="saving" @click="review?.close()">{{ __("Back to editing") }}</button>
				<button
					:disabled="saving || invalid || !dirty || !online"
					class="review"
					@click="save(false)"
				>
					{{ saving ? __("Saving…") : __("Save changes") }}
				</button>
				<button
					:disabled="saving || invalid || !dirty || !online"
					class="save-return"
					@click="save(true)"
				>
					{{ __("Save & Return to POS") }}
				</button>
			</dialog>
			<div class="settings-body">
				<nav class="settings-sidebar" :aria-label="__('Settings categories')">
					<strong class="nav-label">{{ __("Configuration") }}</strong>
					<button
						v-for="(label, key) in navigation"
						:key="key"
						type="button"
						:aria-current="!query && category === key ? 'page' : undefined"
						@click="chooseCategory(String(key))"
					>
						{{ __(label) }}
						<span v-if="key !== 'overview'" aria-hidden="true">{{ counts[key] || 0 }}</span>
					</button>
				</nav>
				<main ref="mainPanel" class="settings-main">
					<div class="settings-filters">
						<svg
							aria-hidden="true"
							viewBox="0 0 24 24"
							fill="none"
							stroke="currentColor"
							stroke-width="2"
						>
							<circle cx="10" cy="10" r="7" />
							<path d="m15 15 6 6" />
						</svg>
						<input
							v-model="query"
							type="search"
							:placeholder="__('Find a setting')"
							:aria-label="__('Search all settings')"
						/><select
							v-model="category"
							class="settings-mobile-category"
							:aria-label="__('Settings category')"
							@change="chooseCategory(category)"
						>
							<option v-for="(label, key) in navigation" :key="key" :value="key">
								{{ __(label) }}
							</option>
						</select>
					</div>
					<template v-if="category === 'overview' && !query">
						<h2>{{ __("Configure your POS") }}</h2>
						<p class="settings-count">
							{{ __("Choose a category or search across all settings.") }}
						</p>
						<div class="overview-grid">
							<button
								v-for="(label, key) in snapshot.categories"
								:key="key"
								@click="chooseCategory(String(key))"
							>
								{{ __(label) }} ↗
							</button>
						</div>
					</template>
					<template v-else>
						<div class="page-heading">
							<h2>
								{{
									query
										? __("Search results")
										: __(snapshot.categories[category] || "Settings")
								}}
							</h2>
							<span>{{
								query
									? __("All scopes")
									: scope === "setup"
										? profileName
										: scope === "all"
											? __("All scopes")
											: scopeLabel(scope)
							}}</span>
						</div>
						<div class="settings-count result-controls">
							<span>{{ visible.length }} {{ __("settings") }}</span>
							<button
								type="button"
								:aria-pressed="editableOnly"
								@click="editableOnly = !editableOnly"
							>
								{{ __("Editable only") }}
							</button>
						</div>
						<section v-for="(rows, section) in sections" :key="section" class="settings-group">
							<h3>{{ __(String(section)) }}</h3>
							<article
								v-for="row in rows"
								:key="row.id"
								class="settings-row"
								:class="{
									'check-row': row.type === 'Check',
									changed: !row.read_only && row.field in draft,
								}"
							>
								<div>
									<div class="setting-heading">
										<label
											v-if="row.read_only === false && row.type === 'Check'"
											class="edit-flag"
										>
											<input
												type="checkbox"
												:aria-label="row.label"
												:checked="Boolean(Number(draft[row.field] ?? row.value))"
												:disabled="locked(row)"
												@change="
													updateDraft(
														row,
														Number(($event.target as HTMLInputElement).checked),
													)
												"
											/>
											<span>{{
												__(Number(draft[row.field] ?? row.value) ? "On" : "Off")
											}}</span></label
										>
										<span v-else-if="row.type === 'Check'" class="flag-value">{{
											__(settingValue(row))
										}}</span>
										<h4>{{ row.label }}</h4>
									</div>
									<p v-if="row.description" class="settings-description">
										{{ plainDescription(row.description) }}
									</p>
									<p v-if="row.active_when" class="settings-description">
										{{ __("Active when enabled") }} · {{ row.active_when }}
									</p>
									<p v-if="row.read_only" class="edit-reason">
										<strong>{{ __("View only") }}</strong> · {{ editReason(row) }}
									</p>
									<p v-else-if="locked(row) && !saving" class="edit-reason">
										{{ __("Save or discard your current group first.") }}
									</p>
									<div class="settings-meta">
										<span :data-scope="row.scope">{{ scopeLabel(row.scope) }}</span
										><span>{{ row.source_doctype }}</span
										><a
											v-if="settingsOwnerLink(row)"
											:href="settingsOwnerLink(row)!"
											target="_blank"
											rel="noopener"
											>{{
												row.status === "rule_library"
													? __("Manage rules")
													: __("Open original form")
											}}
											↗</a
										>
										<span v-if="row.field in draft" class="change-marker">{{
											__("Changed")
										}}</span>
									</div>
								</div>
								<div v-if="row.type !== 'Check'" class="settings-value">
									<SettingsList
										v-if="row.read_only === false && row.columns"
										:columns="row.columns"
										:fixed="row.fixed_rows"
										:rows="(draft[row.field] ?? row.value) as SettingRow[]"
										:label="row.label"
										:disabled="locked(row)"
										@update="updateDraft(row, $event)"
									/>

									<input
										v-else-if="
											row.read_only === false &&
											['Int', 'Percent', 'Float', 'Currency'].includes(row.type)
										"
										class="edit-number"
										type="number"
										:min="row.minimum ?? 0"
										:max="
											row.type === 'Int'
												? (row.maximum ?? 2147483647)
												: row.field === 'posa_max_discount_allowed'
													? 100
													: undefined
										"
										:step="row.type === 'Int' ? 1 : 'any'"
										required
										:aria-label="row.label"
										:value="draft[row.field] ?? row.value"
										:disabled="locked(row)"
										@input="
											updateDraft(
												row,
												($event.target as HTMLInputElement).valueAsNumber,
											)
										"
									/>
									<input
										v-else-if="row.read_only === false && row.type === 'Data'"
										type="text"
										maxlength="140"
										:aria-label="row.label"
										:disabled="locked(row)"
										:value="draft[row.field] ?? row.value ?? ''"
										@input="updateDraft(row, ($event.target as HTMLInputElement).value)"
									/>
									<select
										v-else-if="
											row.read_only === false && (row.type === 'Select' || row.choices)
										"
										:aria-label="row.label"
										:disabled="locked(row)"
										:value="draft[row.field] ?? row.value ?? ''"
										@change="updateDraft(row, ($event.target as HTMLSelectElement).value)"
									>
										<option v-if="row.choices && !row.required" value="">
											{{ __("Not set") }}
										</option>
										<option v-else-if="!row.value" disabled value="">
											{{ __("Not set") }}
										</option>
										<option
											v-for="choice in row.choices ?? row.options?.split(/\r?\n/)"
											:key="choice"
											:value="choice"
										>
											{{ row.choices ? choice : __(choice) }}
										</option>
									</select>
									<pre
										v-else-if="row.type === 'Table' || row.type === 'Table MultiSelect'"
										>{{ settingValue(row) }}</pre
									>
									<span v-else>{{ __(settingValue(row)) }}</span>
								</div>
							</article>
						</section>
						<p v-if="!visible.length" class="settings-notice">
							{{ __("No settings in this scope. Try another category or search.") }}
						</p>
					</template>
				</main>
			</div>
		</template>
	</div>
</template>

<script setup lang="ts">
import { resolvePosUiTemplate, RETAIL_MIN_WIDTH, COUNTER_GRID_MIN_WIDTH, POS_UI_TEMPLATE_RETAIL } from "../../utils/posUiTemplate";
import { preferenceGroup } from "../../services/settingsPreferences";
import SettingsList from "./SettingsList.vue";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import {
	settingsService,
	settingValue,
	settingsOwnerLink,
	type SettingsProfile,
	type SettingsSnapshot,
	type SettingEntry,
	type SettingDraft,
	type SettingRow,
} from "../../services/settingsService";
const __ = (text: string) => (typeof window.__ === "function" ? window.__(text) : text);
const router = useRouter();
const online = ref(navigator.onLine);
const busy = ref(false);
const error = ref("");
const profiles = ref<SettingsProfile[]>([]);
const company = ref("");
const profileName = ref("");
const activeProfile = ref("");
const screenWidth = ref(window.innerWidth);
function measureWidth() {
	screenWidth.value = window.innerWidth;
}
let requestedProfile = new URLSearchParams(window.location.search).get("profile");
const scope = ref("setup");
const category = ref("sales");
const query = ref("");
const editableOnly = ref(false);
function editReason(row: SettingEntry) {
	if (row.reason) return row.reason;
	if (row.status === "rule_library") return __("Open Manage rules to edit individual barcode rules.");
	if (!row.available) return __("This field is not available on this site.");
	if (row.field.startsWith("layout__")) return __("Using the default layout. Customize it in POS first.");
	if (row.source_doctype === "Browser") return __("Check browser storage and refresh settings.");
	if (row.scope === "company") return __("Shared company default. Edit it in Company.");
	if (row.field.startsWith("site__"))
		return __("Requires System Manager access and permission to edit this field.");
	if (row.scope === "app") return __("This applies across the site. Use the original ERPNext form.");
	if (row.field === "update_stock") return __("ERPNext controls this field.");
	if (row.field === "payments") return __("Manage payment methods and their defaults in POS Profile.");
	if (row.field === "posa_allow_item_exchange")
		return __("Requires Sales Invoice mode and access to the returns settings.");
	return __("Use the original POS Profile form to manage this setting.");
}
const snapshot = ref<SettingsSnapshot | null>(null);
let request = 0;
const draft = ref<Record<string, SettingDraft>>({});
const edits = computed(
	() => snapshot.value?.settings.filter((row) => row.read_only === false && row.field in draft.value) || [],
);
const siteDraft = computed(() => edits.value[0]?.scope === "app");
function locked(row: SettingEntry) {
	return saving.value || (dirty.value && preferenceGroup(edits.value[0]!) !== preferenceGroup(row));
}
const dirty = computed(() => edits.value.length > 0);
const saving = ref(false);
const saveError = ref("");
const notice = ref("");
const review = ref<HTMLDialogElement>();
const minimumWidth = computed(() => {
	const resolution = resolvePosUiTemplate({ posa_ui_template: draft.value.posa_ui_template }, screenWidth.value);
	if (!resolution.fallbackReason) return 0;
	return resolution.configuredTemplate === POS_UI_TEMPLATE_RETAIL ? RETAIL_MIN_WIDTH : COUNTER_GRID_MIN_WIDTH;
});
const creditConflict = computed(() => {
	const credit = "posa_allow_credit_sale";
	const partial = "posa_allow_partial_payment";
	if (!(credit in draft.value || partial in draft.value)) return false;
	const effective = (field: string) =>
		draft.value[field] ?? snapshot.value?.settings.find((row) => row.field === field)?.value;
	return Number(effective(credit)) === 1 && Number(effective(partial)) === 0;
});
const exchangeConflict = computed(
	() =>
		draft.value.posa_allow_item_exchange === 1 &&
		Number(
			draft.value.posa_allow_return ??
				snapshot.value?.settings.find((row) => row.field === "posa_allow_return")?.value,
		) !== 1,
);
const validationError = computed(() => {
	if (edits.value.some((row) => row.field.startsWith("shortcut__"))) {
		const keys = snapshot
			.value!.settings.filter((row) => row.field.startsWith("shortcut__"))
			.map((row) => draft.value[row.field] ?? row.value);
		if (new Set(keys).size !== keys.length) return "Assign a different function key to each action.";
	}
	for (const row of edits.value) {
		const value = draft.value[row.field];
		if (Array.isArray(value) && row.columns) {
			const columns = row.columns;
			if (value.some((item) => columns.some((col) => col.choices && !col.optional && !item[col.field])))
				return "Complete each list row or remove it.";
			if (new Set(value.map((item) => item[columns[0]!.field])).size !== value.length)
				return "Remove duplicate list entries before review.";
		}
		if (row.type === "Data" && /[<>]/.test(String(value)))
			return "Remove angle brackets from text fields.";
		if (typeof value !== "number") continue;
		if (row.field === "site__posa_dashboard_low_stock_alert_threshold" && (value < 1 || value > 9999))
			return "Enter a site threshold from 1 to 9999.";
		if (
			row.minimum != null &&
			row.maximum != null &&
			(!Number.isInteger(value) || value < row.minimum || value > row.maximum)
		)
			return "Enter a whole number of hours within the cashier access range shown in the setting.";
		if (row.type === "Int" && (!Number.isInteger(value) || value < 0 || value > 2147483647))
			return "Enter whole numbers from 0 to 2147483647.";
		if (row.type === "Currency" || row.type === "Float" || row.type === "Percent") {
			if (!Number.isFinite(value) || value < 0 || value >= 1e12 || Number(value.toFixed(9)) !== value)
				return "Enter a nonnegative number below one trillion with up to nine decimal places.";
			if (row.field === "posa_max_discount_allowed" && value > 100)
				return "Maximum discount cannot exceed 100%.";
		}
	}
	return "";
});
const invalid = computed(() => creditConflict.value || exchangeConflict.value || !!validationError.value);
function updateDraft(row: SettingEntry, value: SettingDraft) {
	notice.value = saveError.value = "";

	if (Array.isArray(value) && row.columns) {
		const columns = row.columns;
		const original = row.value as SettingRow[];
		if (
			value.length === original.length &&
			value.every((item, i) => columns.every((col) => item[col.field] === original[i]?.[col.field]))
		)
			delete draft.value[row.field];
		else draft.value[row.field] = value;
		return;
	}
	const original =
		row.choices || row.type === "Data"
			? (row.value ?? "")
			: row.type === "Select" || row.value == null
				? row.value
				: Number(row.value);
	if (value === original) delete draft.value[row.field];
	else draft.value[row.field] = value;
}
function discard() {
	draft.value = {};
	saveError.value = notice.value = "";
	review.value?.close();
}
function warnBeforeLeaving(event: BeforeUnloadEvent) {
	if (dirty.value) {
		event.preventDefault();
		event.returnValue = "";
	}
}
function returnToPos() {
	if (dirty.value || saving.value) return;
	void router.push("/pos");
}
async function save(returnAfterSave: boolean) {
	if (!online.value || saving.value || !snapshot.value || invalid.value || !dirty.value) return;
	const id = ++request;
	saving.value = true;
	saveError.value = "";
	try {
		const device = edits.value[0]?.scope === "device";
		const local = !!edits.value[0]?.localKey;
		const personal = edits.value[0]?.scope === "personal";
		const theme = draft.value.my__theme;
		const result = await settingsService.save(snapshot.value, { ...draft.value });
		if (id !== request) return;
		if ("posa_ui_template" in draft.value && result.profile.name === activeProfile.value) {
			const template = result.settings.find((r) => r.field === "posa_ui_template")?.value;
			if (typeof template === "string" && template === draft.value.posa_ui_template) {
				try {
					const { updateSavedInterface } = await import("../../services/savedInterface");
					await updateSavedInterface(result.profile, template);
				} catch (err) {
					// The server already committed. The shift check will fetch the full profile on return.
					console.warn("Unable to update cached POS interface", err);
				}
			}
		}
		if (id !== request) return;
		snapshot.value = result;
		discard();
		if (device) {
			notice.value = __("Terminal settings saved. No print job was sent.");
		} else if (local || personal) {
			notice.value = local
				? __("Browser settings saved. Return to POS to use them.")
				: __("Preferences saved. Reload to apply language changes.");
			if (typeof theme === "string") {
				try {
					const { default: themeState } = await import("../../composables/core/useTheme");
					themeState.setTheme(theme.toLowerCase() as "light" | "dark" | "automatic", false);
				} catch {
					notice.value = __("Account saved. Reload to apply the theme.");
				}
			}
		} else {
			notice.value = __("Settings saved. Return to POS to load your active setup.");
		}
		if (returnAfterSave && request === id) await router.push("/pos");
	} catch (err) {
		if (id === request) saveError.value = failure(err);
	} finally {
		saving.value = false;
	}
}
const companies = computed(() => [...new Set(profiles.value.map((p) => p.company))]);
const companyProfiles = computed(() => profiles.value.filter((p) => p.company === company.value));
const mainPanel = ref<HTMLElement | null>(null);
watch([category, query, scope, editableOnly], () => {
	if (mainPanel.value) mainPanel.value.scrollTop = 0;
});
const navigation = computed<Record<string, string>>(() => ({
	overview: "Overview",
	...snapshot.value?.categories,
}));
const counts = computed(() => {
	const totals: Record<string, number> = {};
	for (const row of snapshot.value?.settings ?? []) {
		if (scope.value === "all" || scope.value === row.scope)
			totals[row.category] = (totals[row.category] ?? 0) + 1;
	}
	return totals;
});
const visible = computed(() => {
	const search = query.value.trim().toLowerCase();
	return (snapshot.value?.settings || []).filter(
		(row) =>
			(!editableOnly.value || !row.read_only) &&
			(search || scope.value === "all" || scope.value === row.scope) &&
			(search
				? [
						row.label,
						row.field,
						row.description || "",
						snapshot.value?.categories[row.category] || "",
					]
						.join(" ")
						.toLowerCase()
						.includes(search)
				: row.category === category.value),
	);
});
const salesOrder = ["Price lists & rates", "Discounts", "Cost protection", "Invoice options"];
const sections = computed(() => {
	const ordered =
		category.value === "sales" && !query.value
			? [...visible.value].sort(
					(a, b) => salesOrder.indexOf(a.ui_section) - salesOrder.indexOf(b.ui_section),
				)
			: visible.value;
	return ordered.reduce<Record<string, SettingEntry[]>>((groups, row) => {
		(groups[row.ui_section] ||= []).push(row);
		return groups;
	}, {});
});
function changeScope() {
	const match = snapshot.value?.settings.find((row) => row.scope === scope.value);
	if (match) chooseCategory(match.category);
}
function chooseCategory(key: string) {
	if (
		key !== "overview" &&
		scope.value !== "all" &&
		!snapshot.value?.settings.some((row) => row.category === key && row.scope === scope.value)
	)
		scope.value = "all";
	category.value = key;
	query.value = "";
}
function scopeLabel(key: string) {
	return __(
		(
			{
				personal: "My preferences",
				terminal: "This browser",
				device: "Registered terminal",
				setup: "Selling setup",
				app: "App / site",
				company: "Company",
			} as Record<string, string>
		)[key] || key,
	);
}
function plainDescription(value: string) {
	return value.replace(/<[^>]*>/g, " ");
}
function failure(err: unknown) {
	return err instanceof Error ? err.message : __("Unable to load settings. Check permissions and retry.");
}
async function loadContext() {
	const id = ++request;
	snapshot.value = null;
	error.value = "";
	busy.value = true;
	try {
		const result = await settingsService.context();
		if (id !== request || !online.value) return;
		profiles.value = result.profiles;
		activeProfile.value = result.active_profile || "";
		if (!requestedProfile && !profileName.value && activeProfile.value) {
			const active = profiles.value.find((profile) => profile.name === activeProfile.value);
			if (active) {
				company.value = active.company;
				profileName.value = active.name;
			}
		}
		if (requestedProfile) {
			const target = profiles.value.find((profile) => profile.name === requestedProfile);
			if (!target) throw new Error(__("This selling setup is unavailable or access was denied."));
			company.value = target.company;
			profileName.value = target.name;
			requestedProfile = null;
		}
		if (!companies.value.includes(company.value)) company.value = companies.value[0] || "";
		if (!companyProfiles.value.some((p) => p.name === profileName.value))
			profileName.value = companyProfiles.value[0]?.name || "";
		await loadSettings();
	} catch (err) {
		if (id === request) {
			profiles.value = [];
			error.value = failure(err);
		}
	} finally {
		if (id === request) busy.value = false;
	}
}
async function loadSettings() {
	notice.value = "";
	const id = ++request;
	snapshot.value = null;
	error.value = "";
	busy.value = true;
	const selected = companyProfiles.value.find((p) => p.name === profileName.value);
	try {
		if (!selected || !online.value) return;
		const result = await settingsService.read(selected);
		if (id === request && online.value) {
			snapshot.value = result;
			if (!(category.value in navigation.value))
				category.value = Object.keys(result.categories)[0] || "sales";
		}
	} catch (err) {
		if (id === request) error.value = failure(err);
	} finally {
		if (id === request) busy.value = false;
	}
}
function selectCompany() {
	profileName.value = companyProfiles.value[0]?.name || "";
	void loadSettings();
}
function networkChanged() {
	online.value = navigator.onLine;
	if (!online.value) {
		++request;
		if (dirty.value) {
			notice.value = __(
				"Connection interrupted. Review your draft before saving. If you already tried to save, refresh to verify the result.",
			);
		} else snapshot.value = null;
		busy.value = false;
	} else if (!dirty.value) void loadContext();
}
onMounted(() => {
	window.addEventListener("resize", measureWidth);
	window.addEventListener("beforeunload", warnBeforeLeaving);
	window.addEventListener("online", networkChanged);
	window.addEventListener("offline", networkChanged);
	if (online.value) void loadContext();
});
onBeforeUnmount(() => {
	window.removeEventListener("resize", measureWidth);
	window.removeEventListener("beforeunload", warnBeforeLeaving);
	++request;
	window.removeEventListener("online", networkChanged);
	window.removeEventListener("offline", networkChanged);
});
</script>

<style scoped>
.draft-bar,
.difference {
	display: flex;
	align-items: center;
	justify-content: flex-end;
	gap: 10px;
	flex-wrap: wrap;
}

.setting-heading,
.edit-flag {
	display: flex;
	gap: 12px;
	align-items: center;
}
.edit-flag {
	margin: 0;
	gap: 8px;
	flex: none;
	min-height: 44px;
	min-width: 82px;
	font-size: 16px;
	font-weight: 600;
	cursor: pointer;
}
.flag-value,
.change-marker {
	border-radius: 6px;
	padding: 3px 9px;
	font-weight: 600;
}
.flag-value {
	min-width: 52px;
	text-align: center;
	background: #e9eef4;
	color: #35465c;
}
.change-marker {
	background: #ffebcb;
	color: #804406;
}
.edit-number {
	width: 10rem;
}
.settings-center .edit-flag input {
	--checkbox-size: 44px;
	margin: 0;
	--checkbox-right-margin: 0px;
	appearance: none;
	position: relative;
	width: 44px;
	height: 26px;
	padding: 0;
	border: 0;
	border-radius: 20px;
	background: #647183;
	cursor: pointer;
	flex: none;
}
.edit-flag input::before {
	content: "";
	position: absolute;
	top: 3px;
	inset-inline-start: 3px;
	width: 20px;
	height: 20px;
	background: white;
	border-radius: 50%;
	box-shadow: 0 1px 2px #0003;
}
.settings-center .edit-flag input:checked {
	background: #c75d00;
}
.edit-flag input:checked::before {
	inset-inline-start: 21px;
}
.edit-flag input:disabled {
	opacity: 0.5;
	cursor: not-allowed;
}
.draft-bar {
	position: sticky;
	top: 0;
	z-index: 2;
	background: var(--pos-surface, white);
	padding: 12px 20px;
	border-bottom: 1px solid #ccc;
}
.draft-bar strong {
	margin-inline-end: auto;
}
.settings-center button.review {
	background: #ed8b19;
	color: #231608;
	font-weight: 600;
}
.review-panel {
	margin: auto;
	padding: 22px;
	width: min(540px, 92vw);
	max-height: 85dvh;
	border: 0;
	border-radius: 14px;
	color: inherit;
	background: var(--pos-surface, white);
	overflow-wrap: anywhere;
}
.review-panel::backdrop {
	background: #15223688;
}
.review-panel p {
	margin: 14px 0;
}
.difference {
	justify-content: space-between;
	border-top: 1px solid #ddd;
	padding: 12px 0;
}
.review-panel button {
	margin: 4px;
}

.settings-center {
	color: var(--pos-text-primary, #17212c);
	background: var(--pos-bg-primary, #f6f7f9);
	min-height: 100dvh;
	font-size: 16px;
	line-height: 1.45;
	width: 100%;
	min-width: 0;
}
.settings-header {
	display: flex;
	align-items: center;
	gap: 12px;
	padding: 15px 24px;
	background: var(--pos-surface, #fff);
	border-bottom: 1px solid #ddd;
}
.settings-logo {
	display: grid;
	place-items: center;
	flex: none;
	width: 36px;
	height: 36px;
	border-radius: 10px;
	background: #f58b16;
	color: #17212c;
	font-size: 20px;
	font-weight: 800;
}
.settings-links {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 10px;
	margin-inline-start: auto;
}
.settings-center .back-pos,
.settings-center .save-return {
	background: #233649;
	color: white;
	font-weight: 600;
	border-color: transparent;
}
.back-pos span {
	display: inline-block;
	margin-inline-end: 4px;
}
[dir="rtl"] .back-pos span {
	transform: scaleX(-1);
}
.settings-links button:hover:not(:disabled),
.save-return:hover:not(:disabled) {
	background: #324e68;
}
.eyebrow {
	font-size: 14px;
	margin: 0;
	color: var(--pos-text-secondary, #556579);
}
h1 {
	font-size: 26px;
	font-weight: 750;
	letter-spacing: -0.4px;
	margin: 0;
}
.settings-center a {
	color: var(--pos-primary, #216797);
	font-size: 14px;
}
.settings-context {
	display: flex;
	flex-wrap: wrap;
	gap: 14px;
	padding: 12px 24px;
	background: var(--pos-surface, white);
	border-bottom: 1px solid #e0e4e8;
	align-items: end;
}
.settings-context label {
	display: flex;
	flex-direction: column;
	gap: 5px;
	flex: 1 1 170px;
	max-width: 270px;
	text-transform: uppercase;
	letter-spacing: 0.6px;
	font-size: 14px;
	font-weight: 600;
}
.settings-center select,
.settings-center input,
.settings-center button {
	font: inherit;
	font-size: 16px;
	min-width: 0;
	max-width: 100%;
	padding: 9px 12px;
	border: 1px solid #d8dfe5;
	border-radius: 8px;
	background: var(--pos-surface, #fff);
	color: inherit;
}
.settings-context label select {
	font-size: 16px;
	letter-spacing: 0;
	text-transform: none;
	width: 100%;
	appearance: auto;
}
.settings-center button {
	cursor: pointer;
}
.settings-center button:disabled {
	opacity: 0.5;
	cursor: wait;
}
.settings-notice,
.settings-error {
	margin: 12px 24px;
	padding: 12px 16px;
	background: #edf5fa;
	color: #365d76;
	border-radius: 8px;
	font-size: 16px;
}
.settings-error {
	background: #ffebee;
	color: #9b2432;
}
.settings-body {
	display: grid;
	grid-template-columns: 248px minmax(0, 1fr);
	gap: 0;
	max-width: 1600px;
	margin: auto;
}
.settings-sidebar {
	padding: 20px 14px;
	background: var(--pos-surface, #fafbfc);
	border-inline-end: 1px solid #e0e4e8;
	display: flex;
	flex-direction: column;
	gap: 3px;
	align-self: start;
}
.nav-label {
	font-size: 13px;
	letter-spacing: 1.2px;
	text-transform: uppercase;
	color: #637183;
	padding: 0 12px 9px;
}
.settings-sidebar button span {
	font-size: 13px;
	color: #637183;
}
.settings-sidebar button {
	display: flex;
	justify-content: space-between;
	align-items: center;
	gap: 6px;
	font-weight: 550;
	text-align: start;
	font-size: 16px;
	border: 0;
	background: transparent;
}
.settings-sidebar button:hover {
	background: #f58b1617;
}
.settings-sidebar [aria-current="page"] {
	box-shadow: inset 3px 0 #f58b16;
	background: #fff0de;
	color: #8e520d;
	font-weight: 700;
}
.settings-main {
	container-type: inline-size;
	min-width: 0;
	padding: 12px 24px 32px;
}
.settings-filters {
	position: relative;
	display: flex;
	gap: 10px;
}
.settings-filters svg {
	position: absolute;
	inset-inline-start: 12px;
	top: 11px;
	width: 18px;
	color: #637183;
	pointer-events: none;
}
.settings-filters input {
	padding-inline-start: 38px;
	font-size: 16px;
	width: 100%;
}
.settings-mobile-category {
	display: none;
}
.overview-grid {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(min(225px, 100%), 1fr));
	gap: 12px;
	margin-top: 16px;
}
.overview-grid button {
	text-align: start;
	padding: 18px;
	font-size: 16px;
	font-weight: 600;
}
.overview-grid button:hover {
	border-color: #e87f0b;
}
.page-heading {
	display: flex;
	justify-content: space-between;
	gap: 8px;
	align-items: center;
	flex-wrap: wrap;
	margin-top: 10px;
}
.page-heading span {
	background: #fff0de;
	color: #8e520d;
	padding: 4px 8px;
	font-size: 14px;
	font-weight: 650;
	border-radius: 5px;
	overflow-wrap: anywhere;
}
.settings-main h2 {
	font-weight: 700;
	font-size: 23px;
	margin: 0 0 3px;
}
.settings-count {
	color: var(--pos-text-secondary, #556579);
	font-size: 14px;
}
.result-controls {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 8px;
	flex-wrap: wrap;
}
.settings-center .result-controls button {
	font-size: 14px;
	padding: 5px 10px;
	color: var(--pos-text-primary, #17212c);
}
.settings-center .result-controls button[aria-pressed="true"] {
	background: #233649;
	color: white;
}
.edit-reason {
	font-size: 14px;
	line-height: 1.45;
	margin: 6px 0;
	overflow-wrap: anywhere;
	color: var(--pos-text-secondary, #526278);
}
.edit-reason strong {
	color: #8e520d;
	background: #fff0de;
	padding: 2px 5px;
	border-radius: 4px;
}
.settings-group {
	display: grid;
	grid-template-columns: minmax(0, 1fr);
	gap: 10px;
	margin-top: 18px;
}
@container (min-width: 720px) {
	.settings-group {
		grid-template-columns: repeat(2, minmax(0, 1fr));
	}
	.settings-row:last-child:nth-child(even) {
		grid-column: 1 / -1;
	}
}

.settings-group h3 {
	font-weight: 700;
	grid-column: 1 / -1;
	font-size: 19px;
	margin: 0;
}
.settings-row {
	display: grid;
	grid-template-columns: minmax(0, 1fr) minmax(0, min(40%, 290px));
	gap: 12px;
	padding: 11px 14px;
	border: 1px solid #dfe4e8;
	border-radius: 10px;
	background: var(--pos-surface, #fff);
	min-width: 0;
	align-items: start;
}
.settings-row.check-row {
	display: block;
}
.settings-row:hover,
.settings-row:focus-within {
	background: #f58b160b;
}
.settings-row.changed {
	background: #f58b1617;
	border-inline-start: 4px solid #f58b16;
	padding-inline-start: 11px;
}
@container (min-width:720px) and (max-width: 1030px) {
	.settings-row {
		grid-template-columns: minmax(0, 1fr);
		align-content: start;
	}
	.settings-value {
		text-align: start;
	}
}
.settings-row > div {
	min-width: 0;
}
.settings-value :is(input, select) {
	max-width: 100%;
}

.settings-row h4 {
	font-weight: 650;
	font-size: 18px;
	line-height: 1.4;
	margin: 0;
	min-width: 0;
	overflow-wrap: anywhere;
}
.settings-description {
	font-size: 16px;
	margin: 5px 0;
	color: var(--pos-text-secondary, #556579);
	overflow-wrap: anywhere;
}
.settings-meta {
	margin-top: 6px;
	overflow-wrap: anywhere;
	align-items: center;
	display: flex;
	flex-wrap: wrap;
	gap: 7px;
	font-size: 13px;
	color: var(--pos-text-secondary, #556579);
}
.settings-meta span:first-child {
	background: #fff0de;
	color: #8e520d;
	padding: 2px 6px;
	border-radius: 4px;
}
.settings-meta [data-scope="app"] {
	background: #efeafd;
	color: #6949a1;
}
.settings-meta [data-scope="company"] {
	background: #e5f2fb;
	color: #265f87;
}
.settings-meta [data-scope="personal"] {
	background: #ebefff;
	color: #5163a0;
}
.settings-meta :is([data-scope="terminal"], [data-scope="device"]) {
	background: #e4f4eb;
	color: #247849;
}
.settings-value {
	min-width: 0;
	text-align: end;
	display: flex;
	flex-direction: column;
	gap: 8px;
	font-size: 16px;
	overflow-wrap: anywhere;
}
.settings-value pre {
	font: 14px/1.5 monospace;
	max-height: 200px;
	overflow: auto;
	text-align: start;
	background: var(--pos-bg-primary, #f6f7f9);
	padding: 8px;
	white-space: pre-wrap;
	overflow-wrap: anywhere;
}
.settings-center :focus-visible {
	outline: 3px solid #8ac6ff;
	outline-offset: 2px;
}
@media (min-width: 981px) and (min-height: 650px) {
	.settings-center {
		display: flex;
		flex-direction: column;
		height: 100dvh;
	}
	.settings-body {
		width: 100%;
		flex: 1;
		min-height: 0;
		grid-template-rows: minmax(0, 1fr);
	}
	.settings-sidebar,
	.settings-main {
		overflow: auto;
		align-self: stretch;
	}
	.settings-filters {
		position: sticky;
		top: 0;
		background: var(--pos-bg-primary, #f6f7f9);
		z-index: 1;
		padding-bottom: 10px;
	}
}
@media (max-width: 980px) {
	.settings-header,
	.settings-context {
		padding: 14px;
	}
	.settings-context label {
		max-width: none;
		flex-basis: 140px;
	}
	.settings-notice,
	.settings-error {
		margin: 12px 14px;
	}
	.settings-body {
		display: block;
	}
	.settings-sidebar {
		display: none;
	}
	.settings-mobile-category {
		display: block;
		width: 100%;
	}
	.settings-filters {
		flex-wrap: wrap;
	}
	.settings-main {
		padding: 12px 14px;
	}
	.settings-row {
		grid-template-columns: minmax(0, 1fr);
		gap: 12px;
		padding: 13px;
	}
	.settings-header a {
		max-width: 110px;
	}
	.settings-value {
		text-align: start;
	}
	.settings-row.changed {
		padding-inline-start: 10px;
	}
	.settings-header {
		flex-wrap: wrap;
	}
	.settings-context label {
		min-width: 0;
	}
}
</style>
