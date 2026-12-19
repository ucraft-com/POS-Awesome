export const layoutSwitches = [
	"posa_display_item_code",
	"posa_display_discount_percentage",
	"posa_display_discount_amount",
	"posa_display_additional_notes",
	"posa_focus_cart_qty_after_item_add",
	"posa_default_card_view",
	"posa_input_qty",
	"posa_new_line",
] as const;

type Opening = {
	pos_profile: Record<string, any>;
	pos_opening_shift: Record<string, any>;
};
type State = {
	opening: Opening;
	profile: Record<string, any>;
	shift: Record<string, any>;
	user: string;
	idle: boolean;
};

function matches(state: State, opening: Opening) {
	const { profile, shift, user } = state;
	const cached = opening?.pos_profile;
	const active = opening?.pos_opening_shift;
	return !!(
		state.idle &&
		user &&
		user !== "Guest" &&
		profile?.name &&
		profile.company &&
		shift?.name &&
		shift.user === user &&
		shift.pos_profile === profile.name &&
		active?.name === shift.name &&
		active.user === user &&
		active.pos_profile === profile.name &&
		cached?.name === profile.name &&
		cached.company === profile.company &&
		(!active.company || active.company === profile.company) &&
		(!shift.company || shift.company === profile.company)
	);
}

export function createLayoutRefresh(
	read: () => State,
	fetchOpening: () => Promise<Opening>,
	persist: (opening: Opening) => void,
) {
	let running = false;
	let stopped = false;
	async function refresh() {
		if (running || stopped) return;
		const before = { ...read() };
		if (!matches(before, before.opening)) return;
		running = true;
		try {
			const fresh = await fetchOpening();
			if (stopped) return;
			const now = read();
			if (
				now.opening !== before.opening ||
				now.profile !== before.profile ||
				now.shift !== before.shift ||
				now.user !== before.user ||
				!matches(now, now.opening) ||
				!matches(now, fresh)
			)
				return;
			const flags: Record<string, number> = {};
			for (const key of layoutSwitches) {
				const value = fresh.pos_profile[key];
				if (value !== 0 && value !== 1) return;
				flags[key] = value;
			}
			// Only update presentation flags. A partial refresh cannot advance the full profile revision.
			if (
				layoutSwitches.some(
					(key) => now.opening.pos_profile[key] !== flags[key],
				)
			) {
				persist({
					...now.opening,
					pos_profile: { ...now.opening.pos_profile, ...flags },
				});
			}
			Object.assign(now.profile, flags);
		} catch (err) {
			console.warn(
				"Could not refresh POS layout. Keeping current settings.",
				err,
			);
		} finally {
			running = false;
		}
	}
	return {
		refresh,
		stop: () => {
			stopped = true;
		},
	};
}
