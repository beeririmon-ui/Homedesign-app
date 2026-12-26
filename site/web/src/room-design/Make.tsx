/**
 * MOCK60 (FB142 (2); §12.1): the picture is made in front of the visitor: their room, then their room without the old
 * things, then the products. The stages have their real names and each is over when the server's answer came: no percent
 * and no countdown, which nobody here knows. One slow line of light says that it works; whoever asked for less motion
 * sees the stages alone.
 */
import { EXAMPLE_HE, SLOW_HE } from './he';
import { solve } from './flow';
import { IconCheck } from './icons';
import { Head, StillPic, Stop } from './parts';
import { Pic, Stage } from './Stage';
import { choiceOf, making, mode, photo, ticks, trouble } from './state';

export function Make() {
  const m = making.value;
  const t = trouble.value;
  const mine = mode.value === 'mine';
  return (
    <div class="dr-make" data-done={m?.done} data-bare={m?.bare ? '' : undefined}>
      <Stage
        photo={photo.value!}
        label={mine ? 'החדר שלכם' : 'חדר הדוגמה שלנו'}
        over={
          <>
            {m?.bare ? <Pic of={m.bare} label="החדר, בלי מה שמוחלף" class="dr-bare" /> : null}
            {t ? null : <span class="dr-scan" aria-hidden="true" />}
            {mine ? null : <span class="dr-tag">{EXAMPLE_HE}</span>}
          </>
        }
      />
      <Head title={t ? 'רגע' : mine ? 'מעצבים, לוקח כדקה' : 'ככה זה נראה'} at={2} still={!t} quiet={!!t} />
      <div class="dr-foot">
        {t ? (
          <Stop t={t} onAct={() => void solve(t)} />
        ) : (
          <>
            <div class="dr-waiting" aria-hidden="true">
              {ticks.value.map((id, i) => {
                const o = choiceOf(id);
                return o?.still ? <StillPic key={id} still={o.still} class={`dr-come-pic dr-float dr-float-${i}`} /> : null;
              })}
            </div>
            <ol class="dr-stages">
              {(m?.stages ?? []).map((s, i) => (
                <li key={s} data-state={i < m!.done ? 'done' : i === m!.done ? 'now' : 'next'} aria-current={i === m!.done ? 'step' : undefined}>
                  <span aria-hidden="true">{i < m!.done ? <IconCheck /> : null}</span>
                  {s}
                </li>
              ))}
            </ol>
            <p class="dr-honest" role="status">
              {m?.slow ? SLOW_HE : <span class="sr-only">{m?.stages[m.done] ?? 'מתחילים'}</span>}
            </p>
          </>
        )}
      </div>
    </div>
  );
}
