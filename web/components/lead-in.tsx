import { Fragment } from 'react';
import { CodeText } from '@/components/code-text';

/** Up to here is a lead-in; past it the sentence is the bullet itself. */
const MAX_LEAD = 46;

/**
 * Changelog bullets are written lead-in first — "README split. It had been
 * carrying…", "Slash commands (`commands/`): `/iranti:hunt` for…" — so the
 * opening clause is set in the reading weight and the rest follows it.
 *
 * The lead-in is found, not invented: it is the text up to the first `. ` or
 * `: ` and only when that lands inside MAX_LEAD characters. A bullet that is
 * one plain sentence has no lead-in and is rendered whole, which is why
 * "Repaired the ten dead citations the new verifier found." is not emboldened.
 */
export function LeadIn({ children }: { children: string }) {
  const cut = findLead(children);
  if (cut < 0) return <CodeText>{children}</CodeText>;

  return (
    <Fragment>
      <strong className="font-semibold text-ir-fg">
        <CodeText>{children.slice(0, cut)}</CodeText>
      </strong>{' '}
      <CodeText>{children.slice(cut).trimStart()}</CodeText>
    </Fragment>
  );
}

function findLead(text: string): number {
  for (const sep of ['. ', ': ']) {
    const at = text.indexOf(sep);
    // A separator inside a code span or a link is punctuation, not the end of
    // a clause, so the cut never lands inside an unclosed `…` or […](…).
    if (at > 0 && at + sep.length <= MAX_LEAD) {
      const head = text.slice(0, at);
      const ticks = head.split('`').length - 1;
      const open = head.split('[').length - head.split(']').length;
      if (ticks % 2 === 0 && open === 0) return at + 1;
    }
  }
  return -1;
}
