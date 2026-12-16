import fs from 'fs';
import path from 'path';

/**
 * 阶段 2：比赛详情页右栏数据层。
 * 只读 data/*.json，计算口径与 matlas/render/pages.py 的 _fm_match_side 一致：
 * 场馆/裁判来自 FotMob + ESPN 互补，同轮比分来自同日同联赛已赛场次，
 * 解析来自 FotMob insights。不臆造，缺项不渲染对应卡片。
 */

const ROOT = path.resolve(process.cwd(), '../..');
const DATA_DIR = path.join(ROOT, 'data');

export const BASE = process.env.NEXT_BASE
  ? '/' + process.env.NEXT_BASE.replace(/^\/+|\/+$/g, '')
  : '';

export type SidebarVenue = {
  name: string;
  place: string;
  capacity: string;
  attendance: string;
  surface: string;
  weather: string;
  pct: number | null;
};

export type SidebarReferee = {
  name: string;
  sub: string;
  avatarHtml: string;
  stats: { label: string; value: string }[];
};

export type SidebarLeagueMatch = {
  mid: string;
  home: string;
  away: string;
  homeScore: string;
  awayScore: string;
  homeCrest: string;
  awayCrest: string;
};

export type SidebarLeague = {
  name: string;
  round: string;
  crest: string;
  matches: SidebarLeagueMatch[];
};

export type SidebarData = {
  base: string;
  venue: SidebarVenue | null;
  referee: SidebarReferee | null;
  league: SidebarLeague | null;
  insights: { text: string; color: string }[];
};

function readJson(rel: string): any {
  const p = path.join(DATA_DIR, rel);
  if (!fs.existsSync(p)) return null;
  try { return JSON.parse(fs.readFileSync(p, 'utf-8')); } catch { return null; }
}

let matchIndexCache: Map<string, { date: string; match: any }> | null = null;
function matchIndex(): Map<string, { date: string; match: any }> {
  if (matchIndexCache) return matchIndexCache;
  const index = new Map<string, { date: string; match: any }>();
  const daysDir = path.join(DATA_DIR, 'days');
  if (fs.existsSync(daysDir)) {
    for (const f of fs.readdirSync(daysDir).filter((x) => /^\d{4}-\d{2}-\d{2}\.json$/.test(x)).sort()) {
      try {
        const d = JSON.parse(fs.readFileSync(path.join(daysDir, f), 'utf-8'));
        for (const m of d.matches || []) {
          if (m?.match_id) index.set(m.match_id, { date: f.slice(0, 10), match: m });
        }
      } catch {}
    }
  }
  matchIndexCache = index;
  return index;
}

let crestCache: Record<string, string> | null = null;
function crestMap(): Record<string, string> {
  if (!crestCache) crestCache = readJson('next/crest_full.json') || {};
  return crestCache;
}

let leagueCrestCache: Record<string, string> | null = null;
function leagueCrestMap(): Record<string, string> {
  if (!leagueCrestCache) leagueCrestCache = readJson('league_crest_map.json') || {};
  return leagueCrestCache;
}

let fmTeamIdCache: Record<string, string> | null = null;
function fmTeamIdMap(): Record<string, string> {
  if (!fmTeamIdCache) fmTeamIdCache = readJson('fotmob_team_ids.json') || {};
  return fmTeamIdCache;
}

const officialTeamCrest = (name: string): string => {
  const fid = String(fmTeamIdMap()[name] || '').trim();
  if (!/^\d+$/.test(fid)) return '';
  const rel = `assets/logo/fmteams/${fid}.png`;
  const candidates = [path.join(ROOT, rel), path.join(process.cwd(), 'public', rel)];
  return candidates.some((p) => fs.existsSync(p)) ? `${BASE}/${rel}` : '';
};

const teamCrest = (name: string): string => {
  const official = officialTeamCrest(name);
  if (official) return official;
  const file = crestMap()[name];
  if (!file) return '';
  // crest_full 已改为带前缀相对路径（fmteams/ 或 wy_ 文件，无球小策编号）。
  return file.includes('/') ? `${BASE}/assets/logo/${file}` : `${BASE}/assets/logo/teams/${file}`;
};

const competitionCrest = (name: string): string => {
  const rel = leagueCrestMap()[name];
  return rel ? `${BASE}/assets/logo/competitions/${rel}.png` : '';
};

const str = (v: any): string => (v === null || v === undefined ? '' : String(v).trim());

function flagEmoji(code: string): string {
  let out = '';
  for (const ch of code.toUpperCase()) {
    if (/[A-Z]/.test(ch)) out += String.fromCodePoint(0x1F1E6 + ch.charCodeAt(0) - 65);
  }
  return out;
}

