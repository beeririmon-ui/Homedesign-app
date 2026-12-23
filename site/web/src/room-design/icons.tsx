/** MOCK50 (FB138, "בכמה שפחות מילים"): the page's pictures in place of words: the things of a room, and what a finger does.
 *  Decorative: the control that holds one has its name. */
import type { ComponentChildren } from 'preact';
import type { ObjectKind, RefKind } from '@hd/shared/room-design/types';

const Icon = ({ children, fill }: { children: ComponentChildren; fill?: boolean }) => (
  <svg
    viewBox="0 0 24 24"
    fill={fill ? 'currentColor' : 'none'}
    stroke={fill ? 'none' : 'currentColor'}
    stroke-width="1.6"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    {children}
  </svg>
);

const THINGS: Partial<Record<ObjectKind, ComponentChildren>> = {
  sofa: (
    <path d="M4 11V8a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v3M2.5 12.5a1.8 1.8 0 0 1 3.5 0V14h12v-1.500a1.800 1.800 0 0 1 3.500 0V18h-19zM5 18v1.500M19 18v1.500" />
  ),
  table: <path d="M3 9h18M5.500 9v10M18.500 9v10M5.500 12.500h13" />,
  bed: <path d="M3 19v-6h18v6M3 16.500h18M5 13V6.500h14V13M7.500 13v-2.500h4V13M12.500 13v-2.500h4V13" />,
  cushions: <path d="M5 6.500c4 1.200 10 1.200 14 0-1.200 4-1.200 8 0 12-4-1.200-10-1.200-14 0 1.200-4 1.200-8 0-12zM10 12.500h4M12 10.500v4" />,
  throw: <path d="M6 5h12v11H6zM6 9h12M8 16v3M11 16v3M13.500 16v3M16.500 16v3" />,
  art: <path d="M5 4h14v16H5zM7.500 6.500h9v11h-9zM7.500 15l3-3.500 2.500 2.500 1.500-1.500 2 2" />,
  'floor-lamp': <path d="M8.500 4h7l2 6h-11zM12 10v10M8.500 20h7" />,
  'table-lamp': <path d="M8 5h8l2 6H6zM12 11v5M9 19c0-2 1.300-3 3-3s3 1 3 3z" />,
  'ceiling-light': <path d="M12 3v5M5 15a7 7 0 0 1 14 0zM10 15a2 2 0 0 0 4 0" />,
  'wall-light': <path d="M5 5v14M5 12h5M10 7h6l1.500 10h-9z" />,
  vase: (
    <path d="M9.500 9h5M10 9c0 2-2.500 3-2.500 6 0 2.500 1.500 5 2.500 5h4c1 0 2.500-2.500 2.500-5 0-3-2.500-4-2.500-6M12 9V4M12 6.500c1.500 0 3-1 3-2.500M12 7.500C10.500 7.500 9 6.500 9 5" />
  ),
  planter: <path d="M7 14h10l-1.200 6.500H8.200zM12 14V8M12 10c0-3 2-5 5-5 0 3-2 5-5 5zM12 12c0-2.500-1.800-4-4.500-4 0 2.500 1.800 4 4.500 4z" />,
  basket: <path d="M4.500 10h15L18 20H6zM7.500 10a4.500 4.500 0 0 1 9 0M9.500 13.500v3.500M12 13.500v3.500M14.500 13.500v3.500" />,
  bowl: <path d="M3.500 11h17c0 4-3 7-6 7.500h-5c-3-.500-6-3.500-6-7.500zM9 18.500V20h6v-1.500" />,
  candles: (
    <path d="M8 11h3v7H8zM14 13h3v5h-3zM9.500 11V9.500M15.500 13v-1.500M9.500 9.500c-1-1-.800-2 0-3.500.800 1.500 1 2.500 0 3.500zM15.500 11.500c-1-1-.800-2 0-3.500.800 1.500 1 2.500 0 3.500zM6 18h13" />
  ),
  // the little things that lie about are only ever taken away: a broom
  small: (
    <path d="M14.500 4 10 12M6.500 12.500l7 4M7 12.800C5 15 4 17 3.500 19.500c3 1 6.500 1.200 8.500.700.800-1.200 1.300-2.500 1.500-3.700M7 20l1-2.500M10 20.500l.800-2.300M17 14v3M15.500 15.500h3M19.500 9v2M18.500 10h2" />
  ),
};
const REFS: Partial<Record<RefKind, ComponentChildren>> = {
  door: <path d="M6 21V3.500h12V21M4 21h16M14.500 12.500h.010" />,
  tile: <path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z" />,
  wall: <path d="M3 6h18v12H3zM3 12h18M9 6v6M15 12v6" />,
};
export const ThingIcon = ({ kind }: { kind: ObjectKind | null }) => <Icon>{(kind && THINGS[kind]) ?? <path d="M5 5h14v14H5z" />}</Icon>;
export const RefIcon = ({ kind }: { kind: RefKind }) => <Icon>{REFS[kind] ?? THINGS[kind as ObjectKind]}</Icon>;
/** the same thing four times, wider each time: a width is chosen from a picture of it */
export const WidthIcon = ({ kind, at }: { kind: RefKind; /** 0..3 */ at: number }) => {
  const w = 20 + at * 7;
  const x = 24 - w / 2;
  const seats = at + 1;
  return (
    <svg
      viewBox="0 0 48 20"
      fill="none"
      stroke="currentColor"
      stroke-width="1.500"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {kind === 'sofa' ? (
        <>
          <path d={`M${x + 2.5} 8V5a2 2 0 0 1 2-2h${w - 9}a2 2 0 0 1 2 2v3`} />
          <path d={`M${x} 9.500a1.700 1.700 0 0 1 3.400 0V12h${w - 6.8}V9.500a1.700 1.700 0 0 1 3.400 0V16H${x}z`} />
          {Array.from({ length: seats - 1 }, (_, i) => (
            <path key={i} d={`M${x + 3 + ((w - 6) * (i + 1)) / seats} 4v7`} />
          ))}
        </>
      ) : kind === 'bed' ? (
        <path d={`M${x} 17V9h${w}v8M${x} 14h${w}M${x + 2} 9V4h${w - 4}v5`} />
      ) : kind === 'table' ? (
        <path d={`M${x} 6h${w}M${x + 3} 6v11M${x + w - 3} 6v11`} />
      ) : kind === 'door' ? (
        <path d={`M${24 - 5 - at} 18V2h${10 + 2 * at}v16`} />
      ) : (
        <path d={`M${24 - 5 - at} ${5 - at}h${10 + 2 * at}v${10 + 2 * at}h-${10 + 2 * at}z`} />
      )}
    </svg>
  );
};

