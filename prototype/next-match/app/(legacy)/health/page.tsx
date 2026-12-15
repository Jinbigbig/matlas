import LegacyShell from '../../../components/LegacyShell';
import { getNextData } from '../../../lib/data';

export const dynamic = 'force-static';

function StatusCell({ status }: { status: string }) {
  const cls = status === '正常' ? 'hs-ok' : status === '偏旧' ? 'hs-warn' : 'hs-bad';
  return <span className={cls}>{status}</span>;
}

export default function HealthPage() {
  const data = getNextData<any>('health', { rows: [], days: 0, total: 0, done: 0 });
  const okCount = (data.rows || []).filter((r: any) => r.status === '正常').length;
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">数据健康</h1>
      <div className="stats-grid">
        <div className="stat-card"><div className="stat-num">{data.days}</div><div className="stat-lbl">交易日</div></div>
        <div className="stat-card"><div className="stat-num">{data.total}</div><div className="stat-lbl">比赛总数</div></div>
        <div className="stat-card"><div className="stat-num">{data.done}</div><div className="stat-lbl">完赛回填</div></div>
        <div className="stat-card"><div className="stat-num">{okCount}/{data.rows?.length || 0}</div><div className="stat-lbl">数据源正常</div></div>
      </div>
      <section className="ins-sec"><h2>数据源</h2>
        <div className="tbl-wrap"><table className="history-table">
          <thead><tr>{['数据源', '文件', '规模', '更新', '状态'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>
            {(data.rows || []).map((r: any, i: number) => <tr key={i}>
              <td>{r.label}</td><td>{r.file}</td><td>{r.detail}</td><td>{r.mtime || '—'}</td>
              <td><StatusCell status={r.status} /></td>
            </tr>)}
          </tbody>
        </table></div>
      </section>
    </LegacyShell>
  );
}
