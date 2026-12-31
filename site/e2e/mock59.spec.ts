/**
 * MOCK59 (2026-12-26): a blind the safety rule holds cannot be bought: not from its page, not from the server
 * (FB163: a toy can; its page says from what age, and that no standard is declared). And in the work
 * rooms on a computer no two measure labels cover one another. HD_SHOTS_DIR: a picture of the labels.
 */
import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
type P = { id: string; slot: string; variants: { id: string }[]; availability: { reason: string | null } };
const products = (JSON.parse(readFileSync(join(SITE, '.generated/catalog.extra.public.json'), 'utf8')) as { products: P[] }).products;

test('a held product: its page says why, without a price or a cart button, and the server refuses it', async ({ page }) => {
  for (const [slot, why] of [
    ['roman-blind', 'EN 13120'],
    // MOCK66 (FB77, FB160): no lamp is held in the shop now: the ones without CE wait in a child's room only
  ] as const) {
    const p = products.find((x) => x.slot === slot && x.availability.reason?.startsWith('safety-'))!;
    await page.goto(`/p/${p.id}/`);
    await expect(page.locator('.price-held')).toBeVisible();
    await expect(page.locator('.waitlist-status')).toContainText(why);
    await expect(page.getByRole('button', { name: 'הוספה לסל' })).toHaveCount(0);
    await expect(page.locator('.price-row .price-big')).toHaveCount(0);
    const r = await page.evaluate(async (variant_id) => {
      const x = await fetch('/api/cart/items', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ variant_id }) });
      return { status: x.status, error: ((await x.json()) as { error: string }).error };
    }, p.variants[0]!.id);
    expect(r, p.id).toEqual({ status: 409, error: 'not_for_sale' });
  }
});

test('FB163: a toy is sold, with its age beside the price and "אין תקינה מוצהרת", and no standard is named', async ({ page }) => {
  const p = products.find((x) => x.slot === 'toy-cars' && !x.availability.reason)!;
  await page.goto(`/p/${p.id}/`);
  await expect(page.locator('.price-row .price-big')).toBeVisible();
  await expect(page.getByRole('button', { name: 'הוספה לסל' }).first()).toBeVisible();
  await expect(page.locator('main')).toContainText(/מגיל \d/);
  await expect(page.locator('.safety-list')).toContainText('אין תקינה מוצהרת');
  await expect(page.locator('main')).not.toContainText(/EN ?71|תקן צעצועים/);
});

for (const id of ['work--boho', 'work--japandi', 'work--mediterranean', 'work--modern-country'])
  test(`the measure labels of ${id}: none covers another`, async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 810 });
    await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
    await page.goto(`/tour/?skip=1&room=${id}`);
    await page.waitForFunction(
      () => window.__hdTour?.ready === true && window.__hdTourState?.phase === 'room' && !window.__hdTourState.busy && !window.__hdTour.busy,
      undefined,
      {
        timeout: 120_000,
      },
    );
    const shown = await page.evaluate(() =>
      Array.from(document.querySelectorAll<HTMLElement>('.tour-dim'))
        .filter((e) => e.style.visibility !== 'hidden')
        .map((e) => {
          const r = e.querySelector('b')!.getBoundingClientRect();
          return { t: e.textContent, x0: r.left, x1: r.right, y0: r.top, y1: r.bottom };
        }),
    );
    expect(shown.length).toBeGreaterThan(2);
    for (const [i, a] of shown.entries())
      for (const b of shown.slice(i + 1)) expect(a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1, `${a.t} / ${b.t}`).toBe(false);
    if (process.env.HD_SHOTS_DIR) {
      await page.evaluate(() => document.querySelectorAll<HTMLElement>('.tour-dim').forEach((e) => (e.style.opacity = '1')));
      await page.screenshot({ path: join(process.env.HD_SHOTS_DIR, `${id}.png`) });
    }
  });
