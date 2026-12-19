<template>
	<v-dialog :model-value="true" max-width="640" scrollable @update:model-value="emit('close')">
		<v-card>
			<v-card-title class="d-flex align-center"
				>{{ __("Terminal setup") }}<v-spacer />
				<v-btn variant="text" icon="mdi-close" :aria-label="__('Close')" @click="emit('close')" />
			</v-card-title>
			<v-card-subtitle class="text-wrap"
				>{{ profile.name }} · {{ profile.company }} · {{ profile.warehouse }}</v-card-subtitle
			>
			<v-card-text>
				<h3>{{ __("1. Check the active register") }}</h3>
				<p>{{ __("Opening shift") }} · {{ shift || __("Open a shift before selling") }}</p>
				<div class="d-flex flex-wrap ga-2 my-2">
					<v-chip v-for="item in health" :key="item.id" :color="item.tone" :title="item.detail">{{
						item.label
					}}</v-chip>
				</div>
				<p>
					{{
						__(
							"Check catalog, pricing and stock before going offline. Inspect any warnings in Offline & Sync.",
						)
					}}
				</p>
				<v-btn variant="tonal" class="mt-2" @click="emit('status')">{{ __("Offline & Sync") }}</v-btn>
				<h3>{{ __("2. Test the scanner") }}</h3>
				<p>
					{{
						__(
							"Scan a known label here. Verify the code and Enter suffix without adding a cart line.",
						)
					}}
				</p>
				<v-text-field
					v-model="code"
					:label="__('Test barcode')"
					autocomplete="off"
					clearable
					hide-details
					@keydown.esc.stop="emit('close')"
					@keydown.stop
					@keydown.enter.prevent="scanned = code?.trim() || ''"
					@update:model-value="scanned = ''"
				/>
				<p aria-live="polite" v-if="scanned">{{ __("Received") }} · {{ scanned }}</p>
				<h3>{{ __("3. Verify hardware manually") }}</h3>
				<p>
					{{
						__(
							"Use a receipt reprint to check the configured printer. Use the approved drawer test for your hardware. These checks do not send commands.",
						)
					}}
				</p>
				<v-checkbox
					v-model="printer"
					hide-details
					density="compact"
					:label="__('Receipt printed clearly')"
				/>
				<v-checkbox
					v-model="drawer"
					hide-details
					density="compact"
					:label="__('Cash drawer tested or not installed')"
				/>
				<h3>{{ __("4. Check keyboard shortcuts") }}</h3>
				<div class="keys">
					<span v-for="key in shortcutKeys" :key="key"
						><kbd>{{ boundKey(key) }}</kbd> {{ __(shortcutLabels[key]) }}</span
					>
				</div>
				<p>
					{{
						__(
							"Managers can search for shortcuts in Settings Center. Each action needs a unique key.",
						)
					}}
				</p>
			</v-card-text>
			<v-card-actions class="flex-wrap">
				<v-btn v-if="canManage" :to="'/settings'" @click="emit('close')">{{
					__("Settings Center")
				}}</v-btn>
				<v-spacer /><v-btn color="primary" variant="flat" @click="emit('close')">{{
					__("Close")
				}}</v-btn>
			</v-card-actions>
		</v-card>
	</v-dialog>
</template>
<script setup lang="ts">
import { ref, computed } from "vue";
import { useItemsStore } from "../../stores/itemsStore";
import { useOfflineSyncStore } from "../../stores/offlineSyncStore";
import { buildCounterGridHealthItems } from "../../utils/counterGridHealth";
import { shortcutKeys, shortcutLabels, boundKey } from "../../utils/registerShortcuts";
defineProps<{
	profile: { name: string; company?: string; warehouse?: string };
	shift?: string;
	canManage: boolean;
}>();
const emit = defineEmits(["close", "status"]);
const __ = (text: string) => (window.__ ? window.__(text) : text);
const printer = ref(false),
	drawer = ref(false),
	code = ref(""),
	scanned = ref("");
const sync = useOfflineSyncStore();
const items = useItemsStore();
const health = computed(() =>
	buildCounterGridHealthItems({
		connectivityLabel: sync.connectivityLabel,
		connectivityTone: sync.connectivityTone,
		pendingInvoices: sync.summary.pendingInvoices,
		resourceStates: sync.resourceStates,
		capabilitySummaries: sync.capabilitySummaries,
		itemsLoaded: items.itemsLoaded,
		totalItemCount: items.totalItemCount,
		translate: __,
	}),
);
</script>
<style scoped>
h3 {
	font-size: 1.05rem;
	margin-block: 18px 6px;
}
h3:first-child {
	margin-top: 0;
}
p {
	overflow-wrap: anywhere;
	margin-block: 6px;
}
.keys {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
	gap: 10px;
}
kbd {
	background: rgba(var(--v-theme-on-surface), 0.1);
	padding: 2px 6px;
	border-radius: 4px;
}
</style>
