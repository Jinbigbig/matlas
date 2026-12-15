import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { getNextData } from '../../../lib/data';
import { fnum } from '../../../lib/format';

export const dynamic = 'force-static';

export default function EloPage() {
  const data = getNextData<any>('elo', { rows: {}, difficulty: {} });
  const teams = getNextData<string[]>('all_leagues', []); // 占位，实际用 archive.teams
  const archive = getNextData<any>('archive', { teams: [] });
  const teamSet = new Set<string>((archive.teams || []).map((t: any) => t[0]));
  const rows = Object.values(data.rows || {})
    .filter((r: any) => r.played >= 5)
    .sort((a: any, b: any) => b.rating - a.rating)
    .slice(0, 80) as any[];
  const hi = rows[0]?.rating ?? 0, lo = rows[rows.length - 1]?.rating ?? 0;
  const span = (hi - lo) || 1;
  const diff = Object.values(data.difficulty || {}).sort((a: any, b: any) => b.avg_elo - a.avg_elo).slice(0, 60) as any[];

  return (
    <LegacyShell active="features">
      <h1 className="page-h1">Elo 评级</h1>
      {rows.length === 0 ? <div className="nsp-empty">暂无数据</div> : (
        <>
          <div className="tbl-wrap"><table className="an-tbl">
            <thead><tr>{['#', '球队', '联赛', '评级', '强度', '峰值', '场次'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
            <tbody>
              {rows.map((r, i) => {
                const w = Math.max(2, (r.rating - lo) / span * 100);
                return <tr key={i}>
                  <td>{i + 1}</td>
                  <td className="c-t">{teamSet.has(r.name) ? <Link href={`/team/${r.name}`}>{r.name}</Link> : r.name}</td>
                  <td className="c-l">{r.league || '—'}</td>
                  <td className="c-elo">{fnum(r.rating, 0)}</td>
                  <td className="c-bar"><span className="ebar" style={{ width: `${w.toFixed(1)}%` }} /></td>
                  <td>{fnum(r.peak, 0)}</td><td>{r.played}</td>
                </tr>;
              })}
            </tbody>
          </table></div>
          <section className="ins-sec"><h2>赛程难度</h2>
            <div className="tbl-wrap"><table className="an-tbl">
              <thead><tr>{['球队', '未来场次', '对手均评级', '下一对手', '对手评级', '日期'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
              <tbody>
                {diff.map((d, i) => <tr key={i}>
                  <td className="c-t">{d.name}</td><td>{d.games}</td>
                  <td className="c-elo">{fnum(d.avg_elo, 0)}</td>
                  <td className="c-l">{d.next_opp || '—'}</td><td>{fnum(d.next_elo, 0)}</td>
                  <td className="c-d">{d.next_day || '—'}</td>
                </tr>)}
              </tbody>
            </table></div>
          </section>
        </>
      )}
    </LegacyShell>
  );
}
