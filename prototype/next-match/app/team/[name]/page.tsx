import fs from 'fs';
import path from 'path';
import Link from 'next/link';

export const dynamic = 'force-static';
const DATA_DIR = path.resolve(process.cwd(), '../..', 'data');

function readJson(p: string): any {
  if (!fs.existsSync(p)) return null;
  try { return JSON.parse(fs.readFileSync(p, 'utf-8')); } catch { return null; }
}

const val = (v: any) => (v === null || v === undefined || v === '' ? '—' : v);

function allMatches() {
  const dir = path.join(DATA_DIR, 'days');
  const out: { date: string; match: any }[] = [];
  if (!fs.existsSync(dir)) return out;
  for (const f of fs.readdirSync(dir).filter((x) => /^\d{4}-\d{2}-\d{2}\.json$/.test(x)).sort()) {
    const d = readJson(path.join(dir, f));
    for (const m of d?.matches || []) out.push({ date: f.slice(0, 10), match: m });
  }
  return out;
}

export function generateStaticParams() {
  const names = new Set<string>();
  for (const { match } of allMatches()) {
    if (match.home?.name) names.add(match.home.name);
    if (match.away?.name) names.add(match.away.name);
  }
  return [...names].map((name) => ({ name }));
}

export default function TeamPage({ params }: { params: { name: string } }) {
  let name = params.name;
  try { name = decodeURIComponent(params.name); } catch {}
  const rows = allMatches().filter(
    ({ match }) => match.home?.name === name || match.away?.name === name
  );
  const crestMap = readJson(path.join(DATA_DIR, 'crest_map.json')) || {};
  const crest = crestMap[name]?.file;
  // 战绩统计（从真实赛果聚合，非臆造）
  let w = 0, d = 0, l = 0;
  for (const { match } of rows) {
    const r = match.result;
    if (!r?.full_score) continue;
    const [h, a] = String(r.full_score).split('-').map(Number);
    if (isNaN(h) || isNaN(a)) continue;
    const isHome = match.home?.name === name;
    const gf = isHome ? h : a, ga = isHome ? a : h;
    if (gf > ga) w++; else if (gf < ga) l++; else d++;
  }
  return (
    <>
      <header className="site"><div className="wrap">
        <Link className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></Link>
        <nav className="site"><Link className="active" href="/">赛事</Link><Link href="/data">数据</Link><Link href="/features">功能</Link></nav>
      </div></header>
      <main className="match-page" style={{ paddingTop: 16 }}>
        <div className="md-hero">
          <div className="md-hero-top"><span>球队</span><span>共 {rows.length} 场</span></div>
          <div className="md-hero-score" style={{ gridTemplateColumns: 'auto 1fr' }}>
            {crest ? <img src={`/assets/logo/teams/${crest}`} alt="" style={{ width: 56, height: 56 }} /> : <span style={{ fontSize: 28 }}>◉</span>}
            <div style={{ fontSize: 22, fontWeight: 700 }}>{name}</div>
          </div>
        </div>
        <div className="md-card" style={{ marginBottom: 12 }}>
          <h4>近期战绩（真实赛果聚合）</h4>
          <div className="md-kv"><span>胜 / 平 / 负</span><b>{w} / {d} / {l}</b></div>
          <div className="md-kv"><span>已结赛场次</span><b>{w + d + l}</b></div>
        </div>
        <div className="md-card">
          <h4>全部比赛</h4>
          {rows.length ? [...rows].reverse().map(({ date, match }) => {
            const isHome = match.home?.name === name;
            const opp = isHome ? match.away?.name : match.home?.name;
            return (
              <Link className="md-kv" href={`/match/${match.match_id}`} key={match.match_id} style={{ textDecoration: 'none', color: 'inherit' }}>
                <span>{date} {isHome ? '主' : '客'} vs {val(opp)}</span>
                <b>{val(match.result?.full_score)}</b>
              </Link>
            );
          }) : <div className="md-empty">—</div>}
        </div>
      </main>
    </>
  );
}
