import fs from 'fs';
import path from 'path';
import LeaguePage from '../../../components/LeaguePage';

export const dynamic = 'force-static';
const DATA_DIR = path.resolve(process.cwd(), '../..', 'data');

function loadLeagues(): Record<string, any> {
  const p = path.join(DATA_DIR, 'fotmob_leagues.json');
  if (!fs.existsSync(p)) return {};
  try { return JSON.parse(fs.readFileSync(p, 'utf-8')); } catch { return {}; }
}

export function generateStaticParams() {
  return Object.keys(loadLeagues()).map((name) => ({ name }));
}

export default function LeagueRoute({ params }: { params: { name: string } }) {
  const leagues = loadLeagues();
  // Next.js 静态路由可能传入 URL 编码的中文名，先解码
  let name = params.name;
  try { name = decodeURIComponent(params.name); } catch {}
  const league = leagues[name] || leagues[params.name];
  if (!league) {
    return <div style={{ padding: 40 }}>联赛数据不存在 —</div>;
  }
  return <LeaguePage league={league} name={name} />;
}
