import { describe, expect, it } from "vitest";
import {
	buildPosAppRecoveryLocation,
	resolvePosAppBasePath,
	resolvePosAppNormalizedPath,
	resolvePosAppRouteFullPath,
} from "../src/loader-utils";

describe("resolvePosAppNormalizedPath", () => {
	it("does not rewrite canonical base path", () => {
		expect(resolvePosAppNormalizedPath("/app/posapp")).toBeNull();
	});

	it("rewrites trailing slash path", () => {
		expect(resolvePosAppNormalizedPath("/app/posapp/")).toBe("/app/posapp");
	});

	it("preserves deep POS route path", () => {
		expect(resolvePosAppNormalizedPath("/app/posapp/pos")).toBeNull();
	});

	it("does not rewrite non-posapp path", () => {
		expect(resolvePosAppNormalizedPath("/app/sales-order")).toBeNull();
	});

	it("matches path case-insensitively", () => {
		expect(resolvePosAppNormalizedPath("/APP/POSAPP/pos")).toBe(
			"/app/posapp/pos",
		);
	});

	it("normalizes trailing slash in basePath before comparison", () => {
		expect(
			resolvePosAppNormalizedPath("/app/posapp/pos", "/app/posapp/"),
		).toBeNull();
	});

	it("resolves the current router full path from a browser POS URL", () => {
		expect(
			resolvePosAppRouteFullPath({
				pathname: "/app/posapp/payments",
				search: "?draft=1",
				hash: "#summary",
			}),
		).toBe("/payments?draft=1#summary");
	});

	it("builds recovery URLs without losing the active sub-route", () => {
		expect(
			buildPosAppRecoveryLocation(
				{
					pathname: "/app/posapp/orders",
					search: "?draft=1",
					hash: "#items",
				},
				"_posa_loader_recovery",
				123,
			),
		).toBe("/app/posapp/orders?draft=1&_posa_loader_recovery=123#items");
	});
});

describe("Frappe v16 Desk shell paths", () => {
	it.each(["/app/posapp", "/desk/posapp", "/desk/posawesome/posapp"])(
		"retains a settings deep link under %s",
		(base) => {
			expect(resolvePosAppBasePath(`${base}/settings`)).toBe(base);
			expect(
				resolvePosAppRouteFullPath({
					pathname: `${base}/settings`,
					search: "?category=sales",
					hash: "#rates",
				}),
			).toBe("/settings?category=sales#rates");
			expect(resolvePosAppNormalizedPath(`${base}/settings/`)).toBe(
				`${base}/settings`,
			);
			expect(
				buildPosAppRecoveryLocation(
					{ pathname: `${base}/settings` },
					"retry",
					1,
				),
			).toBe(`${base}/settings?retry=1`);
		},
	);
	it("does not treat another application's route as a POS route", () => {
		expect(
			resolvePosAppRouteFullPath({
				pathname: "/desk/posawesome/settings",
			}),
		).toBeNull();
	});
});
