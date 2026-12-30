# Engine: the whole-room form (FB167-FB169), 2026-12-30

**Bottom line:** the site can show a room of the new form, both boho bedroom views, on a phone and a computer. It is behind a switch that is off. With it off, all 72 frames of the tour are pixel-identical to before. Nothing was built for release or published. The boho bedroom itself is not ready: QA says both frames need fixes.

## How it works

| Part | Where |
| --- | --- |
| Switch, off (`enabled: []`) | `site/tools/tour/whole-rooms.json`; one run only: `HD_WHOLE_ROOMS=boho-master` |
| Importer | `site/tools/make-whole-rooms.ts`, `site/tools/lib/whole-rooms.ts`; a step of `npm run tour`, after the packers |
| Light map (color-dodge) | `site/web/src/tour/gl.ts`, `engine.ts`, `data.ts` |
| Tests | `site/tools/test/whole-rooms.test.ts`, `site/web/test/whole-room.test.ts`, `site/e2e/whole-room.spec.ts` |

- The importer replaces a frame's data and keeps the old one. Turning the switch off puts it back, to the byte.
- Card ids, prices, holds, names, counts and stills come from the old data. Places and click areas come from the object bounds.
- **QA gate:** a frame QA has not passed stops the build, and a must-fix option is left out. The screenshots needed `HD_WHOLE_UNCHECKED=1`.
- An option's dark map, light map and object take one opacity and one wipe. None is drawn until all of them are loaded.
- A choice that exists in one view stays chosen there. The other view shows its default, and its tile and mark say so.
- The floor lamp is painted into the plate. It stays a "כמו בחדר, בקרוב" product with a click area (its box is set by hand in the config).

## Measured

| Check | Result |
| --- | --- |
| Old rooms, switch off, 72 frames, phone and computer, 1,020 pictures (rest, zoom, mid-swap, after swap) | 0 differ |
| Other 70 frames with the boho bedroom on | 0 differ |
| Engine against an independent composite of the files it ships, 11 rooms of choices at two widths | at most 2.98 levels |
| Computer (2720) against the composite of the manifest | 99.97% of pixels within 3 levels; at most 14 |
| Phone (1280) against that composite scaled down | 98.8% within 3 levels; at most 34, on thin edges |

The phone's difference comes from scaling each piece on its own, not from the blend. The strict 3-level target is therefore met by the engine, and not by every edge pixel of the scaled phone picture.

## Weight on a phone (MiB, measured in the browser)

| | Old form | New form |
| --- | --- | --- |
| MB0 pictures, at rest / everything | 3.22 / 3.23 | 0.96 / 1.94 |
| MB1 pictures, at rest / everything | 2.99 / 2.99 | 0.97 / 1.86 |
| The room's own stills, at rest / everything | on 9 shared sheets, 2.67 / 3.26 with the tour's own | 0.27 / 0.58 |

- One view with every option and still is about 2.5. The build stops if a view's pictures pass 3.
- A deep link also loads about 0.8 of stills for other rooms, as before, and 0.3 to 0.8 of the tour's own files. Counting those, the page is about 2.3 at rest and 4.1 after everything loads in the background.
- If a heavier room passes 3: a lossy plate saves about 0.45 a view (up to 17 levels off on grain), and the other options can load only when a wheel opens (0.9 a view).
- Computer at 1920: 2.0 at rest, 3.9 in all. At 2720: 3.6 and 7.0.

## Tests

- 13 new unit tests and 5 e2e tests pass. The e2e tests skip themselves when the switch is off.
- Web typecheck and lint of the changed files pass. The tools typecheck fails, in files this work did not touch.
- The wider unit run (59 files) has 57 failures with the switch off. `.generated` was built at 05:06 and the tour files changed at 09:54, so the two disagree. I did not regenerate it. Turning the switch on adds one failure (`mock42`, below).
- Not run: a production build, the Artifact builds, the full release. The tour ran on the dev server, without the shop's API.

## Checks to change when a room moves (not changed)

| Check | Why |
| --- | --- |
| `web/test/mock42-empty-rooms.test.ts` | expects the base on the shared empty-rooms sheet: seen failing |
| `web/test/mock44-embed.test.ts` | reads products, wheels and unpriced cards from the old tour file |
| `tools/test/mock57-fb148.test.ts`, `mock66-lists.test.ts` | hold the frame to the FB148 gate, its wheels and option lists |
| `web/test/mock12-pictures.test.ts` | names the allowed places of a still; the new sheets are `tour/whole/<room>/stills.N` |
| `e2e/mock53.spec.ts`, `e2e/mock66.spec.ts` | read `atlas_opts` and `lights`, for a room they list by name |

The last three rows are from reading the code; stale data hid whether they would fail. `check-budget`, `finalize-artifact` and the phone, lean and zoom steps already know the form.

## Before the first real room goes live

1. **Render:** fix the must-fix items in `room-whole-boho-master-qa-2026-12-30.md`, and QA marks both frames ready. Until then the importer refuses.
2. **Magazine rack:** its manifest card is `magazine-holder`, which is no card. I mapped it to `magazine-holder-aliexpress-macrame-x-frame-rack-547915`; someone must confirm it is that product.
3. **Prices:** five products are new to the tour and had no price in the 05:06 catalog. Their cards are in `rooms.products.json`, so a fresh `npm run tour` should price those that can be sold. Several also have no still, so the wheel shows their name.
4. **Checks:** update the table above, rebuild the data, then run the release.
5. **File limit:** a version holds about 500 files and the last builds have 459 and 451. By count, a two-view room adds about 14 to the preview and 24 to the share build, so two or three rooms fit. After that the old form's pages for replaced rooms must go.
6. **Real phone:** speed was not measured on a device, only in a software-rendered browser.

Rooms with print wheels were not tried. A frame with a painted-in product needs its box in the config.
