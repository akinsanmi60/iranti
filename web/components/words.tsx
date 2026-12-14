import { Fragment } from 'react';

/**
 * Splits a headline into masked word spans so each word rolls up into place,
 * a beat after the one before it. The outer span clips; the inner one pivots
 * on its bottom-left corner. Both indices are passed to CSS as custom
 * properties, which is what staggers the delay — see `.ir-word` in global.css.
 *
 * Screen readers get the plain sentence: the spans carry no semantics, and
 * the words stay in document order with real spaces between them.
 */
export function Words({ lines }: { lines: string[] }) {
  let word = 0;

  return (
    <>
      {lines.map((line, l) => (
        <span key={line} className="block">
          {line.split(' ').map((w, i) => {
            const index = word++;
            return (
              <Fragment key={`${l}-${i}`}>
                {i > 0 ? ' ' : null}
                <span className="ir-word">
                  <span
                    style={{
                      ['--w' as string]: index,
                      ['--l' as string]: l,
                    }}
                  >
                    {w}
                  </span>
                </span>
              </Fragment>
            );
          })}
        </span>
      ))}
    </>
  );
}
