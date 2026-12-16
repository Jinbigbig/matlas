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

function buildVenue(detVenue: any, fmVenue: any, weather: any): SidebarVenue | null {
  const v: Record<string, any> = { ...(detVenue || {}) };
  for (const k of ['name', 'city', 'country', 'capacity', 'surface', 'attendance']) {
    if (!v[k] && fmVenue?.[k]) v[k] = fmVenue[k];
  }
  const name = str(v.name);
  const place = [str(v.city), str(v.country)].filter(Boolean).join(' · ');
  if (!name && !place) return null;

  const capacity = str(v.capacity);
  const attendance = str(v.attendance);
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
  const fr = fm?.referee || {};
  const en = str(fr.name) || str(det?.venue?.referee_en);
  const cn = str(extras?.referee?.ref);
  if (!en && !cn) return null;

  const shown = cn || en;
  const code = str(fr.country_code).toUpperCase();
  const country = str(fr.country);
  const flag = flagEmoji(code);
  const img = str(fr.img);
  const avatarHtml = img
    ? `<img src="${img.replace(/"/g, '&quot;')}" alt="" loading="lazy" onerror="this.style.display='none'">`
    : (shown.slice(0, 1) || '裁');

  let sub = [cn, en].filter((x) => x && x !== shown).join(' / ');
  const tail = [flag, country].filter(Boolean).join(' ');
  if (tail) sub += (sub ? ' + ' : '') + tail;

  const nm: Record<string, string> = {
    matches: '场次', yellowCards: '黄牌', redCards: '红牌',
    penalties: '点球', fouls: '犯规',
  };
  const stats = (fr.stats || [])
    .filter((s: any) => ['matches', 'yellowCards', 'redCards', 'penalties', 'fouls'].includes(str(s?.type)) && s?.value !== null && s?.value !== undefined)
    .slice(0, 4)
    .map((s: any) => ({ label: nm[s.type], value: str(s.value) }));

  return { name: shown, sub, avatarHtml, stats };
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
  return { name: str(fm?.league_name) || competition, round, crest, matches: rows };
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
    text: str(it?.text),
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
