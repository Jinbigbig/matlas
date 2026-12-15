import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { getNextData } from '../../../lib/data';
import { Pct, Seq, tagCls } from '../../../lib/format';

export const dynamic = 'force-static';

const ORDER: Record<string, number> = { '共振上行': 0, '共振下行': 1, '强弱分化': 2, '均势': 3 };

export default function TrendsPage() {
  const rows = getNextData<any[]>('trends', [])
    .slice().sort((a, b) => (ORDER[a.tag] ?? 9) - (ORDER[b.tag] ?? 9) || a.day.localeCompare(b.day));
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">趋势共振</h1>
      {rows.length === 0 ? <div className="nsp-empty">暂无数据</div> : (
        <div className="tbl-wrap"><table className="an-tbl">
          <thead><tr>{['日期', '编号', '联赛', '对阵', '主队近5', '主得分率', '客队近5', '客得分率', '判定'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                <td className="c-d">{r.day}</td><td className="c-c">{r.code}</td>
                <td className="c-l">{r.league || '—'}</td>
                <td className="c-t">{r.match_id ? <Link href={`/match/${r.match_id}`}>{r.home} <span className="c-vs">vs</span> {r.away}</Link> : <>{r.home} <span className="c-vs">vs</span> {r.away}</>}</td>
                <td className="c-q"><Seq seq={r.home_seq} /></td><td><Pct v={r.home_mom * 100} nd={0} /></td>
                <td className="c-q"><Seq seq={r.away_seq} /></td><td><Pct v={r.away_mom * 100} nd={0} /></td>
                <td><span className={'tg ' + tagCls(r.tag)}>{r.tag}</span></td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
    </LegacyShell>
  );
}
