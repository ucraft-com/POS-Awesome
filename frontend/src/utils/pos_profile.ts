import {
	getOpeningStorage,
	setOpeningStorage,
	setPrintTemplate,
	setTermsAndConditions,
	getBootstrapSnapshot,
	setBootstrapSnapshot,
} from "../offline/index";
import { createBootstrapSnapshotFromRegisterData } from "../offline/bootstrapSnapshot";

import { getValidCachedOpeningForCurrentUser } from "../posapp/utils/openingCache";

declare const __BUILD_VERSION__: string;
declare const frappe: any;

const BUILD_VERSION =
	typeof __BUILD_VERSION__ !== "undefined" ? __BUILD_VERSION__ : null;

async function cachePrintTemplateAndTerms(profile: any) {
	if (!profile || typeof frappe === "undefined" || !navigator.onLine) return;

	try {
		setPrintTemplate("");
	} catch (e) {
		console.error("Failed to reset print template", e);
	}

	try {
		const termsName = profile.tc_name || profile.terms_and_conditions;
		if (termsName) {
			const tc = await frappe.call({
				method: "frappe.client.get_value",
				args: {
					doctype: "Terms and Conditions",
					fieldname: "terms",
					filters: { name: termsName },
				},
			});
			if (tc.message && tc.message.terms) {
				setTermsAndConditions(tc.message.terms);
			}
		}
	} catch (e) {
		console.error("Failed to fetch terms and conditions", e);
	}
}

function currentOpening() {
	return getValidCachedOpeningForCurrentUser(
		getOpeningStorage(),
		frappe.session.user,
	);
}

function hasProfileChanged(currentProfile: any, nextProfile: any) {
	if (!nextProfile) return false;
	if (!currentProfile) return true;
	if (currentProfile.name !== nextProfile.name) return true;
	if (currentProfile.modified && nextProfile.modified) {
		return currentProfile.modified !== nextProfile.modified;
	}
	return false;
}

function updateOpeningStorageProfile(profile: any) {
	const cached = currentOpening();
	if (
		cached?.pos_profile?.name === profile.name &&
		cached?.pos_profile?.company === profile.company
	) {
		const updated = { ...cached, pos_profile: profile };
		setOpeningStorage(updated);
		setBootstrapSnapshot(
			createBootstrapSnapshotFromRegisterData(
				updated,
				getBootstrapSnapshot(),
				{ buildVersion: BUILD_VERSION },
			),
		);
	}
}

export async function ensurePosProfile() {
	const bootProfile =
		currentOpening()?.pos_profile || frappe?.boot?.pos_profile;
	if (
		bootProfile &&
		bootProfile.warehouse &&
		bootProfile.selling_price_list
	) {
		await cachePrintTemplateAndTerms(bootProfile);
		if (navigator.onLine) {
			try {
				const res = await frappe.call({
					method: "posawesome.posawesome.api.utils.get_active_pos_profile",
					args: { user: frappe.session.user },
				});
				if (
					res.message &&
					res.message.name === bootProfile.name &&
					res.message.company === bootProfile.company &&
					hasProfileChanged(bootProfile, res.message)
				) {
					frappe.boot.pos_profile = res.message;
					updateOpeningStorageProfile(res.message);
					await cachePrintTemplateAndTerms(res.message);
					return res.message;
				}
			} catch (e) {
				console.error("Failed to refresh active POS profile", e);
			}
		}
		return bootProfile;
	}
	try {
		const res = await frappe.call({
			method: "posawesome.posawesome.api.utils.get_active_pos_profile",
			args: { user: frappe.session.user },
		});
		if (res.message) {
			frappe.boot.pos_profile = res.message;
			updateOpeningStorageProfile(res.message);
			await cachePrintTemplateAndTerms(res.message);
			return res.message;
		}
	} catch (e) {
		console.error("Failed to fetch active POS profile", e);
	}
	const cached = currentOpening();
	if (cached && cached.pos_profile) {
		await cachePrintTemplateAndTerms(cached.pos_profile);
		return cached.pos_profile;
	}
	await cachePrintTemplateAndTerms(bootProfile);
	return bootProfile || null;
}
