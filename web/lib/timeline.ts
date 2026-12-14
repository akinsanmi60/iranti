import library from '@/data/library.json';

export type TimelineEvent = {
  year: number;
  month: number;
  label: string;
  lossM: number;
  major: boolean;
};

export type TimelineArc = {
  from: { year: number; month: number };
  to: { year: number; month: number };
  height: number;
  label: string;
};

/** Geometry for the hero chart. Mirrors assets/social-preview.py, which draws
 *  the same incidents for the link-preview card, so the two agree by
 *  construction — both read tools/incidents.py. */
/* `base` is set just under the tallest arc plus its label, so the chart
   reserves no empty sky above the highest curve. */
export const VIEW = { w: 1200, h: 272, left: 44, right: 1156, base: 150 };

const FIRST = 2017.25;
const LAST = 2026.75;

export function xAt(year: number, month = 1): number {
  const t = year + (month - 1) / 12;
  return VIEW.left + ((t - FIRST) / (LAST - FIRST)) * (VIEW.right - VIEW.left);
}

/** Area-true-ish sizing: a dot twice the radius is four times the loss. */
export function radius(lossM: number): number {
  if (lossM <= 0) return 5.2;
  return 3 + Math.sqrt(lossM) * 0.6;
}

export const timeline = library.timeline as {
  caughtFirst: string;
  events: TimelineEvent[];
  arcs: TimelineArc[];
};

export const years = Array.from({ length: 9 }, (_, i) => 2018 + i);

/** Events in draw order: biggest first, so small dots stay on top of big ones. */
export const eventsByArea = [...timeline.events].sort(
  (a, b) => radius(b.lossM) - radius(a.lossM),
);

/** Events in time order, for staggering the entrance left to right. */
export const eventsByDate = [...timeline.events].sort(
  (a, b) => xAt(a.year, a.month) - xAt(b.year, b.month),
);

export function staggerIndex(e: TimelineEvent): number {
  return eventsByDate.indexOf(e);
}
