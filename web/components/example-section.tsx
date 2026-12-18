import { example } from '@/lib/library';
import { blobUrl } from '@/lib/shared';

/**
 * The worked hunt, shown whole: what it will submit, and what it refuses to.
 *
 * Everything here is examples/report.json, which carries `example: true` and
 * is validated as such — the page says so in the subtitle, because a sample
 * hunt read as a real engagement would be a claim about someone's live code
 * that nobody has made.
 *
 * The shape is an argument: one engagement card branches into two cards that
 * are deliberately unlike each other. The proved one is a terminal, because
 * what makes it submittable is a test that ran. The open one is a dashed sheet
 * with no terminal at all, because nothing ran — and the page would rather
 * show an empty hand than dress a guess up as a finding.
 */
export function ExampleSection() {
  const { finding, open, programme } = example;

  return (
    // py-16 rather than the design's own section padding: the sections around
    // this one set the page's vertical rhythm, and a single section opening
    // twice as far down as its neighbours reads as a mistake, not as air.
    <section className="mx-auto flex w-full max-w-[var(--ir-content)] flex-col items-center gap-4 px-[clamp(1rem,4vw,2.5rem)] py-16">
      <h2 className="ir-display text-center text-[clamp(32px,3.4vw,44px)] text-ir-fg">
        Example
      </h2>

      {/* The design sets this in the body face, not mono: it is a sentence
          about the file, not a path to type. The link carries no underline
          until hover for the same reason — it must not read as code. */}
      <p className="text-center text-[14px] text-ir-dim">
        <a
          href={blobUrl('examples/report.json')}
          className="hover:text-ir-accent hover:underline hover:underline-offset-4"
        >
          examples/report.json
        </a>{' '}
        · a sample hunt, not a real engagement
      </p>

      {/* The engagement card: the programme's terms in its own words, which is
          what a hunt is bounded by. Every clause is read from the report. */}
      <div className="ir-card mt-3 flex w-full max-w-[600px] flex-col gap-2 px-[22px] py-5">
        <span className="text-[12px] font-semibold text-ir-dim">
          Engagement card
        </span>
        <p className="text-[15px] leading-[1.6] text-ir-fg">
          {example.target}. In scope: {programme.scope}. Out of scope:{' '}
          {lower(programme.outOfScope)}. {programme.payout}. {programme.rules}
        </p>
      </div>

      {/* The branch: one engagement, two outcomes. A stem down from the card,
          then a bracket whose two sides become the drops into each column —
          drawn as one box with its bottom edge removed, so the corners are
          round and the three lines cannot drift apart. Decorative: the chips
          below say the same thing to a screen reader. */}
      <div aria-hidden className="h-[18px] w-[1.5px] bg-ir-line-strong" />
      <div
        aria-hidden
        className="-mt-4 h-5 w-[52%] rounded-t-[14px] border-[1.5px] border-b-0 border-ir-line-strong"
      />

      <div className="flex w-full flex-wrap gap-5">
        <div className="flex min-w-0 flex-1 basis-[360px] flex-col items-center gap-3.5">
          <span className="rounded-full bg-ir-fg px-3 py-1.5 text-[12px] font-semibold text-ir-bg">
            Proved · {finding.id} {sentence(finding.severity)}
          </span>

          {/* A terminal, in mono, because this is the test speaking. */}
          <div className="ir-mono flex min-h-[230px] w-full flex-col gap-3 rounded-2xl bg-ir-dk p-[22px] text-[12.5px] leading-[1.7] text-ir-lt shadow-[var(--ir-shadow-drop)]">
            <span className="text-ir-lt/60 [overflow-wrap:anywhere]">
              {finding.poc}
            </span>

            {finding.proof.map((line) => {
              // An arrow splits a line into what was tried and what came of
              // it; the outcome is the part worth the accent.
              const [lead, result] = line.split(' → ');
              return (
                <span key={line}>
                  {result ? (
                    <>
                      {lead} &rarr;{' '}
                      <span className="text-ir-glow">{result}</span>
                    </>
                  ) : (
                    line
                  )}
                </span>
              );
            })}

            <span className="text-[16px] text-ir-ok-bright">
              [PASS] matches {finding.matches.join(' · ')}
            </span>
          </div>
        </div>

        <div className="flex min-w-0 flex-1 basis-[360px] flex-col items-center gap-3.5">
          <span className="flex items-center gap-1.5 rounded-full border-[1.5px] border-dashed border-ir-accent px-[11px] py-[5px] text-[12px] font-semibold text-ir-accent">
            <span
              aria-hidden
              className="ir-pulse size-1.5 rounded-full bg-ir-accent"
            />
            Open · {open.id}
          </span>

          {/* Dashed, and no terminal: there is nothing to show running. */}
          <div className="flex min-h-[230px] w-full flex-col gap-3 rounded-2xl border-[1.5px] border-dashed border-ir-line-strong bg-ir-panel p-[22px]">
            <span className="text-[17px] font-bold leading-[1.35] text-ir-fg">
              {open.title}.
            </span>
            <span className="text-[14px] leading-[1.6] text-ir-dim">
              <strong className="font-semibold text-ir-accent">
                Stuck at gate {open.gate}, {lower(open.gateName)}:
              </strong>{' '}
              {lower(open.missing)}
            </span>
            <span className="ir-mono text-[12px] text-ir-faint">
              matches {open.matches.join(' · ')}
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}

/**
 * Lowercase a leading capital, for a field that continues a sentence rather
 * than starting one ("Missing proof: a test deploying…").
 *
 * Two capitals in a row are left alone, so an acronym or an identifier that
 * opens the field — `PoC`, `EIP-712` — is not quietly corrupted.
 */
function lower(s: string): string {
  return /^[A-Z][^A-Z]/.test(s) ? s.charAt(0).toLowerCase() + s.slice(1) : s;
}

/** "high" as the chip sets it: "High". */
function sentence(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}
