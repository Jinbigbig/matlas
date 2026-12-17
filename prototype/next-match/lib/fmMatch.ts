import fs from 'fs';
import path from 'path';

/**
 * 阶段 3：单场页 FotMob DOM 组件数据层（只读 data/*.json，不臆造）。
 * 与旧站数据同源：比赛基础信息来自 data/days，明细来自 data/fotmob_details，
 * 近期战绩来自 results_data，未来赛程来自当天 extras.hc_fixture，新闻来自 data/next/news.json。
 * 缺数据的字段返回空数组/null，由组件决定不渲染该卡。
 */

const ROOT = path.resolve(process.cwd(), '../..');
const DATA_DIR = path.join(ROOT, 'data');

export const BASE = process.env.NEXT_BASE
  ? '/' + process.env.NEXT_BASE.replace(/^\/+|\/+$/g, '')
  : '';

const jsonCache = new Map<string, any>();
function readJson(rel: string): any {
  if (jsonCache.has(rel)) return jsonCache.get(rel);
  const p = path.join(DATA_DIR, rel);
  let val: any = null;
  if (fs.existsSync(p)) {
    try { val = JSON.parse(fs.readFileSync(p, 'utf-8')); } catch { val = null; }
  }
  jsonCache.set(rel, val);
  return val;
}

const str = (v: any): string => (v === null || v === undefined ? '' : String(v).trim());

let matchIndexCache: Map<string, any> | null = null;
function matchIndex(): Map<string, any> {
  if (matchIndexCache) return matchIndexCache;
  const index = new Map<string, any>();
  const daysDir = path.join(DATA_DIR, 'days');
  if (fs.existsSync(daysDir)) {
    for (const f of fs.readdirSync(daysDir).filter((x) => /^\d{4}-\d{2}-\d{2}\.json$/.test(x)).sort()) {
      try {
        const d = JSON.parse(fs.readFileSync(path.join(daysDir, f), 'utf-8'));
        for (const m of d.matches || []) if (m?.match_id) index.set(m.match_id, m);
      } catch {}
    }
  }
  matchIndexCache = index;
  return index;
}

/** FotMob 官方联赛英文名（用于 header 联赛行）。 */
const LEAGUE_EN: Record<string, string> = {
  意甲: 'Serie A', 意乙: 'Serie B', 意大利杯: 'Coppa Italia',
  英超: 'Premier League', 英冠: 'Championship', 英联杯: 'EFL Cup', 英锦标赛: 'EFL Trophy', 足总杯: 'FA Cup',
  西甲: 'LaLiga', 西乙: 'LaLiga 2', 国王杯: 'Copa del Rey',
  德甲: 'Bundesliga', 德乙: '2. Bundesliga', 德国杯: 'DFB Pokal',
  法甲: 'Ligue 1', 法乙: 'Ligue 2', 法国杯: 'Coupe de France',
  荷甲: 'Eredivisie', 荷乙: 'Eerste Divisie', 荷兰杯: 'KNVB Cup',
  葡超: 'Primeira Liga', 巴甲: 'Brasileirão', 巴西杯: 'Copa do Brasil', 解放者杯: 'Copa Libertadores',
  日职联: 'J1 League', 日职乙: 'J2 League', 日联赛杯: 'J.League Cup',
  澳超: 'A-League', 挪超: 'Eliteserien', 瑞超: 'Allsvenskan', 美职联: 'MLS',
  沙特联: 'Saudi Pro League', 韩K联: 'K League 1',
  欧冠: 'Champions League', 欧罗巴: 'Europa League', 欧协联: 'Conference League', 欧国联: 'Nations League',
  世界杯: 'World Cup', 国际赛: 'International', 杯赛: 'Cup',
  亚冠精英: 'AFC Champions League Elite', 亚冠乙: 'AFC Champions League Two', 亚运男足: 'Asian Games',
};

function officialCrest(id: any): string {
  const sid = str(id);
  if (!/^\d+$/.test(sid)) return '';
  const rel = `assets/logo/fmteams/${sid}.png`;
  const ok = [path.join(ROOT, rel), path.join(process.cwd(), 'public', rel)].some((p) => fs.existsSync(p));
  return ok ? `${BASE}/${rel}` : '';
}

