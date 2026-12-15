import fs from 'fs';
import path from 'path';
import Link from 'next/link';
import MatchDetail from '../../../components/MatchDetail';

export const dynamic = 'force-static';

const DATA_DIR = path.resolve(process.cwd(), '../..', 'data');

function readJson(rel: string): any {
  const p = path.join(DATA_DIR, rel);
  if (!fs.existsSync(p)) return null;
  try { return JSON.parse(fs.readFileSync(p, 'utf-8')); } catch { return null; }
}

function findMatch(id: string): { date: string; match: any } | null {
  const daysDir = path.join(DATA_DIR, 'days');
  if (!fs.existsSync(daysDir)) return null;
  const files = fs.readdirSync(daysDir).filter((f) => /^\d{4}-\d{2}-\d{2}\.json$/.test(f)).sort().reverse();
  for (const f of files) {
    const d = JSON.parse(fs.readFileSync(path.join(daysDir, f), 'utf-8'));
    const m = (d.matches || []).find((x: any) => x.match_id === id);
    if (m) return { date: f.slice(0, 10), match: m };
  }
  return null;
}

export function generateStaticParams() {
  const daysDir = path.join(DATA_DIR, 'days');
  if (!fs.existsSync(daysDir)) return [];
  const params: { id: string }[] = [];
  for (const f of fs.readdirSync(daysDir).filter((x) => x.endsWith('.json'))) {
    try {
      const d = JSON.parse(fs.readFileSync(path.join(daysDir, f), 'utf-8'));
      for (const m of d.matches || []) params.push({ id: m.match_id });
    } catch {}
  }
  return params;
}

export default function MatchPage({ params }: { params: { id: string } }) {
  const found = findMatch(params.id);
  if (!found) {
    return <div style={{ padding: 40 }}>比赛数据不存在 — <Link href="/">返回</Link></div>;
  }
  // 数据源：FotMob 赛后详情（xG/势头/阵容/事件/统计/场馆/裁判），只读不重算
  const fmAll = readJson('fotmob_details.json') || {};
  const fm = fmAll[params.id] || null;
  // 补齐 crest（从 pipeline 导出的完整映射读，786 队，与旧站 logos.crest_url 同源）
  const crestMap = readJson('next/crest_full.json') || {};
  const lgCrestMap = readJson('league_crest_map.json') || {};
  const match = {
    ...found.match,
    home: { ...found.match.home, crest: crestMap[found.match.home?.name] || '' },
    away: { ...found.match.away, crest: crestMap[found.match.away?.name] || '' },
  };
  const leagueCrest = lgCrestMap[found.match.competition]
    ? `/assets/logo/competitions/${lgCrestMap[found.match.competition]}.png` : '';
  return (
    <>
      <header className="site">
        <div className="wrap">
          <Link className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></Link>
          <nav className="site">
            <Link className="active" href="/">赛事</Link>
            <Link href="/data">数据</Link>
            <Link href="/features">功能</Link>
          </nav>
        </div>
      </header>
      <main className="match-page" style={{ maxWidth: 900, paddingTop: 16 }}>
        <MatchDetail match={match} fm={fm} date={found.date} leagueCrest={leagueCrest} />
      </main>
    </>
  );
}
