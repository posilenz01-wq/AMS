# GWC Branding Color Palette (Static)

This application uses a **static** hardcoded brand palette (per branding guidelines). Brand values are **not** configurable at runtime.

## Primary (Green)
- **Primary / CTAs / Active states:** `#3FAE2A`
- **Hover / darkened primary:** `#2B7E1F` (used for CTA hover states)

## Secondary (Blue)
- **Secondary / Links / Info states:** `#00ABC7`

## Greys
- **Body copy:** `#555555`
- **Borders / dividers / disabled UI:** `#B5B5B5`

## Notes for future updates
If GWC brand colors change in the future, update:
- `src/theme/palette.ts`
- `src/theme/components.ts`
- `src/styles/partials/_color.scss`
- Any component-level styles that override these colors directly.