function crestFor(nameCn: string, fmId?: any): string {
  const official = officialCrest(fmId) || officialCrest((readJson('fotmob_team_ids.json') || {})[nameCn]);
  if (official) return official;
  const map = readJson('next/crest_full.json') || {};
  const file = map[nameCn];
  if (file) return file.includes('/') ? `${BASE}/assets/logo/${file}` : `${BASE}/assets/logo/teams/${file}`;
  return '';
}

function leagueCrest(competition: string): string {
  const rel = (readJson('league_crest_map.json') || {})[competition];
  if (rel) {
    const full = `assets/logo/competitions/${rel}.png`;
    if ([path.join(ROOT, full), path.join(process.cwd(), 'public', full)].some((p) => fs.existsSync(p))) {
      return `${BASE}/${full}`;
    }
  }
  return '';
}

function fmtDateEn(day: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day);
  if (!m) return day;
  const dt = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), 12, 0);
  try {
    return dt.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
  } catch {
    return day;
  }
}

function fmtNumber(n: any): string {
  const v = Number(n);
  return Number.isFinite(v) ? v.toLocaleString('en-US') : '';
}

export type FmPlayer = {
  id: string; name: string; short: string; shirt: string; rating: string;
  seasonRating: string; position: string; subIn: number | null; subOff: number | null;
  country: string; age: number | null; x: number | null; y: number | null;
  img: string;
  goal: boolean; assist: boolean; yellow: boolean; red: boolean;
};

export type FmEventRow = {
  kind: 'card' | 'goal' | 'sub' | 'half' | 'fulltime' | 'added';
  side: 'home' | 'away' | 'center';
  minute: number;
  minuteLabel: string;
  primary: string;
  secondary: string;
  card?: string;
  ownGoal?: boolean;
  score?: [number, number];
  subOn?: string;
  subOff?: string;
};

export type FmInsight = { text: string; color: string; iconCrest: string; iconName: string };

export type FmMatchData = {
  id: string;
  day: string;
  code: string;
  competition: string;
  leagueName: string;
  leagueIcon: string;
  roundText: string;
  dateText: string;
  venue: string;
  city: string;
  capacity: number;
  attendance: number;
  attendancePct: number;
  surface: string;
  weatherTemp: string;
  weatherIcon: string;
  statusText: string;
  finished: boolean;
  scoreText: string;
  home: { name: string; nameCn: string; crest: string; color: string; formation: string; rating: string };
  away: { name: string; nameCn: string; crest: string; color: string; formation: string; rating: string };
  scorers: { home: { name: string; minute: string; own: boolean }[]; away: { name: string; minute: string; own: boolean }[] };
  momentum: { minute: number; value: number }[];
  possession: [number, number];
  topRows: { title: string; stats: [string, string] }[];
  allStats: { title: string; rows: { title: string; stats: [string, string] }[] }[];
  events: FmEventRow[];
  lineup: {
    home: { rating: string; formation: string; starters: FmPlayer[]; subs: FmPlayer[]; coach: string };
    away: { rating: string; formation: string; starters: FmPlayer[]; subs: FmPlayer[]; coach: string };
  } | null;
  referee: { name: string; country: string; img: string } | null;
  insights: FmInsight[];
  review: { title: string; desc: string; img: string; href: string } | null;
  news: { title: string; source: string; time: string; img: string; href: string }[];
  teamForm: { home: TeamFormRow[]; away: TeamFormRow[] } | null;
  nextMatch: { league: string; home: string; away: string; date: string; homeCrest: string; awayCrest: string }[] | null;
  fixtures: { home: string; away: string; score: string; finished: boolean; date: string }[];
  poll: { home: number; draw: number; away: number } | null;
  about: string;
};

export type TeamFormRow = {
  home: string; away: string; score: string; result: 'W' | 'D' | 'L';
  homeCrest: string; awayCrest: string;
};

function lastWord(name: string): string {
  const s = str(name);
  if (!s) return '';
  const parts = s.split(/\s+/);
  return parts[parts.length - 1] || s;
}

function positionFromXY(x: any, y: any): string {
  const nx = Number(x);
  if (!Number.isFinite(nx)) return '';
  if (nx <= 0.14) return 'Goalkeeper';
  if (nx <= 0.31) return 'Defender';
  if (nx <= 0.45) return 'Midfielder';
  return 'Attacker';
}

