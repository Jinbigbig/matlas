import Link from 'next/link';
import { crestUrl } from './data';

export function fmt(v: any, sign = false): string {
  if (v === null || v === undefined || v === '') return '—';
  const n = Number(v);
  if (Number.isNaN(n)) return String(v);
  const iv = Math.trunc(n);
  const s = n === iv ? String(iv) : String(n);
  return sign && n > 0 ? '+' + s : s;
}

/** 与旧站 _merge 完全一致：按队名合并多源行、字段互补、按 rank 排序 */
export function merge(groups: Record<string, any[]>): any[] {
  const merged: Record<string, any> = {};
  Object.values(groups || {}).forEach((rows) => (rows || []).forEach((r) => {
    const name = String(r?.name || '').trim();
    if (!name) return;
    const cur = merged[name] || (merged[name] = {});
    for (const k of ['rank', 'p', 'w', 'd', 'l', 'gf', 'ga', 'gd', 'pts']) {
      if (r[k] !== null && r[k] !== undefined && (cur as any)[k] === undefined) (cur as any)[k] = r[k];
    }
    cur.name = name;
  }));
  return Object.values(merged).sort((a: any, b: any) =>
    ((a.rank === null || a.rank === undefined) ? 1 : 0) - ((b.rank === null || b.rank === undefined) ? 1 : 0) ||
    (a.rank ?? 999) - (b.rank ?? 999));
}

export function StandingTable({ group, rows }: { group: string; rows: any[] }) {
  const merged = merge({ [group || '']: rows });
  const n = merged.length;
  return <>
    {group && <h2 className="st-group">{group}</h2>}
    <div className="lg-card"><div style={{ overflowX: 'auto' }}>
      <table className="lg-tbl">
        <thead><tr>{['#', '球队', '场', '胜', '平', '负', '进', '失', '净', '积分'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>
          {merged.map((r, idx) => {
            const rank = idx + 1;
            let barColor = '';
            if (rank <= 4) barColor = '#2563eb';
            else if (rank === 5) barColor = '#f59e0b';
            else if (rank > n - 3) barColor = '#dd3636';
            let gd = r.gd;
            if ((gd === null || gd === undefined) && r.gf != null && r.ga != null) gd = Number(r.gf) - Number(r.ga);
            const crest = crestUrl(r.name);
            return <tr key={r.name}>
              <td className="c-rk">{barColor ? <i style={{ background: barColor }} /> : null}{rank}</td>
              <td className="c-team"><Link href={`/team/${r.name}`}>{crest ? <img src={crest} alt="" loading="lazy" /> : <span className="lg-ph">{r.name.slice(0, 1)}</span>}{r.name}</Link></td>
              {['p', 'w', 'd', 'l'].map((k) => <td key={k}>{fmt(r[k])}</td>)}
              <td>{fmt(r.gf)}</td><td>{fmt(r.ga)}</td>
              <td className="c-gd">{fmt(gd, true)}</td>
              <td className="c-pts">{fmt(r.pts)}</td>
            </tr>;
          })}
        </tbody>
      </table>
    </div></div>
  </>;
}
