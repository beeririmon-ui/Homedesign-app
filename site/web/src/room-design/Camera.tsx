/**
 * FB134, R0: a live camera, for a computer. A phone uses its own camera app through the file input (`capture`), which
 * needs no permission of the page and gives a full photo with its lens. A page whose policy does not allow the camera
 * (an Artifact's frame, or the site's own header today) never shows this button: `cameraAllowed`.
 */
import { useEffect, useRef, useState } from 'preact/hooks';
import { type Photo, fromDrawable } from './image';

export type CameraIssue = 'denied' | 'none' | 'busy';
export function cameraAllowed(): boolean {
  if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) return false;
  const policy = (document as { featurePolicy?: { allowsFeature?: (f: string) => boolean } }).featurePolicy;
  return policy?.allowsFeature?.('camera') !== false;
}
const issueOf = (e: unknown): CameraIssue => {
  const name = e instanceof DOMException ? e.name : '';
  if (name === 'NotFoundError' || name === 'OverconstrainedError') return 'none';
  return name === 'NotReadableError' || name === 'AbortError' ? 'busy' : 'denied';
};

export function Camera({ onPhoto, onIssue, onCancel }: { onPhoto: (p: Photo) => void; onIssue: (i: CameraIssue) => void; onCancel: () => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const [live, setLive] = useState(false);
  useEffect(() => {
    let stream: MediaStream | null = null;
    let gone = false;
    navigator.mediaDevices
      .getUserMedia({ audio: false, video: { facingMode: { ideal: 'environment' }, width: { ideal: 1920 }, height: { ideal: 1440 } } })
      .then(
        (s) => {
          // closed while the browser was still asking: the camera's light goes off at once
          if (gone) return s.getTracks().forEach((t) => t.stop());
          stream = s;
          if (video.current) {
            video.current.srcObject = s;
            void video.current.play().catch(() => undefined);
          }
        },
        (e: unknown) => (gone ? undefined : onIssue(issueOf(e))),
      );
    return () => {
      gone = true;
      stream?.getTracks().forEach((t) => t.stop());
    };
  }, []);
  const shoot = () => {
    const v = video.current;
    if (!v?.videoWidth) return;
    onPhoto(fromDrawable(v, v.videoWidth, v.videoHeight, null));
  };
  return (
    <div class="dr-camera" role="group" aria-label="מצלמה">
      <video ref={video} playsInline muted onLoadedData={() => setLive(true)} />
      <div class="dr-camera-act">
        <button type="button" class="btn btn-primary" disabled={!live} onClick={shoot}>
          {live ? 'צילום' : 'פותחים את המצלמה…'}
        </button>
        <button type="button" class="btn btn-ghost" onClick={onCancel}>
          ביטול
        </button>
      </div>
    </div>
  );
}
