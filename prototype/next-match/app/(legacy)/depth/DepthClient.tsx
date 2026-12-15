'use client';

import Link from 'next/link';
import { useState } from 'react';

type Row = { name: string; league: string; power: number; settled: number; matches: number; gf_avg: number; ga_avg: number; vals: number[] };

function Radar({ vals, name, size = 88 }: { vals: number[]; name: string; size?: number }) {
  const n = vals.length;
  if (n < 3) return null;
  const cx = size / 2, cy = size / 2, r = size / 2 - 6, color = '#2563eb', LINE = '#e5e7eb';
  const pt = (i: number, ratio: number) => {
    const ang = -Math.PI / 2 + 2 * Math.PI * i / n;
    return [cx + r * ratio * Math.cos(ang), cy + r * ratio * Math.sin(ang)];
  };
  const poly = (ratio: number) => Array.from({ length: n }, (_, i) => pt(i, ratio).map((x) => x.toFixed(1)).join(',')).join(' ');
  const data = vals.map((v, i) => pt(i, Math.max(0.28, Math.min(1, v / 100))).map((x) => x.toFixed(1)).join(',')).join(' ');
  return <svg className="radar radar-sm" viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${name} 六维战力`}>
    <polygon points={poly(1)} fill="none" stroke={LINE} strokeWidth="1" />
    <polygon points={data} fill={color} fillOpacity="0.16" stroke={color} strokeWidth="1.4" />
  </svg>;
}

export default function DepthClient({ rows, zones, axes }: { rows: Row[]; zones: [string, number][]; axes: string[] }) {
  const [lg, setLg] = useState('');
  const visible = lg ? rows.filter((r) => r.league === lg) : rows;
  return (
    <>
      <h1 className="page-h1">深度数据</h1>
      <p className="sub">{rows.length} 支球队 · {zones.length} 项赛事</p>
      <div className="depth-tools">
        <select value={lg} onChange={(e) => setLg(e.target.value)} aria-label="按赛事筛选">
          <option value="">全部赛事</option>
          {zones.map(([z, n]) => <option value={z} key={z}>{z}（{n}）</option>)}
        </select>
        <span className="sub">共 {visible.length} 支球队</span>
      </div>
      <div className="depth-grid">
        {visible.map((b) => {
          const total = b.settled || b.matches;
          return (
            <Link className="dt-card" href={`/team/${b.name}`} key={b.name}>
              <span className="dt-radar"><Radar vals={b.vals} name={b.name} /></span>
              <span className="dt-main">
                <span className="dt-name">{b.name}</span>
                <span className="dt-lg">{b.league}</span>
                <span className="dt-line">进 {(b.gf_avg || 0).toFixed(2)} 失 {(b.ga_avg || 0).toFixed(2)} · {total} 场</span>
              </span>
              <span className="dt-power">{b.power}<small>战力</small></span>
            </Link>
          );
        })}
      </div>
    </>
  );
}
