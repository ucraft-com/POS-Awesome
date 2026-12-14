import process from "node:process";
import { chromium } from "playwright";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { createServer, request } from "node:http";
import assert from "node:assert/strict";
// Only proxy the local disposable v16 Bench. Shutting down this origin also disconnects service workers.
const port = Number(process.env.POSA_BENCH_PORT || 18080);
const password = process.env.POSA_SMOKE_PASSWORD;
assert(password, "Set POSA_SMOKE_PASSWORD for the disposable site");
const server = createServer((req, res) => {
	const proxy = request(
		{
			hostname: "127.0.0.1",
			port,
			path: req.url,
			method: req.method,
			headers: { ...req.headers, host: "pos.localhost:" + port },
		},
		(r) => {
			res.writeHead(r.statusCode, r.headers);
			r.pipe(res);
		},
	);
	proxy.on("error", () => res.end());
	req.pipe(proxy);
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const url = "http://127.0.0.1:" + server.address().port;
const dir = mkdtempSync("/tmp/layout-profile-");
const launch = () => chromium.launchPersistentContext(dir, { headless: true });
let ctx = await launch();
const layoutKeys = [
	"posa_display_item_code",
	"posa_display_discount_percentage",
	"posa_display_discount_amount",
	"posa_display_additional_notes",
	"posa_focus_cart_qty_after_item_add",
	"posa_default_card_view",
	"posa_input_qty",
	"posa_new_line",
];
const schema = JSON.parse(
	readFileSync(
		new URL(
			"../../posawesome/posawesome/doctype/pos_awesome_profile_settings/pos_awesome_profile_settings.json",
			import.meta.url,
		),
		"utf8",
	),
);
const scalarKeys = schema.field_order.filter(
	(key) => key !== "pos_profile" && !key.endsWith("_migrated"),
);
const lists = [
	"posa_allowed_currencies",
	"posa_allowed_expense_accounts",
	"posa_allowed_source_accounts",
	"posa_sales_persons",
	"posa_print_format_rules",
	"posa_allowed_selling_price_lists",
];
const keys = [...scalarKeys, ...lists, "payments"];
const stop = () => {
	server.close();
	server.closeAllConnections();
};
async function read(p) {
	await p.waitForFunction(
		() =>
			document.querySelector(".posapp")?.closest("[data-v-app]")
				?.__vue_app__?.config.globalProperties.$pinia.state.value.ui
				?.posProfile?.name,
		null,
		{ timeout: 35000 },
	);
	return p.evaluate((keys) => {
		const ui = document.querySelector(".posapp").closest("[data-v-app]")
			.__vue_app__.config.globalProperties.$pinia.state.value.ui;
		return [
			ui.posProfile.name,
			ui.posOpeningShift.name,
			...keys.map((k) => ui.posProfile[k]),
		];
	}, keys);
}
try {
	const login = await ctx.request.post(url + "/api/method/login", {
		form: {
			usr: process.env.POSA_SMOKE_USER || "Administrator",
			pwd: password,
		},
	});
	assert(login.ok());
	const api = await ctx.request.get(
		url +
			"/api/method/posawesome.posawesome.api.shifts.check_opening_shift",
	);
	const data = (await api.json()).message;
	assert(
		data?.pos_opening_shift?.name,
		"The disposable user needs an open shift",
	);
	const layout = (
		await (
			await ctx.request.get(
				url +
					"/api/method/posawesome.posawesome.api.shifts.get_opening_layout",
			)
		).json()
	).message;
	assert.equal(layout.pos_opening_shift.name, data.pos_opening_shift.name);
	for (const key of keys.filter((key) => !layoutKeys.includes(key))) {
		// Frappe omits unset links and optional text from the wire response.
		const type = schema.fields.find(
			(df) => df.fieldname === key,
		)?.fieldtype;
		if (!["Link", "Data"].includes(type))
			assert.notEqual(data.pos_profile[key], undefined, key);
		assert.equal(layout.pos_profile[key], undefined, key);
	}
	for (const key of layoutKeys) {
		assert([0, 1].includes(data.pos_profile[key]));
		assert.equal(layout.pos_profile[key], data.pos_profile[key]);
	}
	const expected = [
		data.pos_profile.name,
		data.pos_opening_shift.name,
		...keys.map((k) => data.pos_profile[k]),
	];
	let p = await ctx.newPage();

	await p.goto(url + "/app/posapp/pos", { waitUntil: "domcontentloaded" });
	assert.deepEqual(await read(p), expected);
	await p.waitForFunction(() => navigator.serviceWorker.controller, null, {
		timeout: 90000,
	});
	await p.waitForTimeout(4000);
	await ctx.close();
	stop();
	ctx = await launch();
	await ctx.setOffline(true);
	p = await ctx.newPage();
	const response = await p.goto(url + "/desk/posawesome/posapp/pos", {
		waitUntil: "domcontentloaded",
	});
	console.log("offline SW", response.status(), response.fromServiceWorker());
	assert(response.fromServiceWorker());
	const actual = await read(p);
	assert.deepEqual(actual, expected);
	console.log(
		`Offline restart matched ${scalarKeys.length} profile controls, ${lists.length} lists, payment rows and opening shift.`,
	);
} finally {
	await ctx.close();
	if (server.listening) stop();
	rmSync(dir, { recursive: true, force: true });
}
