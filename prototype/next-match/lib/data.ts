import fs from 'fs';
import path from 'path';

/**
 * 统一数据层：唯一数据契约 = 现有 Python 侧产出的 data/*.json
 * 原则：只读、不重算、不臆造。无数据显示 '—'。
 * 前端所有预测/结算/情报/命中率字段均来自这里，原样呈现。
 */

const DATA_DIR = path.resolve(process.cwd(), '../..', 'data');

/** 站点部署前缀：GH 在 /matlas/ 子路径，CF 在根路径；与 legacy.ts 同源。 */
export const BASE = process.env.NEXT_BASE ? '/' + process.env.NEXT_BASE.replace(/^\/+|\/+$/g, '') : '';

function readJson<T = any>(rel: string, fallback: T): T {
  try {
    const p = path.join(DATA_DIR, rel);
    if (!fs.existsSync(p)) return fallback;
    return JSON.parse(fs.readFileSync(p, 'utf-8')) as T;
  } catch {
    return fallback;
  }
}

// 无真实数据显示 —
export function dash(v: any): string {
  if (v === null || v === undefined || v === '') return '—';
  if (typeof v === 'number' && Number.isNaN(v)) return '—';
  return String(v);
}

export type Match = {
  match_id: string;
  day: string;
  code: string;
  competition: string;
  kickoff: string;
  home: any;
  away: any;
  forecasts: any[];
  confidence: string;
  is_cold_start: boolean;
  extras: any;
  main_pick: string;
  odds: any;
  handicap: any;
  result: any;
  squad: any;
  injuries?: { team: string; player: string }[];
};

export type DayData = { date: string; note: string; matches: Match[] };

/** 所有有数据的日期（升序） */
export function getDates(): string[] {
  const dir = path.join(DATA_DIR, 'days');
  if (!fs.existsSync(dir)) return [];
  return fs
    .readdirSync(dir)
    .filter((f) => /^\d{4}-\d{2}-\d{2}\.json$/.test(f))
    .map((f) => f.slice(0, 10))
    .sort();
}

/** 某一天的完整数据 */
export function getDay(date: string): DayData | null {
  const d = readJson<DayData | null>(`days/${date}.json`, null);
  return d && Array.isArray(d.matches) ? d : null;
}

/** 全部比赛（跨天），按日期升序 */
export function getAllMatches(): { date: string; matches: Match[] }[] {
  return getDates().map((date) => ({
    date,
    matches: getDay(date)?.matches || [],
  }));
}

/** 按 match_id 找比赛（支持 2026-12-14-001 这类站内 id，也支持 FotMob 数字 id） */
export function findMatch(matchId: string): { date: string; match: Match } | null {
  for (const date of getDates().slice().reverse()) {
    const day = getDay(date);
    if (!day) continue;
    const m = day.matches.find(
      (x) => x.match_id === matchId || (x as any).fotmob_id === matchId
    );
    if (m) return { date, match: m };
  }
  return null;
}

/** FotMob 赛后详情（xG/势头/评分/阵容/事件/射门/裁判/场馆） */
export function getFotmobDetail(matchId: string): any | null {
  const one = readJson<Record<string, any> | null>(`fotmob_details/${matchId}.json`, null);
  return one || null;
}

/** 联赛页数据 */
export function getFotmobLeague(name: string): any | null {
  const all = readJson<Record<string, any>>('fotmob_leagues.json', {});
  return all[name] || null;
}

export function getLeagueNames(): string[] {
  const all = readJson<Record<string, any>>('fotmob_leagues.json', {});
  return Object.keys(all).sort();
}

/** 积分榜（真实结构：{fetched_at, source, leagues:{league:{...}}}}） */
export function getStandings(): any {
  const raw = readJson<any>('sporttery_standings.json', {});
  return raw?.leagues || {};
}

/** 赔率数据 */
export function getOdds(): any {
  return readJson('odds_data.json', {});
}

/** 联赛映射（竞彩名→FotMob id 等） */
export function getLeagueMap(): any {
  return readJson('fotmob_map.json', {});
}

/** 搜索索引（现成） */
export function getSearchIndex(): any {
  return readJson('search_index.json', { teams: [], leagues: [], matches: [] });
}

let fmTeamIdCache: Record<string, string> | null = null;
function fmTeamIdMap(): Record<string, string> {
  if (!fmTeamIdCache) fmTeamIdCache = readJson<Record<string, string>>('fotmob_team_ids.json', {});
  return fmTeamIdCache;
}

/** 官方 teamId 对应图片已落盘时返回文件名（构建期只读，不猜图）。 */
function fmTeamCrestFile(name: string): string {
  const fid = String(fmTeamIdMap()[name] || '').trim();
  if (!/^\d+$/.test(fid)) return '';
  const file = `${fid}.png`;
  const roots = [
    path.resolve(process.cwd(), 'public', 'assets', 'logo', 'fmteams', file),
    path.resolve(DATA_DIR, '..', 'assets', 'logo', 'fmteams', file),
  ];
  return roots.some((p) => fs.existsSync(p)) ? file : '';
}

/** 队徽/旗帜 URL（FotMob 官方 teamId 优先，网易红彩补图兜底；无球小策编号） */
export function crestUrl(name: string): string {
  const fm = fmTeamCrestFile(name);
  if (fm) return `${BASE}/assets/logo/fmteams/${fm}`;
  // crest_full 导出的是带前缀的相对路径（fmteams/xxx.png 或 wy_ 文件），网易 crest_map 同理。
  // 值本身已是 assets/logo/ 下的相对路径，直接拼接，不再硬编码 teams/ 球小策目录。
  const full = getNextData<Record<string, string>>('crest_full', {});
  const raw = full[name] || readJson<Record<string, any>>('crest_map.json', {})[name]?.file;
  if (!raw) return '';
  if (raw.includes('/')) return `${BASE}/assets/logo/${raw}`;
  return `${BASE}/assets/logo/teams/${raw}`;
}

export function leagueCrestUrl(name: string): string {
  // 与旧站 logos.LEAGUE_CREST 同源（已导出为 data/league_crest_map.json）
  const map = readJson<Record<string, string>>('league_crest_map.json', {});
  const rel = map[name];
  return rel ? `${BASE}/assets/logo/competitions/${rel}.png` : '';
}

/**
 * 分析页数据桥：读 Python pipeline 导出的 data/next/*.json。
 * 这些值是构建期用同一套 analytics/insights 函数算好后落盘的，
 * 前端只读呈现、不重算——与旧站逐字同源。
 */
export function getNextData<T = any>(name: string, fallback: T): T {
  return readJson<T>(`next/${name}.json`, fallback);
}

/** 新闻聚合（pipeline 导出，正文原样不改写） */
export type NewsItem = {
  slug: string; match_id: string; home: string; away: string;
  competition: string; code: string; kickoff: string;
  title: string; content: string; time: string; source: string;
  area: string; comments: any; img: string; analyse: any;
  related: { title: string; time: string; slug: string }[];
};
export function getNews(): NewsItem[] {
  return getNextData<NewsItem[]>('news', []);
}

/** 世界杯专题数据（ESPN 采集，真实淘汰赛树 + 小组积分） */
export function getWorldCup(): any {
  return readJson<any>('worldcup.json', {});
}
