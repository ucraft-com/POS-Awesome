<template>
	<section class="receipt-tools" aria-label="WhatsApp">
		<div class="receipt-actions">
			<div class="recipient">
				<label v-if="alternate" class="other">
					{{ __("Other mobile") }}
					<input
						v-model="number"
						:disabled="busy"
						type="tel"
						dir="ltr"
						maxlength="32"
						autocomplete="off"
						:placeholder="__('Mobile with country code')"
						@keydown.stop
					/>
				</label>
				<span v-else>{{
					options?.source === "invoice" ? __("Invoice mobile") : __("Customer mobile")
				}}</span>
				<strong v-if="options?.phone" dir="ltr">{{ options.phone }}</strong>
				<span v-else-if="loading">{{ __("Checking number…") }}</span>
				<span v-else-if="!error">{{
					alternate ? __("Enter a valid number") : __("No valid mobile")
				}}</span>
			</div>
			<v-btn variant="text" size="small" :disabled="busy" @click="alternate = !alternate">
				{{ alternate ? __("Customer number") : __("Other number") }}
			</v-btn>
			<v-btn
				v-if="options?.direct"
				color="success"
				prepend-icon="mdi-whatsapp"
				:loading="busy"
				:disabled="!options.phone || accepted"
				@click="send"
			>
				{{ accepted ? __("Accepted by WhatsApp") : __("Send WhatsApp PDF") }}
			</v-btn>
			<v-btn
				v-else
				color="success"
				prepend-icon="mdi-whatsapp"
				:href="chat || undefined"
				target="_blank"
				rel="noopener noreferrer"
				:disabled="!chat || busy"
				@click="checkOnline"
			>
				{{ __("Open WhatsApp") }}
			</v-btn>
			<v-btn v-if="!options?.direct" variant="text" :loading="busy" @click="downloadPdf">
				{{ __("Download PDF") }}
			</v-btn>
		</div>
		<div v-if="error" role="alert" class="text-error">
			{{ error }}
			<v-btn v-if="!options" size="small" @click="load">{{ __("Retry") }}</v-btn>
		</div>
		<small v-else-if="options?.direct">{{
			__("Send the invoice PDF only with the recipient’s permission.")
		}}</small>
		<small v-else>{{
			__(
				"With permission, open the receipt in WhatsApp and press Send. Attach the PDF separately if needed.",
			)
		}}</small>
	</section>
</template>
<script setup lang="ts">
import { computed, ref, watch, onBeforeUnmount } from "vue";
import { isOffline } from "../../../../offline/index";
import {
	canShareReceipt,
	receiptFile,
	whatsappChat,
	receiptMessage,
	type Receipt,
} from "../../../utils/whatsappReceipt";
const props = defineProps<{
	invoice: Receipt;
	profile: { name: string; print_format_for_online?: string; print_format?: string; letter_head?: string };
}>();
const __ = (s: string) => (window.__ ? window.__(s) : s);
type Options = { phone: string; direct: boolean; source: "customer" | "invoice" | "alternate" };
const options = ref<Options>();
const alternate = ref(false);
const number = ref("");
const loading = ref(false);
const busy = ref(false);
const accepted = ref(false);
const error = ref("");
const chat = computed(() =>
	options.value?.phone && !options.value.direct
		? whatsappChat(options.value.phone, receiptMessage(props.invoice, __))
		: "",
);
const controller = new AbortController();
let version = 0;
let timer: ReturnType<typeof setTimeout>;
onBeforeUnmount(() => {
	clearTimeout(timer);
	version++;
	controller.abort();
});

function available() {
	if (canShareReceipt(props.invoice, props.profile.name, isOffline())) return true;
	error.value = __("Reconnect and reopen the submitted invoice.");
	return false;
}
function checkOnline(event: MouseEvent) {
	if (!available() || !chat.value) event.preventDefault();
}
function args() {
	return { name: props.invoice.name, doctype: props.invoice.doctype, pos_profile: props.profile.name };
}
async function load() {
	const id = ++version;
	if (!available()) return;
	loading.value = true;
	error.value = "";
	try {
		const result = await window.frappe.call({
			method: "posawesome.posawesome.api.whatsapp.receipt_options",
			args: { ...args(), ...(alternate.value ? { alternate: number.value.trim() } : {}) },
			silent: true,
		});
		if (!result?.message) throw new Error("Missing recipient");
		if (id === version) options.value = result.message;
	} catch {
		if (id === version) error.value = __("Could not check the mobile number.");
	} finally {
		if (id === version) loading.value = false;
	}
}
watch(
	[alternate, number],
	() => {
		version++;
		clearTimeout(timer);
		options.value = undefined;
		accepted.value = false;
		error.value = "";
		loading.value = false;
		if (!alternate.value) void load();
		else if (number.value.replace(/\D/g, "").length >= 7) {
			loading.value = true;
			timer = setTimeout(load, 350);
		}
	},
	{ immediate: true, flush: "sync" },
);

async function send() {
	const target = options.value;
	if (!target?.direct || !target.phone || busy.value || accepted.value || !available()) return;
	busy.value = true;
	error.value = "";
	try {
		const response = await window.frappe.call({
			method: "posawesome.posawesome.api.whatsapp.send_receipt",
			args: { ...args(), phone: target.phone, source: target.source },
			type: "POST",
		});
		if (!response.message?.accepted) throw new Error("Unconfirmed");
		accepted.value = true;
	} catch {
		error.value = __("Send not confirmed. Check WhatsApp before retrying.");
	} finally {
		busy.value = false;
	}
}
async function downloadPdf() {
	if (busy.value || !available()) return;
	busy.value = true;
	error.value = "";
	try {
		const { invoice, profile } = props;
		const file = await receiptFile(
			invoice,
			profile.print_format_for_online || profile.print_format || "Standard",
			profile.letter_head,
			controller.signal,
		);
		if (controller.signal.aborted) return;
		const a = document.createElement("a");
		const url = URL.createObjectURL(file);
		a.href = url;
		a.download = file.name;
		a.click();
		setTimeout(() => URL.revokeObjectURL(url), 30000);
	} catch {
		error.value = __("Could not download the receipt PDF.");
	} finally {
		busy.value = false;
	}
}
</script>
<style scoped>
.receipt-tools {
	border-top: 1px solid rgba(var(--v-theme-on-surface), 0.15);
	padding: 10px 18px;
	flex-shrink: 0;
	max-height: 38vh;
	overflow: auto;
}
.receipt-actions {
	display: flex;
	align-items: center;
	gap: 8px;
	flex-wrap: wrap;
}
.recipient {
	display: grid;
	flex: 1 1 170px;
	min-width: 0;
	font-size: 0.9rem;
}
.other {
	display: grid;
	gap: 3px;
}
.other input {
	border: 1px solid currentColor;
	border-radius: 6px;
	padding: 6px 9px;
	color: inherit;
	width: 100%;
}
small {
	display: block;
	margin-top: 5px;
}
</style>