// 与 Python pages.py::_insight_cn 同源：按 localizedTextId 模板把 FotMob insight 翻成中文。
function insightCn(it: any): string {
  const pv = (i: number): string => (Array.isArray(it?.values) && it.values.length > i) ? String(it.values[i]) : '—';
  const tpl = str(it?.tpl);
  const tmap: Record<string, string> = {
    insights_goals_team: `近 ${pv(1)} 场打进 ${pv(0)} 球`,
    insights_goalless_team: `近 ${pv(0)} 场未进球`,
    insights_conceded_team: `近 ${pv(1)} 场丢 ${pv(0)} 球`,
    insights_clean_sheets: `近 ${pv(0)} 场零封`,
    h2h_no_draws_v2: `双方近 ${pv(2)} 次交锋没有平局`,
    h2h_no_wins_away: `客队近 ${pv(1)} 次客场未尝胜绩`,
    insights_unbeaten: `近 ${pv(1)} 场保持不败`,
    insights_win_streak: `取得 ${pv(0)} 连胜`,
    insights_losing_streak: `遭遇 ${pv(0)} 连败`,
    insights_scoring_first: `近 ${pv(1)} 场有 ${pv(0)} 场率先破门`,
    insights_most_goals: `近 ${pv(2)} 场场均进球 ${pv(0)}`,
    h2h_undefeated: `近 ${pv(4)} 次交锋保持不败（${pv(3)}胜${pv(2)}平）`,
  };
  if (tmap[tpl]) return tmap[tpl];
  let s = str(it?.text);
  for (const [pat, rep] of [
    [/Have scored (\d+) goals in their last (\d+) matches/i, '近 $2 场打进 $1 球'],
    [/Haven't scored in their last (\d+) matches/i, '近 $1 场未进球'],
    [/Have conceded (\d+) goals in their last (\d+) matches/i, '近 $2 场丢 $1 球'],
    [/Haven't conceded in their last (\d+) matches/i, '近 $1 场零封'],
    [/have not drawn any of their last (\d+) matches against each other/i, '近 $1 次交锋无平局'],
    [/(.+?) is ranked (\d+) in saves per match in the competition \(([\d.]+)\)/i, '$1 场均扑救排名联赛第 $2（$3 次）'],
    [/(.+?) has created the most big chances for (.+?) \((\d+)\)/i, '$1 为$2创造绝佳机会最多（$3 次）'],
  ] as [RegExp, string][]) s = s.replace(pat, rep);
  return s;
}

function buildVenue(detVenue: any, fmVenue: any, weather: any): SidebarVenue | null {
  // 目标站 FotMob 场馆以官方 infoBox（fmVenue）为准，避免 ESPN 简称 "Stade Bonal"。
  const v: Record<string, any> = { ...(detVenue || {}) };
  for (const k of ['name', 'city', 'country', 'capacity', 'surface', 'attendance']) {
    if (fmVenue?.[k]) v[k] = fmVenue[k];
    else if (!v[k] && (detVenue || {})[k]) v[k] = detVenue[k];
  }
  const name = str(fmVenue?.name || v.name);
  const place = [str(fmVenue?.city || v.city), str(fmVenue?.country || v.country)].filter(Boolean).join(', ');
  if (!name && !place) return null;

  const comma = (x: any): string => (x === '' || x === null || x === undefined) ? '' : String(x).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const capacity = comma(fmVenue?.capacity ?? v.capacity);
  const attendance = comma(fmVenue?.attendance ?? v.attendance);
  let pct: number | null = null;
  if (capacity && attendance) {
    const c = Number(capacity), a = Number(attendance);
    if (Number.isFinite(c) && Number.isFinite(a) && c > 0) {
      pct = Math.min(100, Math.max(0, Math.trunc((a / c) * 100)));
    }
  }

  const surfaceRaw = str(v.surface).toLowerCase();
  const surface = ({ grass: '天然草皮', artificial: '人工草皮', hybrid: '混合草皮' } as Record<string, string>)[surfaceRaw]
    || str(v.surface);

  const wxParts: string[] = [];
  if (weather?.t_actual !== null && weather?.t_actual !== undefined) wxParts.push(`${weather.t_actual}℃`);
  if (str(weather?.wx)) wxParts.push(str(weather.wx));
  const weatherText = wxParts.length ? `☁ ${wxParts.join(' / ')}` : '';

  return { name, place, capacity, attendance, surface, weather: weatherText, pct };
}

function buildReferee(fm: any, det: any, extras: any): SidebarReferee | null {
  // 目标站 FotMob 裁判卡只显示官方英文名 + 国旗 + 国家，无中文译名、无执法统计行。
  const fr = fm?.referee || {};
  const en = str(fr.name) || str(det?.venue?.referee_en);
  if (!en) return null;

  const shown = en;
  const code = str(fr.country_code).toUpperCase();
  const country = str(fr.country);
  const flag = flagEmoji(code);
  const img = str(fr.img);
  const avatarHtml = img
    ? `<img src="${img.replace(/"/g, '&quot;')}" alt="" loading="lazy" onerror="this.style.display='none'">`
    : (shown.slice(0, 1) || '裁');

  const sub = [flag, country].filter(Boolean).join(' ');
  return { name: shown, sub, avatarHtml, stats: [] };
}

function buildLeague(match: any, fm: any): SidebarLeague | null {
  const competition = str(match.competition);
  if (!competition) return null;
  const round = str(fm?.round) || str(match.round);
  const crest = competitionCrest(competition);
  const rows: SidebarLeagueMatch[] = [];
  // 优先同轮赛程缓存（fotmob_rounds.json，跨日期的第 N 轮全部场次，真实数据），
  // 与 Python _fm_round_matches 同源；回退同日同联赛（旧口径）。
  const lid = str(fm?.league_id);
  const rounds = readJson('fotmob_rounds.json') || {};
  let roundMatches: any[] = (rounds[lid]?.matches || []).filter(
    (x: any) => str(x?.round) === round && x?.finished
  );
  if (roundMatches.length) {
    for (const x of roundMatches) {
      const score = str(x?.score);
      const parts = score.split('-');
      if (parts.length !== 2) continue;
      const home = str(x?.home_name || x?.home);
      const away = str(x?.away_name || x?.away);
      const hc = str(x?.home_crest || '') || teamCrest(home);
      const ac = str(x?.away_crest || '') || teamCrest(away);
      rows.push({
        mid: str(x?.id),
        home, away,
        homeScore: parts[0].trim(),
        awayScore: parts[1].trim(),
        homeCrest: hc.startsWith('/') ? hc : (hc ? `${BASE}/${hc.replace(/^\/+/, '')}` : ''),
        awayCrest: ac.startsWith('/') ? ac : (ac ? `${BASE}/${ac.replace(/^\/+/, '')}` : ''),
      });
    }
  } else {
    const day = str(match.day);
    const daysDir = path.join(DATA_DIR, 'days');
    let dayMatches: any[] = [];
    if (day && fs.existsSync(path.join(daysDir, `${day}.json`))) {
      try { dayMatches = JSON.parse(fs.readFileSync(path.join(daysDir, `${day}.json`), 'utf-8')).matches || []; } catch {}
    }
    for (const x of dayMatches) {
      if (x?.match_id === match.match_id || str(x?.competition) !== competition) continue;
      const score = str(x?.result?.full_score);
      if (!score) continue;
      const parts = score.split('-');
      if (parts.length !== 2) continue;
      const home = str(x?.home?.name);
      const away = str(x?.away?.name);
      rows.push({
        mid: str(x.match_id), home, away,
        homeScore: parts[0].trim(), awayScore: parts[1].trim(),
        homeCrest: teamCrest(home), awayCrest: teamCrest(away),
      });
      if (rows.length >= 6) break;
    }
  }
  // 与 Python _fm_league_card 一致：无已结束同轮/同联赛场次时整卡不渲染。
  if (!rows.length) return null;
  // 中文站：联赛名用本站中文赛事名（如「法乙」），不显示 FotMob 英文 "Ligue 2"。
  return { name: competition || str(fm?.league_name), round, crest, matches: rows };
}

export function getMatchSidebarData(id: string): SidebarData {
  const empty: SidebarData = { base: BASE, venue: null, referee: null, league: null, insights: [] };
  const found = matchIndex().get(id);
  if (!found) return empty;

  const match = found.match;
  const extras = match.extras || {};
  const fm = (readJson('fotmob_details.json') || {})[id] || {};
  const det = (readJson('match_details.json') || {})[id] || {};

  const insights = (fm.insights || []).slice(0, 6).map((it: any) => ({
    text: insightCn(it),
    color: str(it?.color) || 'var(--blue)',
  })).filter((x: any) => x.text);

  return {
    base: BASE,
    venue: buildVenue(det.venue, fm.venue, extras.weather),
    referee: buildReferee(fm, det, extras),
    league: buildLeague(match, fm),
    insights,
  };
}
