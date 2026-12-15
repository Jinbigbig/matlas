import fs from 'fs';
import path from 'path';
import Link from 'next/link';

export const dynamic = 'force-static';
const SITE_DIR = path.resolve(process.cwd(), '../..', '_site');

type Row = Record<string, string>;

function loadCsv(): { head: string[]; rows: Row[] } {
  const p = path.join(SITE_DIR, 'data/csv/matches.csv');
  if (!fs.existsSync(p)) return { head: [], rows: [] };
  const lines = fs.readFileSync(p, 'utf-8').trim().split('\n');
  if (!lines.length) return { head: [], rows: [] };
  const head = lines[0].split(',');
  const rows = lines.slice(1).map((line) => {
    const cells = line.split(',');
    const o: Row = {};
    head.forEach((h, i) => (o[h] = cells[i] ?? ''));
    return o;
  });
  return { head, rows };
}

const val = (v: any) => (v === null || v === undefined || v === '' ? '—' : v);

export default function DataPage() {
  const { rows } = loadCsv();
  // 命中率统计（真实结算字段聚合）
  const settled = rows.filter((r) => r['全场比分']);
  const dirHit = settled.filter((r) => r['方向命中'] === '1' || r['方向命中'] === 'True').length;
  const scoreHit = settled.filter((r) => r['比分命中'] === '1' || r['比分命中'] === 'True').length;
  const dirRate = settled.length ? (dirHit / settled.length * 100).toFixed(1) : '—';
  const scoreRate = settled.length ? (scoreHit / settled.length * 100).toFixed(1) : '—';

  return (
    <>
      <header className="site"><div className="wrap">
        <Link className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></Link>
        <nav className="site"><Link href="/">赛事</Link><Link className="active" href="/data">数据</Link><Link href="/features">功能</Link></nav>
      </div></header>
      <main className="match-page" style={{ paddingTop: 16 }}>
        <div className="md-card" style={{ marginBottom: 12 }}>
          <h4>全站命中率（真实赛果结算，只读不重算）</h4>
          <div className="md-kv"><span>已结算场次</span><b>{settled.length}</b></div>
          <div className="md-kv"><span>方向命中率</span><b>{dirRate}% ({dirHit})</b></div>
          <div className="md-kv"><span>比分命中率</span><b>{scoreRate}% ({scoreHit})</b></div>
          <div style={{ color: '#9f9f9f', fontSize: 11, marginTop: 8 }}>数据来源：data/csv/matches.csv，由 Python 侧结算后写入</div>
        </div>
        <div className="md-card">
          <h4>全部比赛（{rows.length} 场）</h4>
          <div style={{ overflowX: 'auto', maxHeight: 600, overflowY: 'auto' }}>
            <table className="lg6-table">
              <thead><tr><th>日期</th><th>编号</th><th>联赛</th><th>主队</th><th>客队</th><th>首选</th><th>比分</th><th>方向</th></tr></thead>
              <tbody>
                {rows.slice().reverse().map((r, i) => (
                  <tr key={i}>
                    <td>{val(r['日期'])}</td><td>{val(r['编号'])}</td><td>{val(r['联赛'])}</td>
                    <td>{val(r['主队'])}</td><td>{val(r['客队'])}</td>
                    <td>{val(r['首选方向'])}</td><td>{val(r['全场比分'])}</td><td>{val(r['方向命中'])}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </>
  );
}
