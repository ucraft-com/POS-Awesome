import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

describe("DefaultLayout bootstrap warning presentation", () => {
	it("routes bootstrap warnings through the navbar status indicator and a top-center snackbar", () => {
		const source = readFileSync(
			resolve(process.cwd(), "src/posapp/layouts/DefaultLayout.vue"),
			"utf8",
		);

		expect(source).toContain(
			':bootstrap-warning-active="visibleBootstrapWarningActive"',
		);
		expect(source).toContain(
			':bootstrap-warning-tooltip="visibleBootstrapWarningTooltip"',
		);
		expect(source).toContain(
			':bootstrap-capabilities="visibleBootstrapCapabilitySummaries"',
		);
		expect(source).toContain("shouldLiftBootstrapWarningStartupGate");
		expect(source).toContain("isOfflineSaleModeConfirmed");
		expect(source).toContain(
			"offlineSaleModeConfirmed: offlineSaleModeConfirmed.value",
		);
		expect(source).toContain("resolveOfflineQueueReadiness");
		expect(source).toContain("continuing the online POS bootstrap");
		expect(source).toContain("initialBootstrapSyncSettled");
		expect(source).toContain("<v-snackbar");
		expect(source).toContain('v-model="bootstrapSnackbarVisible"');
		expect(source).toContain('location="top center"');
		expect(source).toContain("Quick Tools > Offline & Sync");
		expect(source).toContain(
			"Ask a settings manager if a rebuild is needed",
		);
		expect(source).not.toContain("<v-alert");
	});
});
