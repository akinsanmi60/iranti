import { BOX, arcs, dots, majorLabels } from '@/lib/timeline';

/**
 * The hero chart. Every dot is a real incident from the precedent libraries,
 * placed by its own date and sized by its own loss; the arcs join incidents
 * that repeat a root cause.
 *
 * Only the arcs are SVG. The dots and the labels are positioned elements,
 * which is what lets a dot carry a pixel diameter and a glow that does not
 * scale with the box: the chart stretches horizontally with the panel while a
 * 10px dot stays 10px and the 3px ring that separates overlapping dots stays
 * 3px. Drawn inside one stretched SVG they would smear into ellipses.
 *
 * It is a server component. The entrance is CSS — the arcs draw themselves
 * with stroke-dashoffset, the dots pop in date order — so this ships no
 * JavaScript at all.
 */
export function Timeline() {
  return (
    <div
      className="relative min-w-[760px]"
      style={{ height: BOX.h }}
      role="img"
      aria-label="A timeline of real smart-contract incidents from 2017 to 2026. Each dot is one incident, sized by its loss. Arcs join incidents that share a root cause: Parity to Nomad for an uninitialised implementation, Ronin to UPCX for a key or delegation left live, and Transit to LI.FI for a router holding the approvals."
    >
      {arcs.map((a) => (
        <div key={a.label}>
          {/* preserveAspectRatio="none" stretches the curve across whatever
              width the panel has, and non-scaling-stroke keeps the line 1.5px
              while it does. overflow is visible because an arc's crown rises
              above the box when the panel is narrow. */}
          <svg
            aria-hidden
            viewBox={`0 0 ${BOX.w} ${BOX.h}`}
            preserveAspectRatio="none"
            className="absolute inset-0 h-full w-full overflow-visible"
          >
            <path
              className="ir-draw"
              d={a.d}
              pathLength={1}
              fill="none"
              stroke="rgb(var(--ir-accent-rgb) / 0.85)"
              strokeWidth={1.5}
              vectorEffect="non-scaling-stroke"
              strokeDasharray={1}
              style={{ animationDelay: `${a.delay}ms` }}
            />
          </svg>

          <div
            className="ir-mono ir-line-in absolute -translate-x-1/2 whitespace-nowrap text-[12px] text-ir-accent"
            style={{ left: `${a.mid}%`, top: a.labelTop, animationDelay: `${a.delay}ms` }}
          >
            {a.label}
          </div>
        </div>
      ))}

      {/* The axis. Drawn at the same y the arcs land on, and left unanimated:
          it is the ground the rest arrives onto, so it is there first. */}
      <div
        className="absolute inset-x-0 h-px bg-ir-lt/16"
        style={{ top: BOX.base }}
      />

      {dots.map((d) => (
        <div
          key={d.label}
          title={d.label}
          className="ir-pop absolute rounded-full"
          style={{
            left: `${d.left}%`,
            bottom: d.bottom,
            width: d.size,
            height: d.size,
            // Amber marks the incidents the page goes on to name; the rest sit
            // at 40% of the light ground, present but not competing. Every dot
            // carries a 3px ring in the panel's own colour, which is what keeps
            // the nudged cluster of 2022 reading as separate incidents instead
            // of one blob.
            background: d.major ? 'rgb(var(--ir-accent-rgb))' : 'rgb(var(--ir-lt) / 0.4)',
            boxShadow: d.major
              ? '0 0 22px rgb(var(--ir-accent-rgb) / 0.7), 0 0 0 3px rgb(var(--ir-dk))'
              : '0 0 0 3px rgb(var(--ir-dk))',
            animationDelay: `${d.delay}ms`,
          }}
        />
      ))}

      {majorLabels.map((m) => (
        <div
          key={m.text}
          className="ir-mono absolute -translate-x-1/2 whitespace-nowrap text-[11.5px] text-ir-lt/72"
          style={{ left: `${m.left}%`, top: m.top }}
        >
          {m.text}
        </div>
      ))}
    </div>
  );
}
