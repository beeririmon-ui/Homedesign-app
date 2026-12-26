/**
 * MOCK60 (FB142, "איורים של מה אנחנו רוצים להוסיף לחדר"): the eight things of the page, drawn as one set in the site's
 * icon language (docs/reviews/ui-polish-2026-12-24.md §3): one line of the text's colour with round ends, seen at 1.5 px
 * at the size of a tile, a quiet body of the same colour under it, and one touch of the page's brass in each. The line is
 * 1.3 on this grid of 48, shown at 56. Decorative: the checkbox that holds one has its name.
 */
import type { ComponentChildren } from 'preact';
import type { IconId } from '@hd/shared/room-design/icons';

/** `body`: filled quietly; `gold`: the touch of brass */
const Body = ({ d }: { d: string }) => <path class="il-body" d={d} />;
const Gold = ({ d }: { d: string }) => <path class="il-gold" d={d} />;

const DRAWN: Record<IconId, ComponentChildren> = {
  art: (
    <>
      <Body d="M7 9h15v21H7zM26 9h15v21H26z" />
      <Gold d="M31 17.500a3 3 0 1 0 6 0a3 3 0 1 0-6 0z" />
      <path d="M7 9h15v21H7zM26 9h15v21H26zM10.500 25.500c1.500-6 6-4.500 8-12M10.500 20c2-1 3-3 3-6.500M29.500 26c2-3.500 6-3.500 8 0M12 37h24" />
    </>
  ),
  lamp: (
    <>
      <Body d="M17 6h14l4.500 13h-23z" />
      <Gold d="M20.500 22.500h7l3 6h-13z" />
      <path d="M17 6h14l4.500 13h-23zM24 19v21M15.500 41.500h17M29.500 19v5" />
    </>
  ),
  cushions: (
    <>
      <Body d="M6 13c6 1.800 13 1.800 19 0c-1.800 6-1.800 13 0 19c-6-1.800-13-1.800-19 0c1.800-6 1.800-13 0-19z" />
      <Gold d="M27.500 21.500c4.800.800 9.500.600 14-1c-1.300 5.500-1.200 10.500.500 15.500c-5.500-1.300-11-1.200-16.500.400c1.300-3.200 2-6.500 2-14.900z" />
      <path d="M6 13c6 1.800 13 1.800 19 0c-1.800 6-1.800 13 0 19c-6-1.800-13-1.800-19 0c1.800-6 1.800-13 0-19zM25.500 21.700c5.300.900 10.700.700 16-1.200c-1.300 5.500-1.200 10.500.500 15.500c-5.800-1.400-11.600-1.200-17.500.500M12.500 19.500l6 6M18.500 19.500l-6 6" />
    </>
  ),
  throw: (
    <>
      <Body d="M9 9h24a5 5 0 0 1 5 5v14H14V14a5 5 0 0 0-5-5z" />
      <Gold d="M14 20h24v4H14z" />
      <path d="M9 9h24a5 5 0 0 1 5 5v14H14V14a5 5 0 0 0-5-5zM9 9a5 5 0 0 0-3 5v7h8M14 20h24M14 24h24M16 28v6M20.500 28v6M25 28v6M29.500 28v6M34 28v6" />
    </>
  ),
  basket: (
    <>
      <Body d="M8 20h32l-4.500 20h-23z" />
      <Gold d="M9.200 25.500h29.600l-1 4.500H10.200z" />
      <path d="M8 20h32l-4.500 20h-23zM9.200 25.500h29.600M10.200 30h27.600M11.300 35h25.400M15 20c0-13 18-13 18 0M18 25.500v14M24 25.500v14M30 25.500v14" />
    </>
  ),
  vase: (
    <>
      <Body d="M19 22h10c0 4 6 6 6 12c0 4-3 7-5 8H18c-2-1-5-4-5-8c0-6 6-8 6-12z" />
      <Gold d="M24 13c0-5 3-8 8-8c0 5-3 8-8 8zM24 17.500c0-4-3-6.500-7.500-6.500c0 4 3 6.500 7.500 6.500z" />
      <path d="M19 22h10c0 4 6 6 6 12c0 4-3 7-5 8H18c-2-1-5-4-5-8c0-6 6-8 6-12zM18 22h12M24 22V13c0-5 3-8 8-8c0 5-3 8-8 8M24 17.500c-4.500 0-7.500-2.500-7.500-6.500c4.500 0 7.500 2.500 7.500 6.500" />
    </>
  ),
  bowl: (
    <>
      <Body d="M6 22h36c0 8-6 15-13 16H19C12 37 6 30 6 22z" />
      <Gold d="M14 22a5 5 0 0 1 10 0zM24.500 22a4.500 4.500 0 0 1 9 0z" />
      <path d="M6 22h36c0 8-6 15-13 16H19C12 37 6 30 6 22zM19 38v3.500h10V38M14 22a5 5 0 0 1 10 0M24.500 22a4.500 4.500 0 0 1 9 0M12.500 28.500c1.500 2.500 3 4 5 5" />
    </>
  ),
  candles: (
    <>
      <Body d="M13 19h7v16h-7zM28 25h7v10h-7z" />
      <Gold d="M16.500 15c-2.700-2.700-2-5.500 0-9c2 3.500 2.700 6.300 0 9zM31.500 21c-2.700-2.700-2-5.500 0-9c2 3.500 2.700 6.300 0 9z" />
      <path d="M13 19h7v16h-7zM28 25h7v10h-7zM16.500 19v-4c-2.700-2.700-2-5.500 0-9c2 3.500 2.700 6.300 0 9M31.500 25v-4c-2.700-2.700-2-5.500 0-9c2 3.500 2.700 6.300 0 9M10 35h13v3.500c0 1.500-1 2.500-2.500 2.500h-8c-1.500 0-2.500-1-2.500-2.500zM25 35h13v3.500c0 1.500-1 2.500-2.500 2.500h-8c-1.500 0-2.500-1-2.500-2.500z" />
    </>
  ),
};
export const Illustration = ({ of }: { of: IconId }) => (
  <svg
    class="dr-il"
    viewBox="0 0 48 48"
    fill="none"
    stroke="currentColor"
    stroke-width="1.3"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    {DRAWN[of]}
  </svg>
);
