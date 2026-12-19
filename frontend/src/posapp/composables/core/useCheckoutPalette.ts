import { onBeforeUnmount, watch, type Ref } from "vue";
import { useTheme } from "vuetify";
import { darkPalette, lightPalette } from "../../config/brandPalette";
import {
	POS_UI_TEMPLATE_CLASSIC,
	resolvePosUiTemplate,
} from "../../utils/posUiTemplate";
import { useResponsive } from "./useResponsive";

export function useCheckoutPalette(
	profile: Ref<{ posa_ui_template?: unknown } | null>,
) {
	const { windowWidth } = useResponsive();
	const { themes } = useTheme();
	const classic = themes.value;
	const { light, dark } = classic;
	if (!light || !dark) return;
	const apply = (branded: boolean) => {
		// Dialogs are teleported outside the checkout. Keep CSS and both
		// Vuetify modes in sync without changing the user's light/dark choice.
		document.documentElement.classList.toggle("posa-branded", branded);
		themes.value = branded
			? {
					...classic,
					light: {
						...light,
						colors: { ...light.colors, ...lightPalette },
					},
					dark: {
						...dark,
						colors: { ...dark.colors, ...darkPalette },
					},
				}
			: classic;
	};
	watch(
		() =>
			resolvePosUiTemplate(profile.value, windowWidth.value)
				.effectiveTemplate !== POS_UI_TEMPLATE_CLASSIC,
		apply,
		{ immediate: true },
	);
	onBeforeUnmount(() => apply(false));
}
