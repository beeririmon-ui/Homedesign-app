/**
 * Checkout: contact, address, shipping, consent → POST /api/checkout → redirect to the PSP's hosted payment page
 * (a mock here). No card fields ever touch this site (no PCI scope). Errors: summary at the top + inline per field.
 */
import { useEffect, useRef, useState } from 'preact/hooks';
import type { CheckoutRequest } from '@hd/shared';
import { catalog } from '../catalog';
import { shippingFor, type Method } from './shipping';
import { Price } from '../components/Media';
import { removedNoteHe } from '@hd/shared/lines';
import { lineLabelHe, lineNameOnce } from './lineLabel';
import { api, ApiError } from '../api';
import { cart, cartError, cartStatus, forgetCart, loadCart, saveOrderToken } from '../state/cart';
import { CartLoading, CartUnavailable } from '../components/CartState';
import { navigate } from '../router';
import { validateCheckout, type FieldErrors } from '../validate';
import { copyHe } from '../copy';
import type { CheckoutStatus } from '@hd/shared/account';
import { PriceChanges, ToConfirm } from '../components/PriceChanges';
import { authBusy, authError, loadMe, logout, me, requestCode, verifyCode } from '../state/account';

const FIELDS: { k: keyof FieldErrors; label: string }[] = [
  { k: 'full_name', label: 'שם מלא' },
  { k: 'email', label: 'אימייל' },
  { k: 'phone', label: 'טלפון' },
  { k: 'city', label: 'עיר' },
  { k: 'street', label: 'רחוב' },
  { k: 'house', label: 'מספר בית' },
  { k: 'zip', label: 'מיקוד' },
  { k: 'terms', label: 'אישור התקנון' },
];

