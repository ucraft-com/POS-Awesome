<template>
	<v-sheet
		class="pos-header-bar px-4 py-3 mb-2"
		:class="{ 'pos-header-bar--compact': compact, 'pos-header-bar--inline': inlineControls }"
		rounded="lg"
		elevation="1"
	>
		<v-row align="center" dense>
			<!-- Posting Date -->
			<v-col
				v-if="pos_profile?.posa_allow_change_posting_date"
				cols="12"
				sm="6"
				:md="showPriceList ? 4 : 5"
				:lg="showPriceList ? 4 : 5"
				class="py-1"
			>
				<VueDatePicker
					ref="postingDatePicker"
					v-model="internal_posting_date_display"
					model-type="format"
					format="dd-MM-yyyy"
					auto-apply
					teleport
					:placeholder="placeholderText"
					:aria-label="placeholderText"
					class="pos-date-picker"
					@update:model-value="onUpdate"
				/>
			</v-col>

			<!-- Price List -->
			<v-col
				v-if="showPriceList"
				cols="12"
				sm="6"
				md="4"
				lg="4"
				class="py-1"
			>
				<v-select
					:model-value="priceList"
					:items="priceLists"
					:label="priceListLabel"
					:disabled="priceListDisabled || !priceLists?.length"
					density="comfortable"
					variant="solo"
					color="primary"
					hide-details
					prepend-inner-icon="mdi-tag-multiple"
					class="sleek-select"
					@update:model-value="onPriceListUpdate"
				/>
			</v-col>

			<!-- Customer Balance -->
			<v-col
				v-if="showBalance && (pos_profile?.posa_allow_change_posting_date || showStandaloneBalance)"
				cols="12"
				:sm="showPriceList ? 12 : 6"
				:md="showPriceList ? 4 : 7"
				:lg="showPriceList ? 4 : 7"
				class="py-1 posting-balance-column"
			>
				<div class="balance-container">
					<span class="balance-label">{{ __("Customer Balance") }}</span>

					<v-skeleton-loader
						v-if="balance_loading"
						type="chip"
						width="120"
						class="balance-skeleton"
					/>

					<v-chip
						v-else-if="!hasBalance"
						size="small"
						variant="tonal"
						class="balance-chip font-weight-bold"
					>
						<span class="balance-amount">{{ formattedBalance }}</span>
					</v-chip>

					<v-tooltip
						v-else-if="isNegative"
						location="bottom"
						:text="__('Account is overdrawn')"
					>
						<template #activator="{ props: tooltipProps }">
							<v-chip
								v-bind="tooltipProps"
								size="small"
								color="error"
								variant="elevated"
								class="balance-chip font-weight-bold"
							>
								<v-icon start icon="mdi-alert-circle" size="14" />
								<span class="balance-amount">{{ formattedBalance }}</span>
							</v-chip>
						</template>
					</v-tooltip>

					<v-chip
						v-else
						size="small"
						color="success"
						variant="tonal"
						class="balance-chip font-weight-bold"
					>
						<span class="balance-amount">{{ formattedBalance }}</span>
					</v-chip>
					<v-btn v-if="customer" size="small" variant="text" @click="openCreditSummary">
						{{ __("Credit summary") }}
					</v-btn>
				</div>
			</v-col>
		</v-row>
		<v-dialog v-model="creditSummaryOpen" max-width="440">
			<v-card>
				<v-card-title>{{ __("Customer credit summary") }}</v-card-title>
				<v-card-text aria-live="polite">
					<p v-if="creditSummaryLoading">{{ __("Loading credit summary…") }}</p>
					<p v-else-if="!online">{{ __("Credit summary requires a connection.") }}</p>
					<template v-else-if="creditSummary">
						<p class="mb-3">{{ creditSummary.company }} · {{ creditSummary.currency }} · {{ creditSummary.as_of }}</p>
						<dl>
							<dt>{{ __("Outstanding invoices") }}</dt>
							<dd>{{ formatCreditTotals(creditSummary.outstanding) }}</dd>
							<dt>{{ __("Overdue invoices") }}</dt>
							<dd>{{ formatCreditTotals(creditSummary.overdue) }}</dd>
							<dt>{{ __("Available credit") }}</dt>
							<dd>{{ formatCreditAmount(creditSummary.available_credit, creditSummary.currency) }}</dd>
							<dt>{{ __("Last payment") }}</dt>
							<dd v-if="creditSummary.last_payment">
								{{ formatCreditAmount(creditSummary.last_payment.amount, creditSummary.last_payment.currency) }} · {{ creditSummary.last_payment.date }}
							</dd>
							<dd v-else>{{ __("Unavailable") }}</dd>
						</dl>
					</template>
					<p v-else>{{ __("Credit summary is unavailable.") }}</p>
				</v-card-text>
				<v-card-actions>
					<v-spacer />
					<v-btn @click="creditSummaryOpen = false">{{ __("Close") }}</v-btn>
				</v-card-actions>
			</v-card>
		</v-dialog>
	</v-sheet>
