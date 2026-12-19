<template>
	<v-card class="dashboard-card mb-4">
		<h2 class="text-subtitle-1 font-weight-bold">{{ __("Owner actions") }}</h2>
		<div class="actions">
			<section>
				<h3>{{ __("This terminal") }}</h3>
				<v-btn variant="tonal" color="primary" @click="emit('sync')">
					{{ __("Invoice Sync") }} · {{ sync.pendingInvoicesCount }}
				</v-btn>
				<p>{{ __("Review pending or rejected sales on this device.") }}</p>
			</section>
			<section>
				<h3>{{ __("Stock and purchasing") }}</h3>
				<v-btn variant="text" @click="emit('inventory')"
					>{{ __("Low stock") }} · {{ lowStock }}</v-btn
				>
				<v-btn variant="text" @click="emit('procurement')"
					>{{ __("Review reorders") }} · {{ reorders }}</v-btn
				>
			</section>
			<section>
				<h3>{{ __("Oldest overdue invoices today") }}</h3>
				<a
					v-for="row in data.overdue"
					:key="row.doctype + row.name"
					:href="record(row.doctype, row.name)"
					target="_blank"
					rel="noopener"
				>
					{{ row.name }} · {{ row.due_date }} · {{ row.currency }}
					{{ amount(row.outstanding_amount) }}
				</a>
				<p v-if="!data.overdue.length">{{ __("No visible overdue invoices") }}</p>
			</section>
			<section>
				<h3>{{ __("Latest cash differences") }} · {{ month }}</h3>
				<a
					v-for="row in data.cash"
					:key="row.name + row.mode_of_payment"
					:href="record('POS Closing Shift', row.name)"
					target="_blank"
					rel="noopener"
				>
					{{ row.name }} · {{ row.mode_of_payment }} · {{ data.currency }}
					{{ amount(row.difference) }}
				</a>
				<p v-if="!data.cash.length">{{ __("No visible cash differences") }}</p>
			</section>
			<section v-if="data.sales_team.length">
				<h3>{{ __("Top sales people by allocated net sales") }} · {{ month }}</h3>
				<p v-for="row in data.sales_team" :key="row.person">
					{{ row.person }} · {{ data.currency }} {{ amount(row.net) }}
				</p>
			</section>
		</div>
	</v-card>
</template>
<script setup lang="ts">
import type { DashboardResponse } from "../../../services/dashboardService";
import { useSyncStore } from "../../../stores/syncStore";
defineProps<{
	data: NonNullable<DashboardResponse["owner_actions"]>;
	month: string;
	lowStock: number;
	reorders: number;
}>();
const emit = defineEmits(["sync", "inventory", "procurement"]);
const sync = useSyncStore();
const __ = (value: string) => (window.__ ? window.__(value) : value);
const record = (doctype: string, name: string) =>
	"/app/" + doctype.toLowerCase().replaceAll(" ", "-") + "/" + encodeURIComponent(name);
const amount = (value: number) => Number(value).toLocaleString(undefined, { maximumFractionDigits: 6 });
</script>
<style scoped>
.actions {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(min(100%, 245px), 1fr));
	gap: 12px;
}
section {
	padding: 14px;
	background: rgba(var(--v-theme-on-surface), 0.04);
	border-radius: 12px;
	overflow-wrap: anywhere;
}
h3 {
	font-size: 1rem;
	margin-bottom: 8px;
}
a,
p {
	display: block;
	padding-block: 4px;
	font-size: 0.9rem;
}
a {
	color: rgb(var(--v-theme-primary));
}
</style>
