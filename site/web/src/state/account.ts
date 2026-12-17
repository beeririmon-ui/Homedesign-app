/**
 * MOCK35 (FB112): the customer account, optional. An email and a one-time code (no password); the server merges the
 * guest's cart and wheel choices into the account on login, and this module takes both back: the cart (state/cart.ts
 * adoptCart) and the choices (tour/choices.ts applyServerChoices). Until an email provider is chosen the server
 * answers "login_unavailable" outside the local runs, and the checkout offers the guest purchase only.
 */
import { signal } from '@preact/signals';
import { api, ApiError } from '../api';
import { adoptCart, loadCart } from './cart';
import { me } from './me';
import { applyServerChoices } from '../tour/choices';

export { me };
export const authBusy = signal(false);
export const authError = signal<string | null>(null);

const words = (e: unknown, fallback: string) => (e instanceof ApiError && e.messageHe ? e.messageHe : fallback);

export async function loadMe(): Promise<void> {
  try {
    me.value = await api.me();
  } catch {
    // unknown: the checkout shows the guest purchase, which needs nothing from the server
  }
}

/** asks for a code; locally (no email provider) the answer carries it, and the form fills it in */
export async function requestCode(email: string): Promise<{ ok: boolean; devCode?: string }> {
  authBusy.value = true;
  authError.value = null;
  try {
    const r = await api.authCode(email);
    return { ok: true, devCode: r.dev_code };
  } catch (e) {
    authError.value = words(e, 'לא הצלחנו לשלוח קוד. נסו שוב.');
    return { ok: false };
  } finally {
    authBusy.value = false;
  }
}

export async function verifyCode(email: string, code: string): Promise<boolean> {
  authBusy.value = true;
  authError.value = null;
  try {
    const r = await api.authVerify(email, code);
    me.value = r.me;
    adoptCart(r.cart);
    applyServerChoices(r.choices.choices);
    return true;
  } catch (e) {
    authError.value = words(e, 'לא הצלחנו להתחבר. נסו שוב.');
    return false;
  } finally {
    authBusy.value = false;
  }
}

export async function logout(): Promise<void> {
  try {
    await api.logout();
  } finally {
    me.value = me.value ? { kind: 'guest', login_available: me.value.login_available } : null;
    adoptCart(null);
    void loadCart();
  }
}
