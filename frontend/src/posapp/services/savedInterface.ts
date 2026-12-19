import {
	getOpeningStorage,
	setOpeningStorage,
	startupInitPromise,
} from "../../offline/index";
import { useUIStore } from "../stores/uiStore";
import { getValidCachedOpeningForCurrentUser } from "../utils/openingCache";
import type { SettingsProfile } from "./settingsService";

// Seed only the confirmed interface. Never advance a full profile revision with a partial update.
export async function updateSavedInterface(
	profile: SettingsProfile,
	template: string,
) {
	await startupInitPromise;
	const user = window.frappe?.session?.user;
	const opening = getValidCachedOpeningForCurrentUser(
		getOpeningStorage(),
		user,
	);
	const ui = useUIStore();
	const matches = (candidate: any, shift: any) =>
		user &&
		user !== "Guest" &&
		shift?.user === user &&
		shift.pos_profile === profile.name &&
		candidate?.name === profile.name &&
		candidate.company === profile.company &&
		(!shift.company || shift.company === profile.company);
	if (matches(opening?.pos_profile, opening?.pos_opening_shift)) {
		setOpeningStorage({
			...opening,
			pos_profile: { ...opening.pos_profile, posa_ui_template: template },
		});
	}
	if (matches(ui.posProfile, ui.posOpeningShift)) {
		Object.assign(ui.posProfile!, { posa_ui_template: template });
	}
}
