/** MOCK50 (FB138): "שיתוף": the finished picture, handed over only when the visitor asks. */

const LINE = '#f1ece4';

const jpeg = (c: HTMLCanvasElement): Promise<Blob | null> => new Promise((ok) => c.toBlob(ok, 'image/jpeg', 0.9));
function keep(blob: Blob, name: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
/**
 * MOCK50 (FB138, §2a.11): the finished room, handed to the phone's own share sheet (only when the visitor asks; the page
 * itself sends nothing), or saved as a file where there is none. The picture says what it is.
 */
export async function shareRoom(from: HTMLCanvasElement | null, style: string, /** what the picture says it is */ what: string): Promise<void> {
  if (!from?.width) return;
  const c = document.createElement('canvas');
  c.width = from.width;
  c.height = from.height;
  const g = c.getContext('2d');
  if (!g) return;
  g.drawImage(from, 0, 0);
  const u = c.width / 40;
  g.font = `500 ${u}px "IBM Plex Sans Hebrew", Assistant, sans-serif`;
  const text = what;
  const w = g.measureText(text).width + 1.4 * u;
  g.fillStyle = 'rgba(18, 17, 15, 0.72)';
  g.fillRect(c.width - w - u, c.height - 3 * u, w, 2 * u);
  g.fillStyle = LINE;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(text, c.width - w / 2 - u, c.height - 2 * u);
  const blob = await jpeg(c);
  if (!blob) return;
  const file = new File([blob], 'my-room.jpg', { type: 'image/jpeg' });
  try {
    if (navigator.canShare?.({ files: [file] })) return await navigator.share({ files: [file], title: `החדר בסגנון ${style}` });
  } catch (e) {
    // the visitor closed the share sheet: nothing more to do
    if (e instanceof DOMException && e.name === 'AbortError') return;
  }
  keep(blob, 'my-room.jpg');
}
