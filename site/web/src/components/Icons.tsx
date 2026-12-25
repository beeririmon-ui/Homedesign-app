/**
 * The site's one icon family (MOCK54, FB140; docs/reviews/ui-polish-2026-12-24.md §3). Every icon is drawn on a grid of
 * 24 with a stroke of 1.6, round caps and round joins, and follows currentColor. Decorative (aria-hidden): the control
 * that holds one has its name. The size is the control's (CSS); `ICON_STROKE` is the one width, and a stylesheet that
 * shows an icon at 16 px thickens it to 2 (the same drawn weight as at 20 px: styles/ui.css `--ic-small`).
 */
import type { ComponentChildren } from 'preact';

export const ICON_STROKE = 1.6;
const base = {
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  'stroke-width': ICON_STROKE,
  'stroke-linecap': 'round',
  'stroke-linejoin': 'round',
  'aria-hidden': 'true',
  focusable: 'false',
} as const;

/** a drawing in the family: the room page's things (room-design/icons.tsx) and every icon below */
export const Icon = ({ children, fill, class: cls }: { children: ComponentChildren; fill?: boolean; class?: string }) => (
  <svg {...base} class={cls ? `ic ${cls}` : 'ic'} {...(fill ? { fill: 'currentColor', stroke: 'none' } : {})}>
    {children}
  </svg>
);
const one = (d: string, cls?: string) => () => (
  <Icon class={cls}>
    <path d={d} />
  </Icon>
);

export const IconBag = one('M5 8h14l-1 12H6zM9 8V6.500a3 3 0 0 1 6 0V8');
export const IconClose = one('M6.500 6.500l11 11M17.500 6.500l-11 11');
/** Points to the visual left ("next" in RTL). */
export const IconLeft = one('M14.500 5.500 8 12l6.500 6.500');
export const IconRight = one('M9.500 5.500 16 12l-6.500 6.500');
export const IconUp = one('M5.500 14.500 12 8l6.500 6.500');
/** an arrow with a shaft: onward (to the visual left, the way a Hebrew page reads) and back */
export const IconOnward = one('M19 12H5M11 6l-6 6 6 6');
export const IconBack = one('M5 12h14M13 6l6 6-6 6');
export const IconDoor = one('M6 21V3.500h12V21M4 21h16M14.500 12.500h.010');
export const IconPlus = one('M12 5v14M5 12h14');
export const IconMinus = one('M5 12h14');
export const IconCheck = one('M5 12.500 10 17.500 19.500 7');
/**
 * the check of a thing that landed (added to the cart, a style chosen): it is drawn from its start to its end, by a
 * window that slides over it (styles/ui.css `.ic-drawn`: transform only)
 */
export const IconCheckDrawn = () => (
  <span class="ic-drawn" aria-hidden="true">
    <IconCheck />
  </span>
);
/** MOCK55: the mark on the placeholder of a product without a picture of its own: a small vase, the family's line */
export const IconNoPic = one(
  'M10 3.500h4M10.500 3.500v2.700c0 1.500-3 2.800-3 7 0 3.600 2 6.300 4.500 6.300s4.500-2.700 4.500-6.300c0-4.200-3-5.500-3-7V3.500',
  'ic-nopic',
);
export const IconZoomIn = one('M10.500 4a6.500 6.500 0 1 0 0 13 6.500 6.500 0 0 0 0-13zM15.500 15.500 20 20M8 10.500h5M10.500 8v5');
export const IconWhole = one('M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5');
