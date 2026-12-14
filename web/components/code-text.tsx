import { Fragment } from 'react';

/**
 * The precedent libraries are markdown, so identifiers arrive wrapped in
 * backticks — `initialize`, `s > n/2`, `clientDataJSON`. Rendering them raw
 * would print the backticks, and running a markdown parser over one line of
 * text would be overkill. This splits on code spans and nothing else.
 */
export function CodeText({ children }: { children: string }) {
  const parts = children.split(/(`[^`]+`)/g);

  return (
    <>
      {parts.map((part, i) => {
        if (part.length > 2 && part.startsWith('`') && part.endsWith('`')) {
          return (
            <code
              key={i}
              className="ir-mono rounded border border-line bg-raise px-1 py-px text-[0.88em]"
            >
              {part.slice(1, -1)}
            </code>
          );
        }
        return <Fragment key={i}>{part}</Fragment>;
      })}
    </>
  );
}
