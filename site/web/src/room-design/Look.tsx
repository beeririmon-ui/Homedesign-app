/**
 * MOCK60 (spec §9 and §3 ב): the visitor's own photo, and the one sentence that comes before it leaves their device: what
 * is sent, to whom, and what is kept. "מסכימים" sends it; whoever agreed before comes here with the photo on its way.
 * While it is looked at the screen is the photo itself, with one slow line of light.
 */
import { ABOUT_HE, CONSENT_HE } from './he';
import { buzz } from './feel';
import { look, solve } from './flow';
import { Aside, Head, Stop } from './parts';
import { Stage } from './Stage';
import { busy, making, photo, trouble } from './state';

export function Look() {
  const p = photo.value!;
  const t = trouble.value;
  return (
    <div class="dr-look" data-busy={busy.value ? '' : undefined}>
      <Stage photo={p} label="התמונה שצילמתם" over={busy.value ? <span class="dr-scan" aria-hidden="true" /> : null} />
      <Head title={busy.value ? (making.value?.slow ? 'עוד רגע' : 'מסתכלים על החדר') : t ? 'רגע' : 'שולחים?'} at={0} still={busy.value} quiet={!!t} />
      <div class="dr-foot">
        {t ? (
          <Stop t={t} onAct={() => void solve(t)} />
        ) : busy.value ? (
          <span class="sr-only" role="status">
            {making.value?.slow ? 'עוד רגע' : 'מסתכלים על החדר'}
          </span>
        ) : (
          <div class="dr-consent">
            <p>
              {CONSENT_HE} <span>בלי אנשים בתמונה.</span>
            </p>
            <Aside label="מה נשלח, ולמה" face="?">
              {ABOUT_HE.map((x) => (
                <p key={x}>{x}</p>
              ))}
              <p>
                <a href="/privacy/">מדיניות הפרטיות</a>
              </p>
            </Aside>
            <button type="button" class="dr-go" data-agree="" onClick={() => (buzz(), void look())}>
              מסכימים
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