</template>

<script setup lang="ts">
import { ref, watch, computed } from "vue";
import type { POSProfile } from "../../../types/models";

interface Props {
	compact?: boolean;
	inlineControls?: boolean;
	customer?: string;
	online?: boolean;
	showStandaloneBalance?: boolean;
	pos_profile: POSProfile | Record<string, any>;
	posting_date_display?: string;
	customer_balance?: number | null;
	customer_balance_currency?: string;
	balance_loading?: boolean;
	formatCurrency: (val: number | undefined, currency?: string) => string;
	priceList?: string;
	priceLists?: string[];
	showPriceList?: boolean;
	priceListDisabled?: boolean;
}

const props = defineProps<Props>();

const __ = (str: string) => (window.__ ? window.__(str) : str);

const emit = defineEmits<{
	"update:posting_date_display": [val: string];
	"update:priceList": [val: string];
}>();

const internal_posting_date_display = ref(props.posting_date_display);
const postingDatePicker = ref<any>(null);

const showBalance = computed(() => !!props.pos_profile?.posa_show_customer_balance);

type CreditSummary = {
	company: string;
	currency: string;
	as_of: string;
	outstanding: Record<string, number> | null;
	overdue: Record<string, number> | null;
	available_credit: number | null;
	last_payment: { date: string; amount: number; currency: string } | null;
};

const creditSummaryOpen = ref(false);
const creditSummaryLoading = ref(false);
const creditSummary = ref<CreditSummary | null>(null);
let creditSummaryRequest = 0;
watch(
	() => [props.customer, props.pos_profile?.name, props.pos_profile?.company, props.online],
	() => {
		creditSummaryRequest += 1;
		creditSummary.value = null;
		creditSummaryLoading.value = false;
		creditSummaryOpen.value = false;
	},
	{ flush: "sync" },
);

async function openCreditSummary() {
	const request = ++creditSummaryRequest;
	creditSummary.value = null;
	creditSummaryOpen.value = true;
	if (!props.online) return;
	creditSummaryLoading.value = true;
	try {
		const result = await window.frappe.call({
			method: "posawesome.posawesome.api.customers.get_customer_credit_summary",
			args: {
				customer: props.customer,
				pos_profile: props.pos_profile.name,
				company: props.pos_profile.company,
			},
			silent: true,
		});
		if (request === creditSummaryRequest) creditSummary.value = result.message || null;
	} catch {
		if (request === creditSummaryRequest) creditSummary.value = null;
	} finally {
		if (request === creditSummaryRequest) creditSummaryLoading.value = false;
	}
}

function formatCreditAmount(amount: number | null, currency: string) {
	if (amount === null || !currency) return __("Unavailable");
	return new Intl.NumberFormat(undefined, {
		style: "currency",
		currency,
		currencyDisplay: "code",
	}).format(amount);
}

function formatCreditTotals(totals: Record<string, number> | null) {
	if (!totals) return __("Unavailable");
	const rows = Object.entries(totals);
	return rows.length
		? rows.map(([currency, amount]) => formatCreditAmount(amount, currency)).join(" · ")
		: formatCreditAmount(0, creditSummary.value?.currency || "");
}

const placeholderText = computed(() => __("Posting Date"));
const priceListLabel = computed(() => __("Price List"));

const hasBalance = computed(() =>
	typeof props.customer_balance === "number" && Number.isFinite(props.customer_balance),
);
const isNegative = computed(() => hasBalance.value && (props.customer_balance ?? 0) < 0);
const formattedBalance = computed(() => {
	if (typeof props.customer_balance !== "number" || !hasBalance.value) return __("Unavailable");
	return props.formatCurrency(props.customer_balance, props.customer_balance_currency);
});

watch(() => props.posting_date_display, (val) => {
	internal_posting_date_display.value = val;
});

const onUpdate = (val: any) => {
	emit("update:posting_date_display", val);
};

const onPriceListUpdate = (val: any) => {
	emit("update:priceList", val);
};

const focusPostingDate = () => {
	const el = postingDatePicker.value?.$el || postingDatePicker.value;
	const input = el?.querySelector("input");
	if (input) {
		input.focus();
		input.select?.();
	}
};

defineExpose({ focusPostingDate });
</script>

<style scoped>
.pos-header-bar {
	padding: 6px 12px !important;
	margin-bottom: 0 !important;
}
.pos-header-bar > .v-row > .posting-balance-column {
	grid-column: 1 / -1;
}
.pos-header-bar > .v-row {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(min(100%, 180px), 1fr));
	gap: 8px;
	margin: 0;
}

