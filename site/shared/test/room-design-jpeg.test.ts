/** FB134: a photo's file without a decoder (shared/src/room-design/jpeg.ts): real JPEGs, made here with an EXIF block. */
import sharp from 'sharp';
import { describe, expect, it } from 'vitest';
import { focal35Of, hasMetadata, jpegSize, sniff, stripJpeg } from '../src/room-design/jpeg';

const photo = async (o: { focal?: number; orientation?: number } = {}): Promise<Uint8Array> => {
  let s = sharp({ create: { width: 640, height: 480, channels: 3, background: '#cdc3b4' } }).jpeg({ quality: 80 });
  s = s.withExif({
    IFD0: { Make: 'TestPhone', ...(o.orientation ? { Orientation: String(o.orientation) } : {}) },
    IFD2: o.focal ? { FocalLengthIn35mmFilm: String(o.focal) } : {},
    IFD3: { GPSLatitudeRef: 'N', GPSLatitude: '32/1 5/1 7/1' },
  });
  return new Uint8Array(await s.toBuffer());
};
const latin = (b: Uint8Array) => Buffer.from(b).toString('latin1');

describe('the photo’s file', () => {
  it('reads the lens (35 mm equivalent), and null when the file does not say', async () => {
    expect(focal35Of(await photo({ focal: 24 }))).toBe(24);
    expect(focal35Of(await photo())).toBeNull();
    expect(focal35Of(new Uint8Array(40))).toBeNull();
    // a cut file is not a lens, and not a crash
    for (const n of [4, 24, 60, 120]) expect(focal35Of((await photo({ focal: 24 })).subarray(0, n))).toBeNull();
  });

  it('strips every bit of metadata and what is glued after the picture, and the picture still opens, the same', async () => {
    const b = await photo({ focal: 26 });
    const glued = new Uint8Array([...b, ...Buffer.from('ftypmp42 GPS 32.0853')]);
    expect(hasMetadata(b)).toBe(true);
    expect(latin(b)).toContain('TestPhone');
    const out = stripJpeg(glued)!;
    expect(hasMetadata(out)).toBe(false);
    expect(latin(out)).not.toMatch(/Exif|TestPhone|GPS|ftyp/);
    expect(jpegSize(out)).toEqual({ w: 640, h: 480 });
    const px = (x: Uint8Array) => sharp(x).raw().toBuffer();
    expect((await px(out)).equals(await px(b))).toBe(true);
  });

  it('is null for a file that is not a whole JPEG', async () => {
    const b = await photo();
    expect(stripJpeg(b.subarray(0, b.length - 40))).toBeNull();
    expect(stripJpeg(b.subarray(0, 30))).toBeNull();
    expect(stripJpeg(new Uint8Array(100))).toBeNull();
  });

  it('knows a file by its first bytes, whatever its name', async () => {
    const box = (brand: string) => new Uint8Array(Buffer.from(`\0\0\0\x18ftyp${brand}\0\0\0\0mif1`, 'latin1'));
    expect(sniff(await photo())).toBe('jpeg');
    expect(['heic', 'heix', 'mif1', 'hevc'].map((b) => sniff(box(b)))).toEqual(['heic', 'heic', 'heic', 'heic']);
    expect(sniff(box('avif'))).toBe('avif');
    expect(sniff(new Uint8Array(Buffer.from('%PDF-1.7')))).toBe('unknown');
    expect(sniff(new Uint8Array(0))).toBe('unknown');
  });
});
