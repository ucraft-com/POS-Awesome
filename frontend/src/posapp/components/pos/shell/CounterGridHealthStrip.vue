<template>
	<component
		:is="topLayout ? 'header' : 'footer'"
		class="counter-grid-health"
		:class="{ 'counter-grid-health--top': topLayout }"
		:aria-label="__('Counter operational status')"
	>
		<div class="counter-grid-health__context" :title="warehouse || undefined">
			<v-icon icon="mdi-warehouse" size="15" />
			<span>{{ warehouse || __("Warehouse not selected") }}</span>
		</div>
		<div
			class="counter-grid-health__context counter-grid-health__context--price"
			:title="priceList || undefined"
		>
			<v-icon icon="mdi-tag-outline" size="15" />
			<span>{{ priceList || __("Price list not selected") }}</span>
		</div>
		<button
			v-for="item in healthItems"
			:key="item.id"
			type="button"
			class="counter-grid-health__item"
			:class="`counter-grid-health__item--${item.tone}`"
			:title="item.detail"
			:data-testid="`counter-grid-health-${item.id}`"
			@click="openStatusPanel"
		>
			<v-icon :icon="item.icon" size="15" />
			<span>{{ item.label }}</span>
		</button>
		<span class="counter-grid-health__template">{{
			topLayout === "retail" ? __("Retail") : topLayout === "classic" ? __("Classic") : __("Counter Grid")
		}}</span>
	</component>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { storeToRefs } from "pinia";

import { useItemsStore } from "../../../stores/itemsStore";
import { useOfflineSyncStore } from "../../../stores/offlineSyncStore";
import { buildCounterGridHealthItems } from "../../../utils/counterGridHealth";

defineProps<{
	topLayout?: "classic" | "retail";
	warehouse?: string | null;
	priceList?: string | null;
}>();

const __ = window.__ || ((value: string) => value);
const offlineSyncStore = useOfflineSyncStore();
const itemsStore = useItemsStore();
const { summary, capabilitySummaries, resourceStates, connectivityLabel, connectivityTone } =
	storeToRefs(offlineSyncStore);
const { itemsLoaded, totalItemCount } = storeToRefs(itemsStore);

const healthItems = computed(() =>
	buildCounterGridHealthItems({
		connectivityLabel: connectivityLabel.value,
		connectivityTone: connectivityTone.value,
		pendingInvoices: summary.value.pendingInvoices,
		capabilitySummaries: capabilitySummaries.value,
		resourceStates: resourceStates.value,
		itemsLoaded: itemsLoaded.value,
		totalItemCount: totalItemCount.value,
		translate: __,
	}),
);

const openStatusPanel = () => offlineSyncStore.setPanelOpen(true);
</script>

<style scoped>
.counter-grid-health {
	display: flex;
	align-items: center;
	gap: 6px;
	min-width: 0;
	height: 34px;
	padding: 3px 8px;
	border-top: 2px solid var(--counter-rugged-navy-raised);
	background: var(--counter-rugged-surface);
	color: var(--pos-text-secondary);
	font-size: 0.72rem;
}

.counter-grid-health__context,
.counter-grid-health__item {
	display: inline-flex;
	align-items: center;
	gap: 4px;
	min-width: 0;
	height: 25px;
	padding: 0 7px;
	border: 1px solid var(--pos-border);
	border-radius: 3px;
	background: var(--pos-surface-muted);
	color: var(--pos-text-secondary);
	white-space: nowrap;
}

.counter-grid-health__context {
	flex: 1 1 120px;
	max-width: 190px;
}

.counter-grid-health__context span,
.counter-grid-health__item span {
	overflow: hidden;
	text-overflow: ellipsis;
}

.counter-grid-health__item {
	flex: 0 1 auto;
	font: inherit;
	cursor: pointer;
}

.counter-grid-health__item:hover,
.counter-grid-health__item:focus-visible {
	border-color: var(--counter-rugged-blue, var(--pos-primary));
	outline: none;
}

.counter-grid-health__item--success {
	border-color: var(--pos-success);
	color: var(--pos-success);
}

.counter-grid-health__item--warning {
	border-color: var(--pos-warning);
	color: var(--pos-warning);
}

.counter-grid-health__item--error {
	border-color: var(--pos-error);
	color: var(--pos-error);
}

.counter-grid-health__item--info {
	color: var(--counter-rugged-blue, var(--pos-primary));
}

.counter-grid-health__template {
	margin-inline-start: auto;
	font-weight: 700;
	color: var(--counter-rugged-blue, var(--pos-primary));
	white-space: nowrap;
}

.counter-grid-health--top {
	position: sticky;
	top: 0;
	z-index: 14; /* Above sticky item filters, below the mobile dock. */
	width: 100%;
	height: var(--pos-health-height, 34px);
	border-top: 0;
	border-bottom: 1px solid var(--pos-border);
	background: var(--pos-card-bg);
	font-size: 0.8125rem;
	overflow-x: auto;
	scrollbar-width: thin;
}

.counter-grid-health--top .counter-grid-health__context,
.counter-grid-health--top .counter-grid-health__item {
	flex: 0 0 auto;
	border-radius: 6px;
}

.counter-grid-health--top .counter-grid-health__context {
	max-width: clamp(128px, 15vw, 220px);
}

@media (max-width: 1199px) {
	.counter-grid-health:not(.counter-grid-health--top) .counter-grid-health__context--price,
	.counter-grid-health:not(.counter-grid-health--top) .counter-grid-health__template {
		display: none;
	}

	.counter-grid-health__context,
	.counter-grid-health__item {
		padding-inline: 5px;
	}
}
</style>
