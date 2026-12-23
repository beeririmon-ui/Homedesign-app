/**
 * FB134 (docs/specs/design-your-room.md), stage R0: "עצב את החדר שלך". The words the page, the server and the image
 * providers share. No dependency (the browser loads this file; the zod schemas are in ./schema for the server).
 */
export const ROOM_TYPES = ['living', 'dining', 'bedroom', 'kids', 'work', 'entrance'] as const;
export type RoomType = (typeof ROOM_TYPES)[number];

export const ROOM_STYLES = ['nordic', 'warm-modern', 'japandi', 'modern-country', 'boho', 'mediterranean'] as const;
export type RoomStyle = (typeof ROOM_STYLES)[number];

/** what the visitor lets the design change; `furniture` opens when there is furniture from Israel to sell (FB133) */
export const CHANGE_SCOPES = ['accessories', 'furniture'] as const;
export type ChangeScope = (typeof CHANGE_SCOPES)[number];

/** the one thing in the photo whose width the visitor gives; its two ends are marked where it meets the floor */
export const REF_KINDS = ['sofa', 'table', 'wall', 'door'] as const;
export type RefKind = (typeof REF_KINDS)[number];

/** a point of the photo, in the working picture's pixels (x to the right, y down) */
export type Px = { x: number; y: number };
/** a point of the room, in cm: x to the right of the camera, y away from it along the floor, z up from the floor */
export type Cm = { x: number; y: number; z: number };

/** where a product stands: on the floor, on the wall, on a table's top, hung from the ceiling, or on the furniture */
export type Mount = 'floor' | 'wall' | 'surface' | 'hang' | 'textile';
export type SizeCm = { w: number; d: number | null; h: number | null };
