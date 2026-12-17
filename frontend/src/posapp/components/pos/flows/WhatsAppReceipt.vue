<template>
	<v-dialog :model-value="true" max-width="540" scrollable @update:model-value="emit('close')">
		<v-card>
			<v-card-title>{{ __("WhatsApp receipt") }}</v-card-title>
			<v-card-text>
				<p class="mb-4">{{ invoice.doctype }} · {{ invoice.name }}</p>
				<v-text-field
					v-model="phone"
					type="tel"
					:label="__('Mobile including country code')"
					placeholder="+92…"
					:error-messages="
						phone && !whatsappChat(phone, 'x', true) ? __('Enter an international number') : ''
					"
				/>
				<v-textarea v-model="message" :label="__('Message')" rows="2" maxlength="800" />
				<v-checkbox
					v-model="confirmed"
					hide-details
					:label="
						__('I have permission to share this receipt and verified the number and message.')
					"
				/>
				<v-alert v-if="error" type="warning" variant="tonal">{{ error }}</v-alert>
				<v-btn
					v-if="!file"
					class="mt-3"
					color="primary"
					:loading="busy"
					:disabled="!chat || busy"
					@click="prepare"
					>{{ __("Prepare receipt PDF") }}</v-btn
				>
				<template v-else>
					<p class="my-3">
						{{
							__(
								"Download the PDF, open the chat, then attach the file before sending. The link only fills in the message.",
							)
						}}
					</p>
					<div class="d-flex flex-wrap ga-2">
						<v-btn :href="download" :download="file.name" @click="downloaded = true">{{
							__("Download PDF")
						}}</v-btn>
						<v-btn
							v-if="downloaded"
							color="success"
							:href="chat"
							target="_blank"
							rel="noopener noreferrer"
							>{{ __("Open WhatsApp") }}</v-btn
						>
					</div>
					<template v-if="native">
						<p class="my-3">
							{{
								__(
									"Or choose WhatsApp and select the verified recipient in the device share sheet.",
								)
							}}
						</p>
						<v-btn @click="share">{{ __("Share PDF on device") }}</v-btn>
					</template>
				</template>
			</v-card-text>
			<v-card-actions
				><v-spacer /><v-btn @click="emit('close')">{{ __("Close") }}</v-btn></v-card-actions
			>
		</v-card>
	</v-dialog>
</template>
<script setup lang="ts">
import { computed, ref, watch, onBeforeUnmount } from "vue";
import { isOffline } from "../../../../offline/index";
import { canShareReceipt, receiptFile, whatsappChat, type Receipt } from "../../../utils/whatsappReceipt";
const props = defineProps<{
	invoice: Receipt;
	profile: { name: string; print_format_for_online?: string; print_format?: string; letter_head?: string };
}>();
const emit = defineEmits(["close"]);
const __ = (s: string) => (window.__ ? window.__(s) : s);
const phone = ref(props.invoice.contact_mobile || "");
const message = ref(__("Receipt") + " " + props.invoice.name);
const confirmed = ref(false);
const chat = computed(() => whatsappChat(phone.value, message.value, confirmed.value));
const file = ref<File>();
const download = ref("");
const downloaded = ref(false);
const busy = ref(false);
const error = ref("");
const native = computed(
	() => !!file.value && !!navigator.share && !!navigator.canShare?.({ files: [file.value] }),
);
let request: AbortController | undefined;
function reset() {
	request?.abort();
	busy.value = false;
	error.value = "";
	file.value = undefined;
	downloaded.value = false;
	if (download.value) URL.revokeObjectURL(download.value);
	download.value = "";
}
watch([phone, message], () => {
	confirmed.value = false;
	reset();
});
watch(confirmed, () => reset());
onBeforeUnmount(reset);
async function prepare() {
	if (!chat.value || busy.value) return;
	reset();
	const controller = new AbortController();
	request = controller;
	busy.value = true;
	try {
		const { invoice, profile } = props;
		const { message: current } = await window.frappe.call({
			method: "frappe.client.get",
			args: { doctype: invoice.doctype, name: invoice.name },
		});
		if (controller.signal.aborted) return;
		if (
			!canShareReceipt(current, profile.name, isOffline()) ||
			current.name !== invoice.name ||
			current.doctype !== invoice.doctype
		) {
			error.value = __("Only synced, submitted invoices for this register can be shared.");
			return;
		}
		const pdf = await receiptFile(
			current,
			profile.print_format_for_online || profile.print_format || "Standard",
			profile.letter_head,
			controller.signal,
		);
		if (controller.signal.aborted) return;
		download.value = URL.createObjectURL(pdf);
		file.value = pdf;
	} catch {
		if (!controller.signal.aborted)
			error.value = __("Could not load the official receipt. Check your connection and retry.");
	} finally {
		if (!controller.signal.aborted) busy.value = false;
	}
}
async function share() {
	if (!file.value || !chat.value) return;
	try {
		await navigator.share({ files: [file.value], text: message.value });
	} catch (e) {
		if ((e as Error).name !== "AbortError")
			error.value = __("Sharing failed. Retry or download the PDF.");
	}
}
</script>
