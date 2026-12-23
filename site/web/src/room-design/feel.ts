/** MOCK50 (FB138, spec 0.3 §2a.8): every touch is answered at once: a light buzz where the phone has one, and a number
 *  that runs to its new value. Whoever asked for less motion gets the answer without the way to it. */
import { useEffect, useRef, useState } from 'preact/hooks';
import { prefersReducedMotion } from '../motion';

export function buzz(ms = 10): void {
  try {
    if (!prefersReducedMotion()) navigator.vibrate?.(ms);
  } catch {
    // a host that forbids it: the picture answers all the same
  }
}

/** a sum that runs to its value; `from`: where the first run starts (the result counts from nothing) */
export function useRunning(value: number, ms = 350, from = value): number {
  const [shown, setShown] = useState(prefersReducedMotion() ? value : from);
  const now = useRef(shown);
  useEffect(() => {
    if (prefersReducedMotion() || now.current === value) {
      now.current = value;
      setShown(value);
      return;
    }
    const start = now.current;
    const t0 = performance.now();
    let raf = 0;
    const tick = (t: number) => {
      const k = Math.min(1, Math.max(0, (t - t0) / ms));
      // whole shekels on the way, the exact sum at its end
      now.current = k < 1 ? Math.round((start + (value - start) * (1 - (1 - k) ** 3)) / 100) * 100 : value;
      setShown(now.current);
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]);
  return shown;
}
