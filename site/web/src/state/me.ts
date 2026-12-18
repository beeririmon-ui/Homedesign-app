/**
 * MOCK35 (FB112): who the server says this browser is: a guest (the cookie), an account (after a one-time code), or
 * nobody yet (no cookie: a first visit that has added nothing). Set by every answer that carries it (state/cart.ts,
 * state/account.ts); null until the first.
 */
import { signal } from '@preact/signals';
import type { MeView } from '@hd/shared/account';

export const me = signal<MeView | null>(null);

/** the flag cookie the server sets with the guest's or the account's (no id in it): a server cart or choices may exist */
export function serverKnowsUs(): boolean {
  try {
    return typeof document !== 'undefined' && /(?:^|;\s*)hd_known=1(?:;|$)/.test(document.cookie);
  } catch {
    return false;
  }
}
