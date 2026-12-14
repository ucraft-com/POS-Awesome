import {
	getOpeningStorage,
	setOpeningStorage,
	savePriceListMetaCache,
	setTaxInclusiveSetting,
} from "../../cache";
import type { SyncLifecycleState } from "../types";
import {
	buildResourceSyncResult,
	persistResourceSyncState,
	refreshSnapshotFromSync,
	type ResourceSyncResult,
	type SyncResponse,
	type SyncScopedProfile,
} from "./common";

type BootCriticalFetcher = (args: {
	posProfile: SyncScopedProfile;
	watermark?: string | null;
	schemaVersion?: string | null;
}) => Promise<SyncResponse>;

type BootCriticalSyncArgs = {
	posProfile: SyncScopedProfile;
	watermark?: string | null;
	schemaVersion?: string | null;
	fetcher: BootCriticalFetcher;
};

function findChange(response: SyncResponse, key: string) {
	return (
		(response?.changes || []).find((entry) => entry?.key === key) || null
	);
}

async function finalizeState(
	resourceId: "bootstrap_config" | "price_list_meta",
	status: SyncLifecycleState,
	args: BootCriticalSyncArgs,
	response: SyncResponse,
) {
	await persistResourceSyncState({
		resourceId,
		status,
		posProfile: args.posProfile,
		response,
		watermark: args.watermark,
	});
	return buildResourceSyncResult(
		resourceId,
		status,
		response,
		args.watermark,
	);
}

const layoutSwitches = [
	"posa_display_item_code",
	"posa_display_discount_percentage",
	"posa_display_discount_amount",
	"posa_display_additional_notes",
	"posa_focus_cart_qty_after_item_add",
	"posa_default_card_view",
	"posa_input_qty",
	"posa_new_line",
] as const;

function cacheOpeningLayout(
	opening: any,
	profile: SyncScopedProfile,
	data: any,
) {
	const cached = opening?.pos_profile;
	const shift = opening?.pos_opening_shift;
	if (
		!data.layout ||
		!cached ||
		!shift?.name ||
		opening !== getOpeningStorage() ||
		!shift.user ||
		shift.user !== (globalThis as any).frappe?.session?.user ||
		!profile.company ||
		profile.company !== data.company ||
		cached.company !== data.company ||
		profile.name !== data.profile_name ||
		cached.name !== data.profile_name ||
		(shift.pos_profile && shift.pos_profile !== cached.name) ||
		!data.profile_modified ||
		cached.modified !== data.profile_modified ||
		(profile.modified && profile.modified !== cached.modified)
	)
		return;

	// Never mark an older full profile fresh with a partial config response.
	// Clone the cached opening so an active cart retains its original profile.
	const next = { ...cached };
	let changed = false;
	for (const key of layoutSwitches) {
		const value = data.layout[key];
		if ((value === 0 || value === 1) && value !== cached[key]) {
			next[key] = value;
			changed = true;
		}
	}
	if (changed) setOpeningStorage({ ...opening, pos_profile: next });
}

export async function syncBootstrapConfigResource(
	args: BootCriticalSyncArgs,
): Promise<ResourceSyncResult> {
	const opening = getOpeningStorage();
	const response = await args.fetcher({
		posProfile: args.posProfile,
		watermark: args.watermark,
		schemaVersion: args.schemaVersion,
	});

	if (response?.full_resync_required) {
		refreshSnapshotFromSync({
			posProfile: args.posProfile,
			cacheState: {
				taxInclusive: null,
			},
		});
		return finalizeState("bootstrap_config", "limited", args, response);
	}

	const bootstrapChange = findChange(response, "bootstrap_config");
	if (bootstrapChange?.data) {
		cacheOpeningLayout(opening, args.posProfile, bootstrapChange.data);
		const taxInclusive = bootstrapChange.data.tax_inclusive;
		if (taxInclusive !== null && typeof taxInclusive !== "undefined") {
			setTaxInclusiveSetting(Boolean(taxInclusive));
		}
		refreshSnapshotFromSync({
			posProfile: {
				...args.posProfile,
				name: bootstrapChange.data.profile_name || args.posProfile.name,
				modified:
					bootstrapChange.data.profile_modified ||
					args.posProfile.modified,
			},
			cacheState: {
				taxInclusive:
					taxInclusive === null || typeof taxInclusive === "undefined"
						? null
						: Boolean(taxInclusive),
			},
		});
	}

	return finalizeState("bootstrap_config", "fresh", args, response);
}

export async function syncPriceListMetaResource(
	args: BootCriticalSyncArgs,
): Promise<ResourceSyncResult> {
	const response = await args.fetcher({
		posProfile: args.posProfile,
		watermark: args.watermark,
		schemaVersion: args.schemaVersion,
	});

	if (response?.full_resync_required) {
		refreshSnapshotFromSync({
			posProfile: args.posProfile,
			cacheState: {
				priceListMetaReady: false,
			},
		});
		return finalizeState("price_list_meta", "limited", args, response);
	}

	const priceListChange = findChange(response, "price_list_meta");
	if (priceListChange?.data) {
		savePriceListMetaCache(args.posProfile.name, priceListChange.data);
		refreshSnapshotFromSync({
			posProfile: args.posProfile,
			cacheState: {
				priceListMetaReady: true,
			},
		});
	}

	return finalizeState("price_list_meta", "fresh", args, response);
}
