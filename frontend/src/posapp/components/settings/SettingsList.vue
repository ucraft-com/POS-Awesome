<template>
	<div class="settings-list">
		<fieldset v-for="(item, index) in rows" :key="index" :disabled="disabled">
			<legend>{{ label }} · {{ index + 1 }}</legend>
			<label v-for="col in columns" :key="col.field">
				{{ col.label }}
				<select
					v-if="col.choices"
					:value="item[col.field]"
					@change="change(index, col.field, ($event.target as HTMLSelectElement).value)"
				>
					<option :disabled="!col.optional" value="">
						{{ col.optional ? __("Use profile default") : __("Select") }}
					</option>
					<option v-for="choice in col.choices" :key="choice" :value="choice">{{ choice }}</option>
				</select>
				<span v-else-if="col.type === 'Read Only'">{{ item[col.field] }}</span>
				<input
					v-else
					type="checkbox"
					:checked="!!item[col.field]"
					@change="change(index, col.field, Number(($event.target as HTMLInputElement).checked))"
				/>
			</label>
			<button
				v-if="!fixed"
				type="button"
				@click="
					emit(
						'update',
						rows.filter((_, i) => i !== index),
					)
				"
			>
				{{ __("Remove row") }}
			</button>
		</fieldset>
		<button
			v-if="!fixed"
			type="button"
			:disabled="disabled || rows.length >= (columns[0]?.choices?.length ?? 0)"
			@click="add"
		>
			{{ __("Add row") }}
		</button>
	</div>
</template>
<script setup lang="ts">
import type { SettingColumn, SettingRow } from "../../services/settingsService";
const props = defineProps<{
	columns: SettingColumn[];
	rows: SettingRow[];
	label: string;
	disabled: boolean;
	fixed?: boolean;
}>();
const emit = defineEmits<{ update: [rows: SettingRow[]] }>();
const __ = (text: string) => (typeof window.__ === "function" ? window.__(text) : text);
function add() {
	const item = Object.fromEntries(props.columns.map((col) => [col.field, col.choices ? "" : 0]));
	emit("update", [...props.rows, item]);
}
function change(index: number, key: string, value: string | number) {
	emit(
		"update",
		props.rows.map((row, i) => (index === i ? { ...row, [key]: value } : row)),
	);
}
</script>
<style scoped>
.settings-list,
fieldset {
	display: grid;
	gap: 8px;
	min-width: 0;
	text-align: start;
}
fieldset {
	margin: 0;
	padding: 10px;
	border: 1px solid #dde3ea;
	border-radius: 6px;
}
legend {
	font-size: 15px;
	padding: 0 4px;
}
label {
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	justify-content: space-between;
	gap: 4px;
}
select {
	width: 100%;
	min-width: 0;
	padding: 6px;
	border: 1px solid #cbd5e1;
	border-radius: 4px;
	background: var(--pos-bg-primary, white);
	color: inherit;
}
button {
	cursor: pointer;
	padding: 7px;
	border: 1px solid #cbd5e1;
	border-radius: 5px;
	background: transparent;
	color: inherit;
}
button:disabled {
	opacity: 0.55;
	cursor: default;
}
</style>
