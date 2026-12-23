/**
 * MOCK45: the Artifact builds' small pictures of the old Nordic room's products, on one sheet (tools/make-layer-sheets.ts):
 * the room itself is not shown there, and its 48 layers were 48 of the Artifact's 500 files. The site's own build reads
 * the layers' files, as its room engine does.
 */
import sheetJson from '@generated/layer-sheet.json';

const S = sheetJson as unknown as { src: string; w: number; h: number; at: Record<string, [number, number, number, number]> };
export type OnSheet = { src: string; at: [number, number, number, number]; sheet: [number, number] };
/** a layer's place on the sheet (`src` without its width), or null: the build has the layer's own file */
export function layerOnSheet(src: string): OnSheet | null {
  const at = __ARTIFACT__ ? S.at[src] : undefined;
  return at ? { src: S.src, at, sheet: [S.w, S.h] } : null;
}
