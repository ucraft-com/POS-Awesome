import process from "node:process";
import { chromium } from "playwright";
import { mkdtempSync, rmSync } from "node:fs";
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
const offlineKeys = [
	"posa_allow_delete",
	"posa_allow_delete_offline_invoice",
	"posa_allow_offline_customer_credit",
	"posa_allow_offline_sale_without_stock_verification",
	"posa_allow_submissions_in_background_job",
	"posa_local_storage",
	"posa_offline_cache_max_age_hours",
	"posa_offline_cashier_access_hours",
	"posa_offline_stale_cache_action",
];
const keys = [...layoutKeys, ...offlineKeys];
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
	for (const key of offlineKeys) {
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
		"Offline restart matched eight layout switches, nine offline settings, profile and opening shift.",
	);
} finally {
	await ctx.close();
	if (server.listening) stop();
	rmSync(dir, { recursive: true, force: true });
}