.pos-header-bar > .v-row > :is(.v-col, [class*="v-col-"]) {
	width: 100%;
	max-width: 100%;
	min-width: 0;
	padding-inline: 0;
}

.pos-header-bar--compact {
	padding: 4px 6px !important;
	margin-bottom: 0 !important;
	box-shadow: none !important;
}
.pos-header-bar--compact > .v-row {
	gap: 4px;
	margin: 0;
}
.pos-header-bar--compact > .v-row > :is(.v-col, [class*="v-col-"]) {
	flex: 1 1 120px !important;
	max-width: 100% !important;
	padding: 0 !important;
}
.pos-header-bar--compact .balance-container {
	min-height: 24px;
	justify-content: flex-start;
}
.pos-header-bar--compact .pos-date-picker :deep(.dp__input) {
	min-height: 36px;
	padding-block: 6px;
	font-size: 0.8125rem;
}
.pos-header-bar--compact :deep(.v-field__input) {
	min-height: 36px;
	font-size: 0.8125rem;
}
.pos-header-bar {
	background-color: var(--pos-card-bg, #ffffff);
	border: 1px solid rgba(var(--v-theme-on-surface), 0.08);
	transition: box-shadow 0.3s ease;
}

/* ── Date Picker ── */
.pos-date-picker {
	width: 100%;
	min-width: 0;
}

.pos-date-picker :deep(.dp__main) {
	width: 100%;
}

.pos-date-picker :deep(.dp__input_wrap) {
	width: 100%;
}

.pos-date-picker :deep(.dp__input) {
	width: 100%;
	min-width: 0;
	background-color: var(--pos-input-bg, #f5f5f5);
	color: var(--pos-text-primary, #212121);
	border-radius: 10px;
	border: 1px solid transparent;
	padding: 10px 36px 10px 12px;
	font-size: 0.9375rem;
	transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.pos-date-picker :deep(.dp__input:hover) {
	border-color: rgba(var(--v-theme-primary), 0.4);
}

.pos-date-picker :deep(.dp__input:focus) {
	border-color: rgb(var(--v-theme-primary));
	box-shadow: 0 0 0 2px rgba(var(--v-theme-primary), 0.15);
}

.pos-date-picker :deep(.dp__input_icon) {
	inset-inline-start: auto;
	inset-inline-end: 10px;
	color: var(--pos-text-secondary, #757575);
}

.pos-date-picker :deep(.dp__input_icon_pad) {
	padding-inline-start: 12px;
}

.pos-date-picker :deep(.dp__menu) {
	background-color: var(--pos-card-bg, #ffffff);
	color: var(--pos-text-primary, #212121);
	border-radius: 12px;
	box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
	z-index: 4000;
}

.pos-date-picker :deep(.dp__calendar_header_item),
.pos-date-picker :deep(.dp__cell_inner) {
	color: var(--pos-text-primary, #212121);
}

/* ── Price List Select ── */
.sleek-select :deep(.v-field) {
	border-radius: 10px;
}

.sleek-select :deep(.v-field__input) {
	padding-top: 8px;
	padding-bottom: 8px;
	font-size: 0.9375rem;
}

/* ── Balance ── */
.balance-container {
	display: flex;
	align-items: center;
	justify-content: flex-start;
	flex-wrap: wrap;
	gap: 8px;
	min-width: 0;
	width: 100%;
}

.balance-label {
	font-size: 0.75rem;
	color: rgba(var(--v-theme-on-surface), 0.6);
	white-space: nowrap;
	flex: 0 1 auto;
	min-width: 0;
	overflow: hidden;
	text-overflow: ellipsis;
}

.balance-skeleton :deep(.v-skeleton-loader__chip) {
	border-radius: 16px;
	height: 28px;
}

.balance-chip {
	flex: 0 1 auto;
	max-width: 100%;
	height: auto;
	min-height: 28px;
	font-variant-numeric: tabular-nums;
	letter-spacing: 0.01em;
}

.balance-chip :deep(.v-chip__content) {
	min-width: 0;
	white-space: normal;
}
.balance-amount {
	overflow-wrap: anywhere;
	white-space: normal;
	font-size: 1rem;
}

/* ── Mobile ── */
@media (max-width: 599px) {
	.balance-container {
		justify-content: space-between;
	}
}

.pos-header-bar--inline {
	padding: 6px 8px !important;
	box-shadow: none !important;
}
.pos-header-bar--inline > .v-row {
	display: flex !important;
	flex-wrap: wrap;
	gap: 8px;
}
.pos-header-bar--inline > .v-row > :is(.v-col, [class*="v-col-"]) {
	flex: 1 1 140px !important;
	width: auto;
	padding: 0 !important;
}
.pos-header-bar--inline > .v-row > .posting-balance-column {
	flex: 1.5 1 250px !important;
	grid-column: auto;
}
.pos-header-bar--inline .balance-container {
	min-height: 44px;
}
</style>
