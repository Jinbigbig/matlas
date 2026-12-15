import LegacyShell from '../../../components/LegacyShell';
import OddsClient from './OddsClient';
import { getNextData } from '../../../lib/data';
import fs from 'fs';
import path from 'path';

export const dynamic = 'force-static';

export default function OddsPage() {
  // 日期来自赔率快照 data/odds/*.json（与旧站 _odds_payload 同源），不是 days
  const oddsDir = path.resolve(process.cwd(), '../..', '_site/data/odds');
  const dates = fs.existsSync(oddsDir)
    ? fs.readdirSync(oddsDir).filter((f) => /^\d{4}-\d{2}-\d{2}\.json$/.test(f)).map((f) => f.slice(0, 10)).sort().reverse()
    : [];
  const alerts = getNextData<any>('odds_alerts', { diverges: [], moves: [] });
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">赔率</h1>
      <OddsClient dates={dates} />
      {alerts.diverges?.length > 0 && (
        <section className="ins-sec"><h2>模型与市场分歧</h2>
          <div className="tbl-wrap"><table className="history-table">
            <thead><tr>{['日期', '联赛', '对阵', '模型%', '市场%', '价值方向', '差值', '平均分歧'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
            <tbody>
              {alerts.diverges.map((r: any, i: number) => (
                <tr key={i}>
                  <td>{r.date}</td><td>{r.league}</td><td>{r.pair}</td>
                  <td>{r.model.join('/')}</td><td>{r.market.join('/')}</td>
                  <td>{r.edge_dir}</td>
                  <td><span className={r.edge > 0 ? 'pct up' : 'pct down'}>{r.edge > 0 ? '+' : ''}{r.edge}</span></td>
                  <td><span className="pct">{r.diff.toFixed(1)}%</span></td>
                </tr>
              ))}
            </tbody>
          </table></div>
        </section>
      )}
    </LegacyShell>
  );
}
