/**
 * MOCK12, MOCK14 (briefs/site-mock14-round2-prereqs-2026-12-01.md): the visitor's wheel choices in the room they are in,
 * kept across its frames (MB0 ↔ MB1, B2 ↔ B1, D1 ↔ D2) by slot and option id — the option's `variant`, the product the
 * render folder names it by (room-wheel ch. 7: a second frame's wheel takes the first's slot and set keys).
 *
 *  - a frame opens with the remembered option of each slot where it has that option, else its own default;
 *  - leaving a frame records only what the visitor chose in it: a choice the frame could not show (it opened on its
 *    default for want of the option) stays remembered, so back in the first frame it is there again;
 *  - another room forgets (every room opens on its defaults): the engine drops the other rooms' memories.
 *
 * Pure functions over the frame's slots, so the rule is tested without a canvas (web/test/mock14-choices.test.ts).
 */
export type ChoiceSlot = { id: string; options: { variant?: string }[] };
/** slot id → the variant chosen */
export type Choices = Map<string, string>;

/** the selection a frame opens with: per slot, the remembered option where the frame has it, else 1 (its default) */
export function openWith(mem: Choices | undefined, slots: readonly ChoiceSlot[]): Record<string, number> {
  return Object.fromEntries(
    slots.map((s) => {
      const v = mem?.get(s.id);
      const i = v ? s.options.findIndex((o) => o.variant === v) : -1;
      return [s.id, i >= 0 ? i + 1 : 1];
    }),
  );
}

/** what the visitor chose in the frame they leave (`touched`: the slots they changed in it) into the room's memory */
export function remember(mem: Choices, slots: readonly ChoiceSlot[], selection: Record<string, number>, touched: ReadonlySet<string>): Choices {
  for (const s of slots) {
    if (s.options.length < 2 || !touched.has(s.id)) continue;
    const v = s.options[(selection[s.id] ?? 1) - 1]?.variant;
    if (v) mem.set(s.id, v);
  }
  return mem;
}
