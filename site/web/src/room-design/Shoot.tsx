/**
 * MOCK50 (FB138, spec 0.3 §2a): "צלמו". A finder over a furnished room of ours, one large button, the gallery beside it
 * and the example. The photo is opened and looked at on the device (§4: too dark, or out of focus, is stopped here with
 * one thing to do); a good one goes straight on, with nothing to confirm.
 */
import { useEffect, useRef, useState } from 'preact/hooks';
import type { PhotoFault } from '@hd/shared/room-design/photo-check';
import { loadShopExtra } from '../catalog';
import { mediaUrl } from '../media';
import { announce } from '../state/ui';
import { Camera, type CameraIssue, cameraAllowed } from './Camera';
import { buzz } from './feel';
import { ABOUT_HE, CAMERA_ISSUE_HE, FAULT_HE, PHOTO_ISSUE_HE } from './he';
import { IconCheck, IconGallery, IconUpload } from './icons';
import { ACCEPT, type Photo, faultOf, loadPhoto } from './image';
import { Aside, Head } from './parts';
import { Stage } from './Stage';
import { loadSample } from './sample';
import { forget, go, photo, takePhoto, takeSample } from './state';

/** the room in the finder: our own living room, whole, the plate every build ships (tools/finalize-artifact.ts) */
const ROOM = 'tour/living-room/warm-modern/M0-W/zoom';

export function Shoot() {
  const [issue, setIssue] = useState<string | null>(null);
  const [fault, setFault] = useState<PhotoFault | null>(null);
  const [busy, setBusy] = useState<'photo' | 'sample' | null>(null);
  const [live, setLive] = useState(false);
  // a phone's own camera app, or a live camera on a computer whose page may use it (decided in the browser)
  const [touch] = useState(() => matchMedia('(pointer: coarse)').matches);
  const canLive = !touch && cameraAllowed();
  const shoot = useRef<HTMLInputElement>(null);
  const pick = useRef<HTMLInputElement>(null);
  const turn = useRef(0);
  // back here is a new start: the photo's memory is given back at once
  useEffect(() => void (photo.value ? forget() : undefined), []);

  const use = (p: Photo) => {
    // spec §4: looked at here, before anything else: a photo that cannot work is stopped with one thing to do
    const f = faultOf(p);
    takePhoto(p);
    setFault(f);
    if (f) return announce(FAULT_HE[f].title);
    buzz();
    void loadShopExtra();
    go('size');
  };
  const take = async (file: File | undefined) => {
    if (!file) return;
    const mine = ++turn.current;
    setIssue(null);
    setFault(null);
    setBusy('photo');
    const r = await loadPhoto(file);
    // another file chosen meanwhile
    if (mine !== turn.current) return;
    setBusy(null);
    if ('issue' in r) return setIssue(PHOTO_ISSUE_HE[r.issue]);
    use(r.photo);
  };
  const onFile = (e: Event) => {
    const el = e.currentTarget as HTMLInputElement;
    void take(el.files?.[0]);
    // the same file may be chosen again after a mistake
    el.value = '';
  };
  const example = async () => {
    const mine = ++turn.current;
    buzz();
    setIssue(null);
    setBusy('sample');
    try {
      const s = await loadSample(!matchMedia('(max-width: 719px)').matches);
      if (mine !== turn.current) return;
      takeSample(s);
      go('size');
    } catch {
      if (mine === turn.current) setIssue('הדוגמה לא נטענה. מנסים שוב.');
    } finally {
      if (mine === turn.current) setBusy(null);
    }
  };
  const p = fault ? photo.value : null;
  const main = touch ? shoot : pick;
  return (
    <div
      class="dr-shoot"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        void take(e.dataTransfer?.files[0]);
      }}
    >
      {p ? (
        <Stage photo={p} label="התמונה שצילמתם" />
      ) : (
        <div class="dr-scene">
          <img src={mediaUrl(ROOM, 2720, 'webp')} alt="" width={2720} height={1530} />
        </div>
      )}
      <Head title={p && fault ? FAULT_HE[fault].title : touch ? 'צלמו את החדר' : 'העלו תמונה של החדר'} at={0} first />
      {live ? (
        <Camera
          onPhoto={(x) => {
            setLive(false);
            use(x);
          }}
          onIssue={(i: CameraIssue) => {
            setLive(false);
            setIssue(CAMERA_ISSUE_HE[i]);
          }}
          onCancel={() => setLive(false)}
        />
      ) : p ? null : (
        <div class="dr-finder" data-busy={busy ?? undefined} aria-hidden="true">
          <i />
          <i />
          <i />
          <i />
        </div>
      )}
      <div class="dr-foot">
        {issue ? (
          <p class="dr-say" role="alert">
            {issue}
          </p>
        ) : p && fault ? (
          <p class="dr-say" role="alert">
            {FAULT_HE[fault].fix}
          </p>
        ) : null}
        <span class="sr-only" role="status">
          {busy === 'sample' ? 'טוענים את הדוגמה' : busy ? 'פותחים את התמונה' : ''}
        </span>
        <input ref={shoot} type="file" accept="image/*" capture="environment" hidden data-file="camera" onChange={onFile} />
        <input ref={pick} type="file" accept={ACCEPT} hidden data-file="gallery" onChange={onFile} />
        {live ? null : (
          <div class="dr-press">
            {touch ? (
              <button type="button" class="dr-side-act" data-to="gallery" onClick={() => pick.current?.click()}>
                <IconGallery />
                גלריה
              </button>
            ) : canLive ? (
              <button type="button" class="dr-side-act" data-to="camera" onClick={() => (setIssue(null), setLive(true))}>
                <IconGallery />
                מצלמה
              </button>
            ) : (
              <span class="dr-side-act" aria-hidden="true" />
            )}
            <button
              type="button"
              class="dr-shutter"
              aria-label={touch ? 'צילום החדר' : 'העלאת תמונה'}
              aria-busy={busy === 'photo'}
              onClick={() => main.current?.click()}
            >
              <span>{touch ? null : <IconUpload />}</span>
            </button>
            {/* the blur's measure is not calibrated on real phones yet: the visitor may know better */}
            {fault === 'blurry' ? (
              <button type="button" class="dr-side-act" data-anyway="" onClick={() => (setFault(null), void loadShopExtra(), go('size'))}>
                <IconCheck />
                להמשיך
              </button>
            ) : (
              <button
                type="button"
                class="dr-side-act"
                data-to="example"
                aria-busy={busy === 'sample'}
                disabled={busy === 'sample'}
                onClick={() => void example()}
              >
                <span class="dr-side-pic" aria-hidden="true">
                  <img src={mediaUrl(ROOM, 2720, 'webp')} alt="" />
                </span>
                דוגמה
              </button>
            )}
          </div>
        )}
        <div class="dr-private">
          <p>התמונה נשארת במכשיר</p>
          <Aside label="פרטיות, ואיך לצלם" face="?">
            {ABOUT_HE.map((t) => (
              <p key={t}>{t}</p>
            ))}
            <p>
              <a href="/privacy/">מדיניות הפרטיות</a>
            </p>
          </Aside>
        </div>
      </div>
    </div>
  );
}
