'use client';

import Link from 'next/link';
import { useMemo, useState } from 'react';
import { Pct, fnum } from '../../../lib/format';

type KeyDef = [string, string, number, number, number, string, number];

export default function ScreenClient({ rows, keys }: { rows: any[]; keys: KeyDef[] }) {
  const [th, setTh] = useState<Record<string, number>>(() =>
    Object.fromEntries(keys.map(([k, , lo]) => [k, lo])));

  // 与旧站一致：把每行的阈值属性算出来（data-* 同名）
  const enriched = useMemo(() => rows.map((r) => ({
    r,
    d: {
      hw: r.home_win,
      hg: r.home_gf * 10,
      ag: r.away_ga * 10,
      goals: r.goals_expect * 10,
      big: r.over3_rate,
      conv: Math.max(r.home_conv, r.away_conv) * 10,
      upset: r.upset,
    },
  })), [rows]);

  const visible = enriched.filter(({ d }) => keys.every(([k]) => (d[k as keyof typeof d] || 0) >= (th[k] || 0)));

  const change = (k: string, v: number) => setTh((s) => ({ ...s, [k]: v }));

  return (
    <>
      <div className="scr-panel">
        {keys.map(([k, name, lo, hi, st, unit, scale]) => (
          <label className="scr-f" key={k}>
            <span className="scr-fl">{name}</span>
            <input type="range" className="scr-r" data-k={k} data-scale={scale}
              min={lo} max={hi} step={st} value={th[k]}
              onChange={(e) => change(k, Number(e.target.value))} />
            <span className="scr-v">
              <span className="pct">{scale > 1 ? (th[k] / scale).toFixed(1) : th[k]}</span>{unit}
            </span>
          </label>
        ))}
      </div>
      <p className="scr-sum">匹配 <span className="pct">{visible.length}</span> 场
        <a className="dl-btn" href="/data/csv/matches.csv" download>下载 CSV</a></p>
      <div className="tbl-wrap">
        <table className="an-tbl scr-tbl">
          <thead><tr>
            {['日期', '编号', '联赛', '对阵', '主胜', '客胜', '预期进球', '主均进', '客均进', '主均失', '客均失', '主射门', '客射门', '主转换', '客转换', '大球率', '冷门', '主控球'].map((h) => <th key={h}>{h}</th>)}
          </tr></thead>
          <tbody>
            {visible.map(({ r }, i) => (
              <tr key={i}>
                <td className="c-d">{r.day}</td>
                <td className="c-c">{r.code}</td>
                <td className="c-l">{r.league || '—'}</td>
                <td className="c-t"><Link href={`/match/${r.match_id}`}>{r.home} <span className="c-vs">vs</span> {r.away}</Link></td>
                <td><Pct v={r.home_win} /></td><td><Pct v={r.away_win} /></td>
                <td>{fnum(r.goals_expect, 2)}</td>
                <td>{fnum(r.home_gf, 2)}</td><td>{fnum(r.away_gf, 2)}</td>
                <td>{fnum(r.home_ga, 2)}</td><td>{fnum(r.away_ga, 2)}</td>
                <td>{fnum(r.home_shots, 1)}</td><td>{fnum(r.away_shots, 1)}</td>
                <td>{fnum(r.home_conv, 1)}</td><td>{fnum(r.away_conv, 1)}</td>
                <td><Pct v={r.over3_rate} /></td><td><Pct v={r.upset} /></td>
                <td className="c-r"><Pct v={r.home_poss} nd={0} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