export const IconGallery = () => (
  <Icon>
    <path d="M4 5h16v14H4zM4 16l4.500-5 4 4.500 2.500-2.500 5 4.500M15.500 9h.010" />
  </Icon>
);
export const IconUp = () => (
  <Icon>
    <path d="M12 16V4.500M7.500 9 12 4.500 16.500 9M4.500 15v4.500h15V15" />
  </Icon>
);
/** back, for a page read from right to left */
export const IconBack = () => (
  <Icon>
    <path d="M5 12h14M13 6l6 6-6 6" />
  </Icon>
);
export const IconPlus = () => (
  <Icon>
    <path d="M12 5v14M5 12h14" />
  </Icon>
);
export const IconCheck = () => (
  <Icon>
    <path d="M5 12.500 10 17.500 19.500 7" />
  </Icon>
);
export const IconUndo = () => (
  <Icon>
    <path d="M8 5 4 9l4 4M4 9h10a5.500 5.500 0 0 1 0 11h-3" />
  </Icon>
);
export const IconPencil = () => (
  <Icon>
    <path d="M5 19l1-4L16 5l3 3L9 18zM14 7l3 3" />
  </Icon>
);
export const IconShare = () => (
  <Icon>
    <path d="M12 14V4M8 7.500 12 3.500l4 4M6 11H5v9h14v-9h-1" />
  </Icon>
);
export const IconTray = () => (
  <Icon>
    <path d="M6.500 14.500 12 9l5.500 5.500" />
  </Icon>
);
export const IconTrash = () => (
  <Icon>
    <path d="M5 7h14M10 7V4.500h4V7M7 7l.800 12.500h8.400L17 7M10.500 10.500v5.500M13.500 10.500v5.500" />
  </Icon>
);
/** ✦, the mark of a picture that is made */
export const IconSpark = () => (
  <Icon fill>
    <path d="M12 2.500c.900 5.200 4.300 8.600 9.500 9.500-5.200.900-8.600 4.300-9.500 9.500-.900-5.200-4.300-8.600-9.500-9.500 5.200-.900 8.600-4.300 9.500-9.500z" />
  </Icon>
);