function normName(s: string): string {
  return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z ]/g, ' ').replace(/\s+/g, ' ').trim();
}
function samePlayer(a: string, b: string): boolean {
  const na = normName(a);
  const nb = normName(b);
  if (!na || !nb) return false;
  if (na === nb) return true;
  const la = na.split(' ').pop() || '';
  const lb = nb.split(' ').pop() || '';
  return la === lb && la.length > 1;
}

function mapPlayers(players: any[], subOffMap: Map<string, number>, rawEvents: any[]): FmPlayer[] {
  return (players || []).map((p) => {
    const name = str(p.name);
    const ratingNum = Number(p.rating);
    const goal = (rawEvents || []).some((e) => str(e.type) === 'Goal' && !e.own_goal && samePlayer(name, str(e.player)));
    const assist = (rawEvents || []).some((e) => str(e.type) === 'Goal' && str(e.assist) !== '' && samePlayer(name, str(e.assist)));
    const yellow = (rawEvents || []).some((e) => str(e.type) === 'Card' && !/red/i.test(str(e.card)) && samePlayer(name, str(e.player)));
    const red = (rawEvents || []).some((e) => str(e.type) === 'Card' && /red/i.test(str(e.card)) && samePlayer(name, str(e.player)));
    return {
      id: str(p.id),
      name,
      short: lastWord(name),
      shirt: str(p.shirt),
      rating: Number.isFinite(ratingNum) ? ratingNum.toFixed(1) : '',
      seasonRating: Number.isFinite(Number(p.season_rating)) ? Number(p.season_rating).toFixed(2) : '',
      position: positionFromXY(p.x, p.y),
      subIn: p.sub_in !== null && p.sub_in !== undefined ? Number(p.sub_in) : null,
      subOff: subOffMap.get(name) ?? null,
      country: str(p.country),
      age: Number.isFinite(Number(p.age)) ? Number(p.age) : null,
      x: p.x !== null && p.x !== undefined && Number.isFinite(Number(p.x)) ? Number(p.x) : null,
      y: p.y !== null && p.y !== undefined && Number.isFinite(Number(p.y)) ? Number(p.y) : null,
      img: /^\d+$/.test(str(p.id)) ? `https://images.fotmob.com/image_resources/playerimages/${str(p.id)}.png` : '',
      goal, assist, yellow, red,
    };
  });
}

/** 中英文队名映射：由 days 中文队名 + match_details 的 ESPN 英文队名配对得出，缺失则回退中文。 */
let enNameCache: Map<string, string> | null = null;
function enNameMap(): Map<string, string> {
  if (enNameCache) return enNameCache;
  const map = new Map<string, string>();
  const md = readJson('match_details.json') || {};
  for (const [id, match] of matchIndex()) {
    const en = md[id]?.espn_teams;
    if (!en || typeof en !== 'object') continue;
    const h = str(match.home?.name);
    const a = str(match.away?.name);
    if (h && str(en.home)) map.set(h, str(en.home));
    if (a && str(en.away)) map.set(a, str(en.away));
  }
  enNameCache = map;
  return map;
}
function enName(cn: string): string {
  return enNameMap().get(cn) || cn;
}

