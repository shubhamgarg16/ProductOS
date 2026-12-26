"use client";
import { useState } from "react";
import { num, pct } from "@/lib/api";

type Point = { label: string; value: number; note?: string; faded?: boolean };

const nice = (max: number) => {
  if (max <= 0) return 1;
  const p = 10 ** Math.floor(Math.log10(max));
  return ([1, 2, 2.5, 5, 10].find((m) => m * p >= max) ?? 10) * p;
};

function Frame({ title, sub, rows, format, children }: { title: string; sub: string; rows: Point[]; format: (n: number) => string; children: React.ReactNode }) {
  return (
    <figure className="card chart">
      <figcaption><b>{title}</b><span>{sub}</span></figcaption>
      {children}
      <details><summary>Show as table</summary>
        <div className="scroll"><table><tbody>{rows.map((r) => <tr key={r.label}><th scope="row">{r.label}</th><td>{format(r.value)}</td><td>{r.note}</td></tr>)}</tbody></table></div>
      </details>
    </figure>
  );
}

const W = 560, H = 190, L = 44, B = 24, T = 14, R = 48;

export function LineChart({ title, sub, points, format = num }: { title: string; sub: string; points: Point[]; format?: (n: number) => string }) {
  const [at, setAt] = useState<number | null>(null);
  const top = nice(Math.max(...points.map((p) => p.value)));
  const x = (i: number) => L + (i / Math.max(points.length - 1, 1)) * (W - L - R);
  const y = (v: number) => T + (1 - v / top) * (H - T - B);
  const d = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join("");
  const last = points.length - 1, p = at === null ? null : points[at];
  const move = (e: React.PointerEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    setAt(Math.max(0, Math.min(last, Math.round((((e.clientX - box.left) / box.width) * W - L) / (W - L - R) * last))));
  };
  return (
    <Frame title={title} sub={sub} rows={points} format={format}>
      <div className="plot">
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title}. Latest: ${format(points[last].value)}`} onPointerMove={move} onPointerLeave={() => setAt(null)}>
          {[0, 0.5, 1].map((t) => <g key={t}><line className="grid" x1={L} x2={W - R} y1={y(top * t)} y2={y(top * t)} /><text x={L - 6} y={y(top * t) + 4} textAnchor="end">{format(top * t)}</text></g>)}
          <path className="area" d={`${d}L${x(last)},${y(0)}L${x(0)},${y(0)}Z`} /><path className="line" d={d} />
          <text x={L} y={H - 6}>{points[0].label}</text><text x={W - R} y={H - 6} textAnchor="end">{points[last].label}</text>
          <circle className="dot" cx={x(last)} cy={y(points[last].value)} r={4} /><text className="strong" x={x(last) + 8} y={y(points[last].value) + 4}>{format(points[last].value)}</text>
          {p && at !== null && <><line className="cross" x1={x(at)} x2={x(at)} y1={T} y2={H - B} /><circle className="dot" cx={x(at)} cy={y(p.value)} r={5} /></>}
        </svg>
        {p && at !== null && <div className="tip" style={{ left: `${(x(at) / W) * 100}%` }}><b>{format(p.value)}</b> {p.label}{p.note && <span>{p.note}</span>}</div>}
      </div>
    </Frame>
  );
}

export function ColumnChart({ title, sub, points, format = num }: { title: string; sub: string; points: Point[]; format?: (n: number) => string }) {
  const [at, setAt] = useState<number | null>(null);
  const top = nice(Math.max(...points.map((p) => p.value))), band = (W - L - 8) / points.length, w = Math.min(24, band * 0.7);
  const y = (v: number) => T + (1 - v / top) * (H - T - B);
  const every = Math.ceil(points.length / 6), p = at === null ? null : points[at];
  return (
    <Frame title={title} sub={sub} rows={points} format={format}>
      <div className="plot">
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={title} onPointerLeave={() => setAt(null)}>
          {[0, 0.5, 1].map((t) => <g key={t}><line className="grid" x1={L} x2={W - 8} y1={y(top * t)} y2={y(top * t)} /><text x={L - 6} y={y(top * t) + 4} textAnchor="end">{format(top * t)}</text></g>)}
          {points.map((q, i) => {
            const cx = L + band * (i + 0.5), h = y(0) - y(q.value), r = Math.min(4, h);
            return <g key={q.label} onPointerEnter={() => setAt(i)}>
              <rect x={L + band * i} y={T} width={band} height={H - T - B} fill="transparent" />
              <path className={`bar${q.faded ? " faded" : ""}`} d={`M${cx - w / 2},${y(0)}v${-(h - r)}q0,${-r} ${r},${-r}h${w - 2 * r}q${r},0 ${r},${r}v${h - r}z`} />
              {i % every === 0 && <text x={cx} y={H - 6} textAnchor="middle">{q.label}</text>}
            </g>;
          })}
        </svg>
        {p && at !== null && <div className="tip" style={{ left: `${((L + band * (at + 0.5)) / W) * 100}%` }}><b>{format(p.value)}</b> {p.label}{p.note && <span>{p.note}</span>}</div>}
      </div>
    </Frame>
  );
}

export function BarList({ title, sub, points, format = num }: { title: string; sub: string; points: Point[]; format?: (n: number) => string }) {
  const top = Math.max(...points.map((p) => p.value), 1e-9);
  return (
    <Frame title={title} sub={sub} rows={points} format={format}>
      <ul className="bars">{points.map((p) => <li key={p.label} title={p.note}><span>{p.label}</span><i><b style={{ width: `${(p.value / top) * 100}%` }} /></i><em>{format(p.value)}</em></li>)}</ul>
    </Frame>
  );
}

export { pct };
