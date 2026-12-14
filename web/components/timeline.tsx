import {
  VIEW,
  eventsByArea,
  radius,
  staggerIndex,
  timeline,
  xAt,
  years,
} from '@/lib/timeline';

/**
 * The hero chart. Every dot is a real incident from the precedent libraries,
 * placed by its own date and sized by its own loss; the arcs join incidents
 * that repeat a root cause. One incident is drawn as a dashed ring: the only
 * one here that was caught before anyone lost money.
 *
 * It is a server component. The entrance is CSS — the axis and arcs draw
 * themselves with stroke-dashoffset, the dots pop in date order — so this
 * ships no JavaScript at all.
 */
export function Timeline() {
  const labelled = eventsByArea.filter((e) => e.major);
  const rows = placeLabels(labelled.map((e) => ({ ...e, x: xAt(e.year, e.month) })));

  return (
    <svg
      viewBox={`0 0 ${VIEW.w} ${VIEW.h}`}
      className="w-full h-auto select-none"
      role="img"
      aria-label="A timeline of real smart-contract incidents from 2017 to 2026. Each dot is one incident, sized by its loss. Arcs join incidents that share a root cause: Parity to Nomad for an uninitialised implementation, Ronin to UPCX for a key or delegation left live, and Transit to LI.FI for a router holding the approvals."
    >
      {/* recurrence arcs */}
      {timeline.arcs.map((arc, i) => {
        const xa = xAt(arc.from.year, arc.from.month);
        const xb = xAt(arc.to.year, arc.to.month);
        const xm = (xa + xb) / 2;
        const h = arc.height * 0.62;
        return (
          <g key={arc.label} style={{ ['--i' as string]: i }}>
            <path
              className="ir-arc"
              style={{ ['--len' as string]: 1 }}
              pathLength={1}
              d={`M ${xa.toFixed(1)} ${VIEW.base} Q ${xm.toFixed(1)} ${(
                VIEW.base -
                2 * h
              ).toFixed(1)} ${xb.toFixed(1)} ${VIEW.base}`}
              fill="none"
              stroke="var(--color-amber)"
              strokeOpacity={0.5}
              strokeWidth={1.4}
            />
            <text
              className="ir-arc-label"
              x={xm}
              y={VIEW.base - h - 9}
              fill="var(--color-amber)"
              textAnchor="middle"
              fontSize={13.5}
              fontWeight={600}
            >
              {arc.label}
            </text>
          </g>
        );
      })}

      {/* the axis */}
      <line
        className="ir-axis"
        style={{ ['--len' as string]: 1 }}
        pathLength={1}
        x1={VIEW.left}
        y1={VIEW.base}
        x2={VIEW.right}
        y2={VIEW.base}
        stroke="var(--color-line)"
        strokeWidth={1.3}
      />

      {years.map((y, i) => (
        <g key={y} className="ir-tick" style={{ ['--i' as string]: i }}>
          <line
            x1={xAt(y)}
            y1={VIEW.base}
            x2={xAt(y)}
            y2={VIEW.base + 5}
            stroke="var(--color-line)"
            strokeWidth={1.2}
          />
          <text
            x={xAt(y)}
            y={VIEW.base + 100}
            fill="var(--color-faint)"
            textAnchor="middle"
            fontSize={12}
            className="ir-mono"
          >
            {y}
          </text>
        </g>
      ))}

      {/* incidents, big first so the small ones stay visible */}
      {eventsByArea.map((e) => {
        const cx = xAt(e.year, e.month);
        const r = radius(e.lossM);
        const caught = e.label === timeline.caughtFirst;
        if (caught) {
          return (
            <g key={e.label}>
              <circle cx={cx} cy={VIEW.base} r={r} fill="var(--color-ground)" />
              <circle
                className="ir-caught"
                cx={cx}
                cy={VIEW.base}
                r={r}
                fill="none"
                stroke="var(--color-amber)"
                strokeWidth={1.7}
                strokeDasharray="3 2.2"
              />
            </g>
          );
        }
        return (
          <circle
            key={e.label}
            className="ir-dot"
            style={{ ['--i' as string]: staggerIndex(e) }}
            cx={cx}
            cy={VIEW.base}
            r={r}
            fill="var(--color-bone)"
            fillOpacity={0.9}
          />
        );
      })}

      {/* labels for the incidents worth naming */}
      {rows.map(({ e, x, level }) => {
        const caught = e.label === timeline.caughtFirst;
        const y = VIEW.base + 26 + level * 22;
        return (
          <g
            key={`lab-${e.label}`}
            className="ir-tick"
            style={{ ['--i' as string]: staggerIndex(e) + 4 }}
          >
            <line
              x1={x}
              y1={VIEW.base + radius(e.lossM) + 3}
              x2={x}
              y2={y - 10}
              stroke="var(--color-line)"
              strokeWidth={1}
            />
            <text
              x={x}
              y={y}
              fill={caught ? 'var(--color-amber)' : 'var(--color-bone)'}
              textAnchor="middle"
              fontSize={12.5}
              fontWeight={600}
            >
              {caught ? `${e.label} — caught first` : e.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

/** Drop each label on the highest free row, so nothing collides. */
function placeLabels<T extends { label: string; x: number }>(items: T[]) {
  const sorted = [...items].sort((a, b) => a.x - b.x);
  const rowEnds = [-Infinity, -Infinity, -Infinity];
  return sorted.map((e) => {
    const half = e.label.length * 3.9 + 10;
    let level = rowEnds.findIndex((end) => e.x - half > end);
    if (level === -1) level = rowEnds.length - 1;
    rowEnds[level] = e.x + half;
    return { e, x: e.x, level };
  });
}