function buildEvents(fm: any, homeColor: string, awayColor: string): { rows: FmEventRow[]; subOff: Map<string, number> } {
  const raw: any[] = fm?.events || [];
  const rows: FmEventRow[] = [];
  const subOff = new Map<string, number>();
  let hs = 0;
  let as = 0;

  // 先按分钟推进比分（数据里 event 带有 new_home/new_away，但半场/末段也按事件顺序兜底）
  for (const e of raw) {
    const minute = Number(e.minute) || 0;
    const side: 'home' | 'away' = e.is_home ? 'home' : 'away';
    const type = str(e.type);
    if (type === 'Goal') {
      const nh = e.new_home !== undefined && e.new_home !== null ? Number(e.new_home) : (e.is_home ? hs + 1 : hs);
      const na = e.new_away !== undefined && e.new_away !== null ? Number(e.new_away) : (!e.is_home ? as + 1 : as);
      hs = nh; as = na;
      const name = str(e.player) || str(e.short);
      const own = !!e.own_goal;
      rows.push({
        kind: 'goal', side, minute, minuteLabel: `${minute}'`,
        primary: `${name} (${nh} - ${na})`,
        secondary: e.assist ? `assist by ${str(e.assist)}` : (own ? 'Own goal' : ''),
        ownGoal: own, score: [nh, na],
      });
    } else if (type === 'Card') {
      rows.push({
        kind: 'card', side, minute, minuteLabel: `${minute}'`,
        primary: str(e.player), secondary: e.card === 'Red' ? 'Red card' : 'Yellow card', card: str(e.card) || 'Yellow',
      });
    } else if (type === 'Substitution') {
      const swap: any[] = e.swap || [];
      const on = swap[0]?.name ? str(swap[0].name) : '';
      const off = swap[1]?.name ? str(swap[1].name) : '';
      if (off) subOff.set(off, minute);
      rows.push({
        kind: 'sub', side, minute, minuteLabel: `${minute}'`,
        primary: on, secondary: off || '',
        subOn: on, subOff: off,
      });
    } else if (type === 'Half') {
      const h = Number(e.home_score) || hs;
      const a = Number(e.away_score) || as;
      hs = h; as = a;
      const isFT = minute >= 90;
      rows.push({
        kind: isFT ? 'fulltime' : 'half', side: 'center', minute, minuteLabel: isFT ? 'FT' : 'HT',
        primary: `${isFT ? 'FT' : 'HT'} ${h} - ${a}`, secondary: '', score: [h, a],
      });
    } else if (type === 'AddedTime') {
      rows.push({ kind: 'half', side: 'center', minute, minuteLabel: `${minute}'`, primary: str(e.text), secondary: '' });
    }
  }
  // 若数据里没有 Half 事件，按 45/90 分钟兜底补 HT/FT
  if (!rows.some((r) => r.kind === 'half' || r.kind === 'fulltime')) {
    const halfEnd = rows.filter((r) => r.minute <= 45);
    const lastHalf = halfEnd[halfEnd.length - 1];
    if (lastHalf?.score) {
      rows.push({ kind: 'half', side: 'center', minute: 45, minuteLabel: 'HT', primary: `HT ${lastHalf.score[0]} - ${lastHalf.score[1]}`, secondary: '', score: lastHalf.score });
    }
    if (fm?.fetched_at && (raw.length || fm?.momentum?.length)) {
      // 有完整数据的已赛比赛才补 FT
      if (rows.some((r) => r.kind === 'goal') || hs + as > 0) {
        rows.push({ kind: 'fulltime', side: 'center', minute: 90, minuteLabel: 'FT', primary: `FT ${hs} - ${as}`, secondary: '', score: [hs, as] });
      }
    }
  }
  void homeColor; void awayColor;
  return { rows, subOff };
}

function buildTeamForm(teamCn: string, featuredEn: string, beforeDay: string): TeamFormRow[] {
  const all = readJson('results_data.json') || {};
  const rows: { date: string; row: TeamFormRow }[] = [];
  for (const [k, v] of Object.entries<any>(all)) {
    const date = k.slice(0, 10);
    if (date >= beforeDay) continue;
    if (v.home !== teamCn && v.away !== teamCn) continue;
    if (str(v.status) !== '2') continue;
    const rawScore = str(v.score || v.fullScore).replace(':', '-');
    const sm = /^(\d+)\s*-\s*(\d+)$/.exec(rawScore);
    if (!sm) continue;
    const sh = Number(sm[1]);
    const sa = Number(sm[2]);
    let result: 'W' | 'D' | 'L' = 'D';
    if (sh !== sa) {
      const homeWon = sh > sa;
      const teamIsHome = v.home === teamCn;
      result = homeWon === teamIsHome ? 'W' : 'L';
    }
    const homeEn = v.home === teamCn ? featuredEn : enName(str(v.home));
    const awayEn = v.away === teamCn ? featuredEn : enName(str(v.away));
    rows.push({
      date,
      row: {
        home: homeEn, away: awayEn, score: `${sh} - ${sa}`, result,
        homeCrest: crestFor(v.home), awayCrest: crestFor(v.away),
      },
    });
  }
  rows.sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
  return rows.slice(0, 5).map((x) => x.row);
}

