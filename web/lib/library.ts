import data from '@/data/library.json';

export type Entry = {
  id: string;
  title: string;
  section: string;
  check: string;
  meta: string;
  urls: string[];
  sourceText: string;
  xref: string;
  library: string;
};

export type Library = {
  prefix: string;
  heading: string;
  blurb: string;
  file: string;
  count: number;
};

export type AttackClass = { heading: string; bullets: string[] };

export const totals = data.totals as {
  precedents: number;
  checks: number;
  crossRefs: number;
  libraries: number;
  classes: number;
};

export const libraries = data.libraries as Library[];
export const entries = data.entries as Entry[];
export const classes = data.classes as AttackClass[];

export const withChecks = entries.filter((e) => e.check);

export function byLibrary(prefix: string): Entry[] {
  return entries.filter((e) => e.library === prefix);
}

/** 2017 to this year — the span the precedents actually cover. */
export const yearsCovered = 2026 - 2017;
