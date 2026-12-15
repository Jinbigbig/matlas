import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { getNextData } from '../../../lib/data';
import { Pct } from '../../../lib/format';

export const dynamic = 'force-static';

export default function NichePage() {
  const rows = getNextData<any[]>('niche', []);
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">小众精选</h1>
      {rows.length === 0 ? <div className="nsp-empty">暂无数据</div> : (
        <div className="tbl-wrap"><table className="an-tbl">
          <thead><tr>{['日期', '编号', '联赛', '对阵', '主胜', '平', '客胜', '冷门概率', '等级', '首选', '首选概率'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                <td className="c-d">{r.day}</td><td className="c-c">{r.code}</td>
                <td className="c-l">{r.league || '—'}</td>
                <td className="c-t"><Link href={`/match/${r.match_id}`}>{r.home} <span className="c-vs">vs</span> {r.away}</Link></td>
                <td><Pct v={r.home_win} /></td><td><Pct v={r.draw} /></td><td><Pct v={r.away_win} /></td>
                <td><Pct v={r.upset} nd={0} cls="up" /></td>
                <td className="c-l">{r.level}</td>
                <td>{r.pick}</td><td><Pct v={r.pick_prob} /></td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
    </LegacyShell>
  );
}