function buildFixtures(competition: string, day: string): FmMatchData['fixtures'] {
  const daysDir = path.join(DATA_DIR, 'days');
  if (!fs.existsSync(daysDir)) return [];
  const base = new Date(day + 'T12:00:00');
  const lo = new Date(base.getTime() - 4 * 86400000).toISOString().slice(0, 10);
  const hi = new Date(base.getTime() + 1 * 86400000).toISOString().slice(0, 10);
  const out: FmMatchData['fixtures'] = [];
  for (const f of fs.readdirSync(daysDir).filter((x) => /^\d{4}-\d{2}-\d{2}\.json$/.test(x)).sort()) {
    const d = f.slice(0, 10);
    if (d < lo || d > hi) continue;
    try {
      const dayJson = JSON.parse(fs.readFileSync(path.join(daysDir, f), 'utf-8'));
      for (const m of dayJson.matches || []) {
        if (m.competition !== competition) continue;
        const full = str((m.result || {}).full_score).replace('-', ' - ');
        out.push({
          home: enName(str(m.home?.name)), away: enName(str(m.away?.name)),
          score: full, finished: !!m.result, date: d,
        });
      }
    } catch {}
  }
  return out.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
}

function buildNextMatch(extras: any): FmMatchData['nextMatch'] {
  const hc = extras?.hc_fixture;
  if (!hc) return null;
  const cols: FmMatchData['nextMatch'] = [];
  for (const side of ['home', 'guest']) {
    const node = hc[side];
    const row = node?.rows?.[0];
    if (!row) continue;
    const dateTxt = str(row.date).replace(/^(\d{2})-(\d{2})-(\d{2})$/, (_, y, mo, da) => {
      const dt = new Date(2000 + Number(y), Number(mo) - 1, Number(da), 12);
      try { return dt.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }); } catch { return `${y}-${mo}-${da}`; }
    });
    cols.push({
      league: LEAGUE_EN[str(row.league)] || enName(str(row.league)), home: enName(str(row.home)), away: enName(str(row.away)), date: dateTxt,
      homeCrest: crestFor(row.home), awayCrest: crestFor(row.away),
    });
  }
  return cols.length ? cols : null;
}

function parseAbout(data: Omit<FmMatchData, 'about'>): string {
  const parts: string[] = [];
  const venue = [data.venue, data.city].filter(Boolean).join(', ');
  parts.push(`${data.home.name} faces ${data.away.name}${venue ? ` at ${venue}` : ''} on ${data.day}.`);
  if (data.referee?.name) parts.push(`The match is officiated by ${data.referee.name}.`);
  for (const ins of data.insights) {
    let t = ins.text.trim();
    if (!t) continue;
    if (!/[.!?]$/.test(t)) t += '.';
    parts.push(t);
  }
  return parts.join(' ');
}

export function hasFmMatch(id: string): boolean {
  const d = readJson('fotmob_details.json') || {};
  return !!d[id];
}

