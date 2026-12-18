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
  /** The card-sized name — the full heading is four lines in a 140px card. */
  short: string;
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

/** The worked hunt from examples/report.json — see build_example() for why. */
export type ExampleHunt = {
  target: string;
  commit: string;
  /** The programme's own terms, as the engagement card states them. */
  programme: {
    scope: string;
    outOfScope: string;
    payout: string;
    rules: string;
    /** The chain family the sweep is scoped to. */
    chain: string;
  };
  finding: {
    id: string;
    severity: string;
    title: string;
    location: string;
    poc: string;
    impact: string;
    rootCause: string;
    note: string;
    steps: string[];
    submittable: boolean;
    /** Precedent ids named in `note`, pulled out by the generator. */
    matches: string[];
    /**
     * The proof reduced to the lines the dark panel shows: the limit that was
     * set, then the arithmetic that walks past it. Each restates a figure
     * already in `steps`, so the panel claims nothing the report does not.
     */
    proof: string[];
    /**
     * The figures the proof turns on. The stat tiles, the bar chart and the
     * cap line are all computed from these, so the picture cannot drift from
     * the report the way three hand-written copies of "100" would.
     */
    proofNumbers: { cap: number; calls: number; perCall: number; unit: string };
  };
  open: {
    id: string;
    title: string;
    missing: string;
    matches: string[];
    gate: number;
    gateName: string;
  };
  ruledOut: { id: string; title: string; reason: string };
  findingCount: number;
  openCount: number;
  ruledOutCount: number;
  verdictCounts: Record<string, number>;
  precedents: { id: string; verdict: string; note: string }[];
};

export const example = data.example as ExampleHunt;

/** The domains the libraries cite most, counted once per record. */
export type CitedFrom = {
  uniqueSources: number;
  featured: { domain: string; count: number };
  rest: { domain: string; count: number }[];
};

export const citedFrom = data.citedFrom as CitedFrom;

/** CHANGELOG.md, parsed. A group is either a list or a paragraph, never both. */
export type Release = {
  version: string;
  date: string;
  summary: string;
  groups: { name: string; items: string[]; note: string }[];
};

export const changelog = data.changelog as Release[];

export function byLibrary(prefix: string): Entry[] {
  return entries.filter((e) => e.library === prefix);
}

/** One record by id. Throws at build time rather than rendering a blank card. */
export function byId(id: string): Entry {
  const hit = entries.find((e) => e.id === id);
  if (!hit) throw new Error(`no precedent ${id} in the library`);
  return hit;
}

/** 2017 to this year — the span the precedents actually cover. */
export const yearsCovered = 2026 - 2017;
