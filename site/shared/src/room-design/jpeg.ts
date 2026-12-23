/**
 * FB134 (spec §3.1, §4): a photo's file, without a decoder: what it is, its lens, and a JPEG without its metadata.
 * The page draws the photo on a canvas and writes a new JPEG, which carries none; the server runs `stripJpeg` on what
 * it gets all the same, so a place or a phone's name never reaches a provider or a log.
 */
export type FileKind = 'jpeg' | 'png' | 'webp' | 'avif' | 'heic' | 'gif' | 'unknown';

const ascii = (b: Uint8Array, at: number, n: number): string => String.fromCharCode(...b.subarray(at, at + n));
/** what the file is, by its first bytes (a phone's HEIC often comes with no type, or named .jpg) */
export function sniff(b: Uint8Array): FileKind {
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return 'jpeg';
  if (ascii(b, 0, 8) === '\x89PNG\r\n\x1a\n') return 'png';
  if (ascii(b, 0, 4) === 'RIFF' && ascii(b, 8, 4) === 'WEBP') return 'webp';
  if (ascii(b, 0, 4) === 'GIF8') return 'gif';
  if (ascii(b, 4, 4) === 'ftyp') {
    const brands = ascii(b, 8, Math.min(56, Math.max(0, b.length - 8)));
    if (/avif|avis/.test(brands)) return 'avif';
    if (/hei[cxms]|hev[cxms]|mif1|msf1/.test(brands)) return 'heic';
  }
  return 'unknown';
}

type Segment = { marker: number; at: number; len: number };
/** the JPEG's segments up to the picture's data: [marker, offset of its length, length] */
function* segments(b: Uint8Array): Generator<Segment> {
  let i = 2;
  while (i + 4 <= b.length && b[i] === 0xff) {
    const marker = b[i + 1]!;
    if (marker === 0xff) {
      i++;
      continue;
    }
    if (marker === 0xda || marker === 0xd9) return;
    const len = (b[i + 2]! << 8) | b[i + 3]!;
    if (len < 2 || i + 2 + len > b.length) return;
    yield { marker, at: i, len };
    i += 2 + len;
  }
}

/** the lens in the photo's EXIF, as a 35 mm equivalent (tag 0xA405); null when the file does not say */
export function focal35Of(b: Uint8Array): number | null {
  if (sniff(b) !== 'jpeg') return null;
  for (const s of segments(b)) {
    if (s.marker !== 0xe1 || ascii(b, s.at + 4, 4) !== 'Exif') continue;
    const t = s.at + 10;
    const v = new DataView(b.buffer, b.byteOffset + t, Math.max(0, s.len - 8));
    try {
      const le = v.getUint16(0) === 0x4949;
      const find = (ifd: number, tag: number): number | null => {
        const n = v.getUint16(ifd, le);
        for (let k = 0; k < Math.min(n, 200); k++) {
          const e = ifd + 2 + k * 12;
          if (v.getUint16(e, le) === tag) return v.getUint16(e + 2, le) === 3 ? v.getUint16(e + 8, le) : v.getUint32(e + 8, le);
        }
        return null;
      };
      const exif = find(v.getUint32(4, le), 0x8769);
      const mm = exif === null ? null : find(exif, 0xa405);
      return mm && mm >= 10 && mm <= 200 ? mm : null;
    } catch {
      return null; // a cut or a broken EXIF block
    }
  }
  return null;
}

/** whether a JPEG still carries metadata of any kind (EXIF, XMP, IPTC, a comment) */
export const hasMetadata = (b: Uint8Array): boolean => [...segments(b)].some((s) => dropped(s.marker));
/** APP1–APP15 but the colour's own (APP2 ICC, APP14 Adobe), and comments */
const dropped = (m: number): boolean => m === 0xfe || (m >= 0xe1 && m <= 0xef && m !== 0xe2 && m !== 0xee);

/** the same picture without its metadata; null when it is not a JPEG whose segments can be read to the picture's data */
export function stripJpeg(b: Uint8Array): Uint8Array | null {
  if (sniff(b) !== 'jpeg') return null;
  const keep: Uint8Array[] = [b.subarray(0, 2)];
  let end = 2;
  for (const s of segments(b)) {
    if (s.at !== end) keep.push(b.subarray(end, s.at));
    if (!dropped(s.marker)) keep.push(b.subarray(s.at, s.at + 2 + s.len));
    end = s.at + 2 + s.len;
  }
  if (b[end] !== 0xff || b[end + 1] !== 0xda) return null;
  // the picture ends at its first end mark (inside its data an 0xFF is always followed by something else): what a phone
  // adds after it, a film clip or another picture with its own place in it, goes too
  let eoi = end + 2;
  while (eoi + 1 < b.length && !(b[eoi] === 0xff && b[eoi + 1] === 0xd9)) eoi++;
  if (eoi + 1 >= b.length) return null;
  keep.push(b.subarray(end, eoi + 2));
  const out = new Uint8Array(keep.reduce((n, k) => n + k.length, 0));
  let at = 0;
  for (const k of keep) {
    out.set(k, at);
    at += k.length;
  }
  return out;
}
/** width and height from the JPEG's frame header; null without one */
export function jpegSize(b: Uint8Array): { w: number; h: number } | null {
  for (const s of segments(b))
    if (s.marker >= 0xc0 && s.marker <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(s.marker))
      return { h: (b[s.at + 5]! << 8) | b[s.at + 6]!, w: (b[s.at + 7]! << 8) | b[s.at + 8]! };
  return null;
}