export function getFmMatchData(id: string): FmMatchData | null {
  const match = matchIndex().get(id);
  const fm = (readJson('fotmob_details.json') || {})[id];
  if (!match || !fm) return null;

  const extras = match.extras || {};
  const homeCn = str(match.home?.name);
  const awayCn = str(match.away?.name);
  const homeEn = str(fm.teams?.home?.name) || homeCn;
  const awayEn = str(fm.teams?.away?.name) || awayCn;
  const homeColor = str(fm.teams?.home?.color) || '#000001';
  const awayColor = str(fm.teams?.away?.color) || '#e10032';
  const competition = str(match.competition);
  const leagueName = LEAGUE_EN[competition] || competition;
  const result = match.result || {};
  const finished = !!result.full_score || !!str(result.settled_at);
  const roundRaw = str(match.round || extras.round || fm.round);
  const roundDigits = roundRaw.replace(/\D/g, '');
  // 数据源无显式轮次时，用积分榜已赛场次推导（已赛=本轮，未赛=下一轮）
  const playedN = Number(match.home?.played);
  const roundFromPlayed = Number.isFinite(playedN) && playedN > 0 ? String(finished ? playedN : playedN + 1) : '';
  const roundText = roundDigits ? `Round ${roundDigits}` : roundFromPlayed ? `Round ${roundFromPlayed}` : '';
  const scoreFromResult = str(result.full_score).replace('-', ' - ');
  const scoreText = scoreFromResult || 'VS';

  const { rows: events, subOff } = buildEvents(fm, homeColor, awayColor);
  // 补时行：ESPN 明细的 End Regular Time 分钟形如 90'+5' → "+5 minutes added"（目标站同款时间线行）
  const md = (readJson('match_details.json') || {})[id];
  const endEv = (md?.events || []).find((e: any) => str(e.type_key) === 'end-regular-time' || /Second Half ends/i.test(str(e.text)));
  const addMatch = /\+\s*(\d+)/.exec(str(endEv?.minute));
  const addedMinutes = addMatch ? Number(addMatch[1]) : 0;
  if (addedMinutes > 0) {
    const ftIdx = events.findIndex((r) => r.kind === 'fulltime');
    const addedRow: FmEventRow = {
      kind: 'added', side: 'center', minute: 90, minuteLabel: '+',
      primary: `+${addedMinutes} minutes added`, secondary: '',
    };
    if (ftIdx >= 0) events.splice(ftIdx, 0, addedRow);
    else events.push(addedRow);
  }

  const scorers = { home: [] as FmMatchData['scorers']['home'], away: [] as FmMatchData['scorers']['away'] };
  for (const e of fm.events || []) {
    if (e.type !== 'Goal') continue;
    const name = str(e.short) || lastWord(str(e.player));
    const own = !!e.own_goal;
    // 乌龙球计入对方（进球受益方）；目标站标题行按受益球队归属
    const benefitHome = own ? !e.is_home : !!e.is_home;
    (benefitHome ? scorers.home : scorers.away).push({ name, minute: `${Number(e.minute)}'`, own });
  }

  // 顶部统计：控球 + 3 行关键数据
  const groups: any[] = fm.all_stats || [];
  const topGroup = groups[0] || { rows: [] };
  const topRowsRaw: any[] = topGroup.rows || [];
  const firstRow = topRowsRaw[0] || { key: 'BallPossesion', stats: [50, 50], title: 'Ball possession' };
  const parsePair = (stats: any): [string, string] => {
    const arr = Array.isArray(stats) ? stats : [0, 0];
    return [str(arr[0] ?? ''), str(arr[1] ?? '')];
  };
  const possessionPair = firstRow.stats || [50, 50];
  const possession: [number, number] = [Number(possessionPair[0]) || 0, Number(possessionPair[1]) || 0];
  const labelMap: Record<string, string> = {
    BallPossesion: 'Ball possession', expected_goals: 'Expected goals (xG)', total_shots: 'Total shots',
    ShotsOnTarget: 'Shots on target', touches_opp_box: 'Touches in opposition box',
  };
  // 目标站 Top stats 固定 3 行：xG / Total shots / Touches in opposition box（缺失时回退相邻行）
  const pickRow = (key: string) => topRowsRaw.find((r) => r.key === key);
  const topRowKeys = ['expected_goals', 'total_shots', 'touches_opp_box'];
  const topRows = topRowKeys.map((key) => pickRow(key) || topRowsRaw[topRowKeys.indexOf(key) + 1]).filter(Boolean).map((r) => {
    const [h, a] = parsePair(r.stats);
    return { title: labelMap[r.key] || str(r.title), stats: [h, a] as [string, string] };
  });
  const allStats = groups.map((g) => ({
    title: str(g.title),
    rows: (g.rows || []).map((r: any) => {
      const [h, a] = parsePair(r.stats);
      return { title: str(r.title), stats: [h, a] as [string, string] };
    }),
  }));

  const lu = fm.lineup;
  const lineup = lu?.home && lu?.away ? {
    home: {
      rating: Number(fm.teams?.home?.rating) ? Number(fm.teams.home.rating).toFixed(1) : '',
      formation: str(lu.home.formation || fm.teams?.home?.formation),
      starters: mapPlayers(lu.home.starters, subOff, fm.events),
      subs: mapPlayers(lu.home.subs, subOff, fm.events),
      coach: str(lu.home.coach?.name),
    },
    away: {
      rating: Number(fm.teams?.away?.rating) ? Number(fm.teams.away.rating).toFixed(1) : '',
      formation: str(lu.away.formation || fm.teams?.away?.formation),
      starters: mapPlayers(lu.away.starters, subOff, fm.events),
      subs: mapPlayers(lu.away.subs, subOff, fm.events),
      coach: str(lu.away.coach?.name),
    },
  } : null;

  const insights: FmInsight[] = (fm.insights || []).map((ins: any) => {
    const color = str(ins.color) || '#222';
    const isHomeColor = color.toLowerCase() === homeColor.toLowerCase();
    const isAwayColor = color.toLowerCase() === awayColor.toLowerCase();
    return {
      text: str(ins.text), color,
      iconCrest: isHomeColor ? crestFor(homeCn, fm.teams?.home?.id) : isAwayColor ? crestFor(awayCn, fm.teams?.away?.id) : '',
      iconName: isHomeColor ? homeEn : isAwayColor ? awayEn : homeEn,
    };
  });

  const newsAll: any[] = readJson('next/news.json') || [];
  const newsHit = newsAll.filter((n) => n.match_id === id);
  const news = newsHit.slice(0, 5).map((n) => ({
    title: str(n.title), source: str(n.source) || 'Matlas', time: str(n.time),
    img: str(n.img), href: `${BASE}/news/${str(n.slug)}`,
  }));
  // 赛后回顾卡：优先用有图新闻（真实内容），无则 null
  const reviewItem = newsHit.find((n) => str(n.img)) || newsHit[0];
  const review = reviewItem ? {
    title: str(reviewItem.title),
    desc: str(reviewItem.content).replace(/\s+/g, ' ').slice(0, 200),
    img: str(reviewItem.img),
    href: `${BASE}/news/${str(reviewItem.slug)}`,
  } : null;

  const venueObj = fm.venue || {};
  const capacity = Number(venueObj.capacity) || 0;
  const attendance = Number(venueObj.attendance) || 0;
  const attendancePct = capacity > 0 && attendance > 0 ? Math.round((attendance / capacity) * 100) : 0;
  const weather = extras.weather || {};
  const temp = weather.t_actual !== undefined ? `${weather.t_actual}°C` : '';

  const homeForm = buildTeamForm(homeCn, homeEn, str(match.day));
  const awayForm = buildTeamForm(awayCn, awayEn, str(match.day));
  const teamForm = homeForm.length || awayForm.length ? { home: homeForm, away: awayForm } : null;

  const pollRaw = {
    home: Number(extras.prob_home), draw: Number(extras.prob_draw), away: Number(extras.prob_away),
  };
  const poll = [pollRaw.home, pollRaw.draw, pollRaw.away].every((v) => Number.isFinite(v))
    ? { home: Math.round(pollRaw.home), draw: Math.round(pollRaw.draw), away: Math.round(pollRaw.away) }
    : null;

  const partial: Omit<FmMatchData, 'about'> = {
    id,
    day: str(match.day),
    code: str(match.code),
    competition,
    leagueName,
    leagueIcon: leagueCrest(competition),
    roundText,
    dateText: fmtDateEn(str(match.day)),
    venue: str(venueObj.name),
    city: [str(venueObj.city), str(venueObj.country)].filter(Boolean).join(', '),
    capacity,
    attendance,
    attendancePct,
    surface: str(venueObj.surface) ? str(venueObj.surface).replace(/^\w/, (c) => c.toUpperCase()) : '',
    weatherTemp: temp,
    weatherIcon: temp ? 'moon' : '',
    statusText: finished ? 'Full time' : 'Not started',
    finished,
    scoreText,
    home: {
      name: homeEn, nameCn: homeCn, crest: crestFor(homeCn, fm.teams?.home?.id),
      color: homeColor, formation: str(fm.teams?.home?.formation), rating: Number(fm.teams?.home?.rating) ? Number(fm.teams.home.rating).toFixed(1) : '',
    },
    away: {
      name: awayEn, nameCn: awayCn, crest: crestFor(awayCn, fm.teams?.away?.id),
      color: awayColor, formation: str(fm.teams?.away?.formation), rating: Number(fm.teams?.away?.rating) ? Number(fm.teams.away.rating).toFixed(1) : '',
    },
    scorers,
    momentum: (fm.momentum || []).map((p: any) => ({ minute: Number(p.minute) || 0, value: Number(p.value) || 0 })),
    possession,
    topRows,
    allStats,
    events,
    lineup,
    referee: fm.referee?.name ? {
      name: str(fm.referee.name), country: str(fm.referee.country), img: str(fm.referee.img),
    } : null,
    insights,
    review,
    news,
    teamForm,
    nextMatch: buildNextMatch(extras),
    fixtures: buildFixtures(competition, str(match.day)),
    poll,
  };
  return { ...partial, about: parseAbout(partial) };
}
