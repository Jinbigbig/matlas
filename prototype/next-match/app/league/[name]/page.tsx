import fs from 'fs';
import path from 'path';
import LeaguePage from '../../../components/LeaguePage';
import LegacyAliasRedirect from '../../../components/LegacyAliasRedirect';
import { BASE } from '../../../lib/data';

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
  // 世界杯与历史别名国际赛统一进入专用世界杯页，/leagues/ 与 /league/ 下的旧地址不再输出重复内容。
  if (name === '世界杯' || name === '国际赛') {
    return <LegacyAliasRedirect target={`${BASE}/worldcup/`} />;
  }
  const league = leagues[name] || leagues[params.name];
  if (!league) {
    return <div style={{ padding: 40 }}>联赛数据不存在 —</div>;
  }
  return <LeaguePage league={league} name={name} />;
}