export function Checkout({ failed }: { failed: boolean }) {
  const [f, setF] = useState({ full_name: '', email: '', phone: '', city: '', street: '', house: '', apartment: '', zip: '', notes: '' });
  const [method, setMethod] = useState<Method>('economy');
  const [terms, setTerms] = useState(false);
  const [marketing, setMarketing] = useState(false);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const summary = useRef<HTMLDivElement>(null);
  // MOCK35 (FB112): the entry (a guest purchase, or a login with a one-time code) and whether a payment can be taken
  const [entry, setEntry] = useState<'guest' | 'login'>('guest');
  const [payStatus, setPayStatus] = useState<CheckoutStatus | null>(null);

  useEffect(() => {
    void loadCart();
    void loadMe();
    api.checkoutStatus().then(setPayStatus, () => setPayStatus(null));
  }, []);
  const account = me.value?.kind === 'account' ? me.value : null;
  useEffect(() => {
    if (account?.email && !f.email) setF((x) => ({ ...x, email: account.email! }));
  }, [account?.email]);
  const payClosed = payStatus?.payment === 'not_chosen';

  const c = cart.value;
  const lines = c?.lines ?? [];
  const subtotal = c?.subtotal_agorot ?? 0;
  const shipping = shippingFor(method, subtotal);
  const economy = catalog.shipping.find((s) => s.id === 'economy');
  const toFree = economy?.free_over_agorot != null ? economy.free_over_agorot - subtotal : null;

  const set = (k: keyof typeof f) => (e: Event) => setF({ ...f, [k]: (e.currentTarget as HTMLInputElement).value });

  async function submit(e: Event) {
    e.preventDefault();
    if (!c) return;
    const req: CheckoutRequest = {
      cart_id: c.id,
      customer: { full_name: f.full_name.trim(), email: f.email.trim(), phone: f.phone.trim() },
      address: { city: f.city.trim(), street: f.street.trim(), house: f.house.trim(), apartment: f.apartment.trim(), zip: f.zip.trim(), notes: f.notes.trim() },
      shipping_method: method,
      consents: { terms: terms as true, marketing },
    };
    if (payClosed) return;
    const errs = validateCheckout(req);
    setErrors(errs);
    setSubmitError(null);
    if (Object.keys(errs).length) {
      requestAnimationFrame(() => summary.current?.focus());
      return;
    }
    setBusy(true);
    try {
      const res = await api.checkout(req);
      saveOrderToken(res.order_id, res.order_token);
      forgetCart();
      if (api.kind === 'mock') navigate(res.redirect_url);
      else location.assign(res.redirect_url); // the PSP's hosted page (another origin in production)
    } catch (err) {
      setSubmitError(err instanceof ApiError ? (err.messageHe ?? 'לא הצלחנו ליצור את ההזמנה. נסו שוב.') : 'לא הצלחנו ליצור את ההזמנה. נסו שוב.');
      // ת11: a line stopped being sold since the summary was drawn: the summary is redrawn from the server
      if (err instanceof ApiError && (err.code === 'cart_changed' || err.code === 'price_changed')) void loadCart();
      requestAnimationFrame(() => summary.current?.focus());
    } finally {
      setBusy(false);
    }
  }

  const field = (k: keyof typeof f & keyof FieldErrors, label: string, props: Record<string, unknown> = {}, hint?: string) => (
    <div class="field">
      <label htmlFor={`f-${k}`}>{label}</label>
      {hint ? (
        <span class="hint" id={`h-${k}`}>
          {hint}
        </span>
      ) : null}
      <input
        id={`f-${k}`}
        name={k}
        value={f[k]}
        onInput={set(k)}
        aria-invalid={errors[k] ? 'true' : undefined}
        aria-describedby={[hint ? `h-${k}` : '', errors[k] ? `e-${k}` : ''].filter(Boolean).join(' ') || undefined}
        {...props}
      />
      {errors[k] ? (
        <span class="err" id={`e-${k}`}>
          {errors[k]}
        </span>
      ) : null}
    </div>
  );

  const errList = FIELDS.filter((x) => errors[x.k]);
  const consentHe = copyHe('checkout.marketing_consent');
  return (
    <div class="wrap page">
      <div class="page-head">
        <h1 tabIndex={-1}>פרטים לתשלום</h1>
        <p class="muted">התשלום מתבצע בדף המאובטח של חברת הסליקה. פרטי האשראי לא עוברים דרך האתר הזה.</p>
      </div>
      {failed ? (
        <p class="notice error" role="alert">
          התשלום לא הושלם ולא חויבתם. אפשר לנסות שוב.
        </p>
      ) : null}
      <PriceChanges cart={c} />
      {c?.removed ? (
        // ת11: a quiet notice, never an alarm: the line left the cart and is not charged
        <p class="notice removed-note" role="status">
          {removedNoteHe(c.removed)}
        </p>
      ) : null}
      {cartStatus.value === 'loading' ? (
        // S21, QA ת63: the saved cart is on its way: a quiet placeholder, never "nothing to pay"
        <CartLoading />
      ) : cartStatus.value === 'failed' && !c ? (
        <>
          <p class="notice error" role="alert">
            {cartError.value}
          </p>
          <CartUnavailable />
        </>
      ) : !lines.length ? (
        <div class="notice">
          <p>הסל ריק, אין מה לשלם.</p>
          <p>
            {/* S12, ת25: a 44 px target (G7.7), in the button's style */}
            <a class="btn btn-ghost" href="/rooms/living-room/">
              חזרה לסלון
            </a>
          </p>
        </div>
      ) : (
        <div class="cart-grid">
          <form class="form" onSubmit={submit} noValidate aria-describedby="req-note">
            <div ref={summary} tabIndex={-1}>
              {errList.length ? (
                <div class="error-summary" role="alert">
                  <h2>יש לתקן {errList.length === 1 ? 'שדה אחד' : `${errList.length} שדות`}</h2>
                  <ul>
                    {errList.map((x) => (
                      <li key={x.k}>
                        <a href={`#f-${x.k}`}>
                          {x.label}: {errors[x.k]}
                        </a>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : submitError ? (
                <p class="notice error" role="alert">
                  {submitError}
                </p>
              ) : null}
            </div>
            <CheckoutEntry entry={entry} setEntry={setEntry} onEmail={(email) => setF((x) => ({ ...x, email }))} />
            <p id="req-note" class="small muted">
              כל השדות חובה, חוץ מדירה, מיקוד והערות.
            </p>
            <fieldset>
              <legend>
                <span class="num">1</span> פרטי קשר
              </legend>
              {field('full_name', 'שם מלא', { autocomplete: 'name', required: true })}
              <div class="fields-2">
                {field(
                  'email',
                  'אימייל',
                  { type: 'email', autocomplete: 'email', inputMode: 'email', dir: 'ltr', required: true },
                  // S18: what the address is for, in words that promise no email while none is sent (site/copy)
                  copyHe('checkout.email_hint') ?? undefined,
                )}
                {field('phone', 'טלפון', { type: 'tel', autocomplete: 'tel', inputMode: 'tel', dir: 'ltr', required: true }, 'לשליח, למשל 050-1234567.')}
              </div>
            </fieldset>
            <fieldset>
              <legend>
                <span class="num">2</span> כתובת למשלוח
              </legend>
              <div class="fields-2">
                {field('city', 'עיר', { autocomplete: 'address-level2', required: true })}
                {field('street', 'רחוב', { autocomplete: 'address-line1', required: true })}
              </div>
              <div class="fields-2">
                {field('house', 'מספר בית', { inputMode: 'numeric', required: true })}
                <div class="field">
                  <label htmlFor="f-apartment">דירה (רשות)</label>
                  <input id="f-apartment" name="apartment" value={f.apartment} onInput={set('apartment')} autocomplete="address-line2" />
                </div>
              </div>
              {field('zip', 'מיקוד (רשות)', { inputMode: 'numeric', autocomplete: 'postal-code', dir: 'ltr' }, '7 ספרות.')}
              <div class="field">
                <label htmlFor="f-notes">הערות לשליח (רשות)</label>
                <textarea id="f-notes" name="notes" rows={2} maxLength={200} value={f.notes} onInput={set('notes')} />
              </div>
            </fieldset>
            <fieldset>
              <legend>
                <span class="num">3</span> משלוח
              </legend>
              {catalog.shipping.map((s) => {
                const price = shippingFor(s.id, subtotal);
                return (
                  <label key={s.id} class="choice">
                    <input type="radio" name="shipping" value={s.id} checked={method === s.id} onChange={() => setMethod(s.id)} />
                    <span>
                      <strong>{s.label_he}</strong>
                      <br />
                      <span class="small muted">{s.days_he}</span>
                    </span>
                    <span class="num">{price === 0 ? 'חינם' : <Price agorot={price} />}</span>
                  </label>
                );
              })}
              {toFree !== null && toFree > 0 ? (
                <p class="small muted">
                  עוד <Price agorot={toFree} /> בסל, והמשלוח החסכוני חינם.
                </p>
              ) : null}
            </fieldset>
            <div class="field">
              <label class="check">
                <input
                  type="checkbox"
                  checked={terms}
                  onChange={(e) => setTerms(e.currentTarget.checked)}
                  aria-invalid={errors.terms ? 'true' : undefined}
                  aria-describedby={errors.terms ? 'e-terms' : undefined}
                  id="f-terms"
                />
                <span>
                  קראתי ואני מסכים/ה ל<a href="/terms/">תקנון</a> ול<a href="/returns/">מדיניות הביטולים וההחזרות</a>.
                </span>
              </label>
              {errors.terms ? (
                <span class="err" id="e-terms">
                  {errors.terms}
                </span>
              ) : null}
            </div>
            {
              // S18: the consent to marketing email is asked only where a provider can send it; until then, no box
              consentHe ? (
                <label class="check">
                  <input type="checkbox" checked={marketing} onChange={(e) => setMarketing(e.currentTarget.checked)} />
                  <span>{consentHe}</span>
                </label>
              ) : null
            }
            <ToConfirm cart={c} />
            {payClosed ? (
              // MOCK35 (FB112): the gateway is not chosen yet (Grow / PayPlus / Cardcom): the checkout stops here, clearly
              <div class="pay-placeholder notice warn" role="status" data-payment="not_chosen">
                <h2>שלב התשלום</h2>
                <p>{payStatus!.message_he}</p>
                <button type="button" class="btn btn-primary" disabled>
                  התשלום עוד לא זמין
                </button>
              </div>
            ) : (
              <>
                {payStatus?.payment === 'simulated' ? (
                  <p class="small muted pay-simulated" data-payment="simulated">
                    {payStatus.message_he}
                  </p>
                ) : null}
                <button type="submit" class="btn btn-primary" disabled={busy} aria-busy={busy}>
                  {busy ? 'יוצרים את ההזמנה…' : 'מעבר לתשלום מאובטח'}
                </button>
              </>
            )}
          </form>
          <aside class="summary" aria-labelledby="sum-title">
            <h2 id="sum-title">ההזמנה</h2>
            <ul class="small" style={{ margin: 0, paddingInlineStart: 18 }}>
              {lines.map((l) => (
                <li key={`${l.variant_id}:${l.pack}`}>
                  {lineNameOnce(l.name_he, lineLabelHe(l))} × {l.qty}
                </li>
              ))}
            </ul>
            <dl>
              <dt>סכום ביניים</dt>
              <dd>
                <Price agorot={subtotal} />
              </dd>
              <dt>משלוח</dt>
              <dd>{shipping === 0 ? 'חינם' : <Price agorot={shipping} />}</dd>
              <dt class="total">לתשלום</dt>
              <dd class="total">
                <Price agorot={subtotal + shipping} />
              </dd>
            </dl>
            <p class="small muted">{copyHe('checkout.total_note')}</p>
          </aside>
        </div>
      )}
    </div>
  );
}

/**
 * MOCK35 (FB112): how the customer goes on: a guest purchase (email, phone and address, below: nothing else is asked),
 * or a login with a one-time code (the cart and the wheel choices are merged into the account). The login opens only
 * where a code can reach the customer (no email provider yet: the local runs only); elsewhere it says so, and the guest
 * purchase stands.
 */
function CheckoutEntry({ entry, setEntry, onEmail }: { entry: 'guest' | 'login'; setEntry: (e: 'guest' | 'login') => void; onEmail: (e: string) => void }) {
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [step, setStep] = useState<'email' | 'code'>('email');
  const [devNote, setDevNote] = useState(false);
  const who = me.value;
  if (who?.kind === 'account')
    return (
      <div class="checkout-entry" data-entry="account">
        <p>
          מחוברים כ-<bdi dir="ltr">{who.email}</bdi>. הסל והבחירות בגלגלים נשמרים בחשבון.{' '}
          <button type="button" class="link-btn" onClick={() => void logout()}>
            התנתקות
          </button>
        </p>
      </div>
    );
  const loginOpen = who?.login_available === true;
  return (
    <fieldset class="checkout-entry" data-entry={entry}>
      <legend>איך ממשיכים?</legend>
      <div class="entry-choice" role="radiogroup" aria-label="איך ממשיכים">
        <label class="choice">
          <input type="radio" name="entry" checked={entry === 'guest'} onChange={() => setEntry('guest')} />
          <span>
            <strong>קנייה כאורח</strong>
            <br />
            <span class="small muted">אימייל, טלפון וכתובת, בלי סיסמה ובלי חשבון.</span>
          </span>
        </label>
        <label class="choice">
          <input type="radio" name="entry" checked={entry === 'login'} onChange={() => setEntry('login')} />
          <span>
            <strong>התחברות / הרשמה</strong>
            <br />
            <span class="small muted">קוד חד-פעמי, בלי סיסמה. הסל נשמר בכל מכשיר.</span>
          </span>
        </label>
      </div>
      {entry === 'login' ? (
        !loginOpen ? (
          <p class="notice" role="status">
            ההתחברות עוד לא פתוחה. אפשר לקנות כאורח, והסל נשמר בדפדפן הזה.
          </p>
        ) : step === 'email' ? (
          <div class="field login-step">
            <label htmlFor="l-email">כתובת ההתחברות</label>
            <input id="l-email" type="email" dir="ltr" autocomplete="email" inputMode="email" value={email} onInput={(e) => setEmail(e.currentTarget.value)} />
            <button
              type="button"
              class="btn btn-ghost"
              disabled={authBusy.value || !email.includes('@')}
              onClick={async () => {
                const r = await requestCode(email.trim());
                if (!r.ok) return;
                setStep('code');
                if (r.devCode) {
                  setCode(r.devCode);
                  setDevNote(true);
                }
              }}
            >
              המשך
            </button>
          </div>
        ) : (
          <div class="field login-step">
            <label htmlFor="l-code">הקוד (6 ספרות)</label>
            <input
              id="l-code"
              dir="ltr"
              inputMode="numeric"
              autocomplete="one-time-code"
              maxLength={6}
              value={code}
              onInput={(e) => setCode(e.currentTarget.value.replace(/\D/g, ''))}
            />
            {devNote ? <span class="hint">בסביבה המקומית אין שליחת מייל: הקוד מולא בשבילכם.</span> : null}
            <button
              type="button"
              class="btn btn-primary"
              disabled={authBusy.value || code.length !== 6}
              onClick={async () => {
                if (await verifyCode(email.trim(), code)) {
                  onEmail(email.trim());
                  setEntry('guest');
                }
              }}
            >
              התחברות
            </button>
          </div>
        )
      ) : null}
      {entry === 'login' && authError.value ? (
        <p class="err" role="alert">
          {authError.value}
        </p>
      ) : null}
    </fieldset>
  );
}
