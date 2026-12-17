import { useEffect, useState } from 'react';

/** Cycles an index 0..count-1 on a timer. Returns [index, setIndex] so callers
 * can also jump to a specific index manually (e.g. on click) — the interval
 * just keeps advancing from wherever it currently is. */
export function useAutoCycle(count: number, intervalMs = 3000) {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    if (count <= 1) return;
    const id = setInterval(() => setIndex((i) => (i + 1) % count), intervalMs);
    return () => clearInterval(id);
  }, [count, intervalMs]);

  return [index, setIndex] as const;
}
