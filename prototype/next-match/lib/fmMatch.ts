import fs from 'fs';
import path from 'path';
import { zhGroup, zhStatTitle, zhSurface, posShort, usualPosZh, zhExpectedReturn, zhUnavailableDate } from './fmZh';
import { BASE } from './fmBase';

/**
 * 阶段 3：单场页 FotMob DOM 组件数据层（只读 data/*.json，不臆造）。
 * 与旧站数据同源：比赛基础信息来自 data/days，明细来自 data/fotmob_details，
 * 近期战绩来自 results_data，未来赛程来自当天 extras.hc_fixture，新闻来自 data/next/news.json。
 * 缺数据的字段返回空数组/null，由组件决定不渲染该卡。
 */

const ROOT = path.resolve(process.cwd(), '../..');
const DATA_DIR = path.join(ROOT, 'data');

export { BASE };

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

// 单场页右栏同轮赛程、积分榜、近期战绩等仍以 FotMob 英文队名落盘；
// 显示前统一走 data/fotmob_team_zh.json（163 今日页核对 + MANUAL_EN 既有中英对应），查不到保留原名。
let teamZhCache: Record<string, string> | null = null;
function teamZh(name: string): string {
  const raw = str(name);
  if (!raw) return raw;
  if (!teamZhCache) {
    const rawMap = (readJson('fotmob_team_zh.json') || {}).names || {};
    teamZhCache = {};
    for (const [k, v] of Object.entries<string>(rawMap)) teamZhCache[k.toLowerCase()] = v;
  }
  const hit = teamZhCache[raw.toLowerCase()];
  if (hit) return hit;
  // 结果库部分球队带 FC / Football Club 后缀（如 Adelaide United FC），与 FM 队名表无后缀的键统一。
  const bare = raw.replace(/\s+(?:FC|F\.C\.|Football Club)$/i, '').trim();
  if (bare && bare !== raw) {
    const bareHit = teamZhCache[bare.toLowerCase()];
    if (bareHit) return bareHit;
  }
  return raw;
}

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
      // 带版本参数，避免旧联赛徽标（同名文件）被浏览器长期缓存
      return `${BASE}/${full}?v=20261218a`;
    }
  }
  return '';
}

/** 球员国籍 → 本地国旗 PNG（与旧站 assets/logo/flags 同一套代码，缺图返回空串）。 */
const FLAG_CODES: Record<string, string> = {
  Albania: 'al', Algeria: 'dz', Argentina: 'ar', Australia: 'au', Austria: 'at',
  Belgium: 'be', 'Bosnia and Herzegovina': 'ba', Brazil: 'br', Bulgaria: 'bg',
  Cameroon: 'cm', Canada: 'ca', Chile: 'cl', China: 'cn', 'China PR': 'cn',
  Colombia: 'co', Croatia: 'hr', Czechia: 'cz', 'Czech Republic': 'cz',
  Denmark: 'dk', Ecuador: 'ec', Egypt: 'eg', England: 'gb-eng',
  Finland: 'fi', France: 'fr', Georgia: 'ge', Germany: 'de', Ghana: 'gh',
  Greece: 'gr', Hungary: 'hu', Iceland: 'is', India: 'in', Indonesia: 'id',
  Iran: 'ir', Iraq: 'iq', Ireland: 'ie', 'Republic of Ireland': 'ie',
  Israel: 'il', Italy: 'it', 'Ivory Coast': 'ci', "Côte d'Ivoire": 'ci',
  Jamaica: 'jm', Japan: 'jp', 'Korea Republic': 'kr', 'South Korea': 'kr',
  Kosovo: 'xk', Mexico: 'mx', Morocco: 'ma', Netherlands: 'nl',
  'New Zealand': 'nz', Nigeria: 'ng', 'North Macedonia': 'mk', Norway: 'no',
  Paraguay: 'py', Peru: 'pe', Poland: 'pl', Portugal: 'pt', Qatar: 'qa',
  Romania: 'ro', Russia: 'ru', 'Saudi Arabia': 'sa', Scotland: 'gb-sct',
  Senegal: 'sn', Serbia: 'rs', Singapore: 'sg', Slovakia: 'sk', Slovenia: 'si',
  'South Africa': 'za', Spain: 'es', Sweden: 'se', Switzerland: 'ch',
  Thailand: 'th', 'Trinidad and Tobago': 'tt', Tunisia: 'tn', Turkiye: 'tr',
  'Türkiye': 'tr', USA: 'us', 'United States': 'us', Ukraine: 'ua',
  Uruguay: 'uy', Uzbekistan: 'uz', Venezuela: 've', Vietnam: 'vn', Wales: 'gb-wls',
};
function flagFor(country: string): string {
  const code = FLAG_CODES[country];
  if (!code) return '';
  const rel = `assets/logo/flags/${code}.png`;
  if ([path.join(ROOT, rel), path.join(process.cwd(), 'public', rel)].some((p) => fs.existsSync(p))) {
    return `${BASE}/${rel}`;
  }
  return '';
}

function weekZh(dt: Date): string {
  return ['周日', '周一', '周二', '周三', '周四', '周五', '周六'][dt.getDay()] || '';
}

function fmtDateZh(day: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day);
  if (!m) return day;
  const dt = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), 12, 0);
  return `${Number(m[2])}月${Number(m[3])}日${weekZh(dt)}`;
}

function fmtNextDateZh(y: string, mo: string, da: string): string {
  const yy = 2000 + Number(y);
  const mm = Number(mo);
  const dd = Number(da);
  const dt = new Date(yy, mm - 1, dd, 12);
  return `${mm}月${dd}日${weekZh(dt)}`;
}

function fmtNumber(n: any): string {
  const v = Number(n);
  return Number.isFinite(v) ? v.toLocaleString('en-US') : '';
}

export type FmPlayer = {
  id: string; name: string; short: string; shirt: string; rating: string;
  seasonRating: string; position: string; subIn: number | null; subOff: number | null;
  country: string; countryFlag: string; age: number | null; marketValue: number | null;
  x: number | null; y: number | null;
  img: string;
  goal: boolean; assist: boolean; yellow: boolean; red: boolean;
  /** FotMob 位置短码（GK/CB/LB/RB/LWB/RWB/DM/CM/AM/LM/RM/LW/RW/ST） */
  posCode: string;
  /** usualPlayingPositionId 中文（守门员/后卫/中场球员/前锋），替补席显示 */
  usualPos: string;
  /** 热图 circles（105×68 坐标系，rich.heatmaps），无则空串 */
  heatmap: string;
};

export type FmCoach = { id: string; name: string; img: string; yellow: boolean; red: boolean };

export type FmUnavailable = {
  id: string; name: string; img: string; type: string;
  expectedReturn: string; expectedReturnDate: string;
  /** 目标站副文案：injury → 预计回归时间；suspension → 停赛 / 日期 */
  sub: string;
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

export type FmShot = {
  x: number;
  y: number;
  minute: number;
  player: string;
  playerId: string;
  xg: string;
  xgot: string;
  onTarget: boolean;
  isGoal: boolean;
  isOwnGoal: boolean;
  teamColor: string;
  side: 'home' | 'away';
  situation: string;
  shotType: string;
  /** 射门结果（eventType：Goal/AttemptSaved/Miss/Post/OwnGoal） */
  result: string;
  /** 球门示意坐标（viewBox 0 0 2 0.68，x∈[0,2], y∈[0,0.68]，y 为离门线高度） */
  onGoalShot: { x: number; y: number; zoomRatio: number } | null;
  goalCrossedY: number | null;
  goalCrossedZ: number | null;
};

export type FmPlayerStatRow = { v: number | string | null; total: number | null; hide?: boolean };
export type FmPlayerStatGroup = { title: string; rows: Record<string, FmPlayerStatRow> };
export type FmPlayerStat = {
  id: string;
  name: string;
  shirt: string;
  img: string;
  side: 'home' | 'away';
  groups: FmPlayerStatGroup[];
};

export type FmTableRow = {
  pos: number;
  id: string;
  name: string;
  crest: string;
  played: number;
  wins: number;
  draws: number;
  losses: number;
  gf: number;
  ga: number;
  gd: number;
  pts: number;
};

export type FmH2H = {
  homeWins: number;
  draws: number;
  awayWins: number;
  matches: { date: string; home: string; away: string; score: string; league: string }[];
};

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
  redCards: { home: { name: string; minute: string }[]; away: { name: string; minute: string }[] };
  momentum: { minute: number; value: number }[];
  possession: [number, number];
  topRows: { title: string; rawTitle: string; stats: [string, string] }[];
  allStats: { title: string; rawTitle: string; rows: { title: string; rawTitle: string; stats: [string, string] }[] }[];
  shots: FmShot[];
  /** 按球员 id 的射门明细（来自 matchDetails shotmap，弹层射门地图/球门示意用） */
  shotsByPlayer: Record<string, FmShot[]>;
  /** 热图 SVG 模板（含 {{circles__placeholder}}），来自 heatmap 接口 */
  heatmapTemplate: string;
  playerStats: FmPlayerStat[];
  events: FmEventRow[];
  lineup: {
    home: { rating: string; formation: string; starters: FmPlayer[]; subs: FmPlayer[]; coach: FmCoach; unavailable: FmUnavailable[] };
    away: { rating: string; formation: string; starters: FmPlayer[]; subs: FmPlayer[]; coach: FmCoach; unavailable: FmUnavailable[] };
  } | null;
  referee: { id: string; name: string; country: string; img: string; flag: string } | null;
  insights: FmInsight[];
  review: { title: string; desc: string; img: string; href: string } | null;
  news: { title: string; source: string; time: string; img: string; href: string }[];
  teamForm: { home: TeamFormRow[]; away: TeamFormRow[] } | null;
  nextMatch: { league: string; home: string; away: string; date: string; homeCrest: string; awayCrest: string }[] | null;
  fixtures: { home: string; away: string; score: string; finished: boolean; date: string; homeCrest: string; awayCrest: string; current?: boolean }[];
  leagueTable: FmTableRow[] | null;
  h2h: FmH2H | null;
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
  if (nx <= 0.14) return '守门员';
  if (nx <= 0.31) return '后卫';
  if (nx <= 0.45) return '中场球员';
  return '前锋';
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

function mapPlayers(
  players: any[], subOffMap: Map<string, number>, rawEvents: any[],
  richSide?: { players?: Record<string, any>; heatmaps?: Record<string, string> },
): FmPlayer[] {
  return (players || []).map((p) => {
    const name = str(p.name);
    const pid = str(p.id);
    // null / '' 是官方未给评分（日职乙、日联赛杯等覆盖范围本就没有），不能 Number(null)=0 伪造成0.0分。
    const ratingNum = p.rating !== null && p.rating !== undefined && p.rating !== '' ? Number(p.rating) : NaN;
    const seasonNum = p.season_rating !== null && p.season_rating !== undefined && p.season_rating !== '' ? Number(p.season_rating) : NaN;
    const goal = (rawEvents || []).some((e) => str(e.type) === 'Goal' && !e.own_goal && samePlayer(name, str(e.player)));
    const assist = (rawEvents || []).some((e) => str(e.type) === 'Goal' && str(e.assist) !== '' && samePlayer(name, str(e.assist)));
    const yellow = (rawEvents || []).some((e) => str(e.type) === 'Card' && !/red/i.test(str(e.card)) && samePlayer(name, str(e.player)));
    const red = (rawEvents || []).some((e) => str(e.type) === 'Card' && /red/i.test(str(e.card)) && samePlayer(name, str(e.player)));
    const richP = richSide?.players?.[pid];
    return {
      id: pid,
      name,
      short: lastWord(name),
      shirt: str(p.shirt),
      rating: Number.isFinite(ratingNum) && ratingNum > 0 ? ratingNum.toFixed(1) : '',
      seasonRating: Number.isFinite(seasonNum) && seasonNum > 0 ? seasonNum.toFixed(2) : '',
      position: positionFromXY(p.x, p.y),
      subIn: p.sub_in !== null && p.sub_in !== undefined ? Number(p.sub_in) : null,
      subOff: subOffMap.get(name) ?? null,
      country: str(p.country),
      countryFlag: flagFor(str(p.country)),
      age: Number.isFinite(Number(p.age)) ? Number(p.age) : null,
      marketValue: Number.isFinite(Number(p.market_value)) && Number(p.market_value) > 0 ? Number(p.market_value) : null,
      x: p.x !== null && p.x !== undefined && Number.isFinite(Number(p.x)) ? Number(p.x) : null,
      y: p.y !== null && p.y !== undefined && Number.isFinite(Number(p.y)) ? Number(p.y) : null,
      img: /^\d+$/.test(pid) ? `https://images.fotmob.com/image_resources/playerimages/${pid}.png` : '',
      goal, assist, yellow, red,
      posCode: posShort(richP?.posId),
      usualPos: usualPosZh(richP?.usual),
      heatmap: richSide?.heatmaps?.[pid] || '',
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

/** FotMob 补时事件 minute 可能是 "90 + 9"（数字字段只有 90）；同时给出数值分钟与展示标签。 */
function eventClock(e: any): { minute: number; label: string } {
  const raw = e?.timeStr ?? e?.minute ?? e?.time ?? 0;
  if (typeof raw === 'number') {
    const n = Number.isFinite(raw) ? raw : 0;
    return { minute: n, label: `${n}'` };
  }
  const s = str(raw);
  const plus = /^(\d+)\s*\+\s*(\d+)$/.exec(s);
  if (plus) return { minute: Number(plus[1]), label: `${plus[1]}+${plus[2]}'` };
  const n = Number(s);
  if (s && Number.isFinite(n)) return { minute: n, label: `${n}'` };
  const t = Number(e?.time);
  if (Number.isFinite(t)) return { minute: t, label: `${t}'` };
  return { minute: 0, label: '' };
}

function buildEvents(fm: any, homeColor: string, awayColor: string): { rows: FmEventRow[]; subOff: Map<string, number> } {
  const raw: any[] = fm?.events || [];
  const rows: FmEventRow[] = [];
  const subOff = new Map<string, number>();
  let hs = 0;
  let as = 0;

  // 先按分钟推进比分（数据里 event 带有 new_home/new_away，但半场/末段也按事件顺序兜底）
  for (const e of raw) {
    const clock = eventClock(e);
    const minute = clock.minute;
    const minuteLabel = clock.label;
    const side: 'home' | 'away' = e.is_home ? 'home' : 'away';
    const type = str(e.type);
    if (type === 'Goal') {
      const nh = e.new_home !== undefined && e.new_home !== null ? Number(e.new_home) : (e.is_home ? hs + 1 : hs);
      const na = e.new_away !== undefined && e.new_away !== null ? Number(e.new_away) : (!e.is_home ? as + 1 : as);
      hs = nh; as = na;
      const name = str(e.player) || str(e.short);
      const own = !!e.own_goal;
      rows.push({
        kind: 'goal', side, minute, minuteLabel,
        primary: `${name} (${nh} - ${na})`,
        secondary: e.assist ? `${str(e.assist)}的助攻` : (own ? '乌龙球' : ''),
        ownGoal: own, score: [nh, na],
      });
    } else if (type === 'Card') {
      rows.push({
        kind: 'card', side, minute, minuteLabel,
        primary: str(e.player), secondary: '犯规', card: str(e.card) || 'Yellow',
      });
    } else if (type === 'Substitution') {
      const swap: any[] = e.swap || [];
      const on = swap[0]?.name ? str(swap[0].name) : '';
      const off = swap[1]?.name ? str(swap[1].name) : '';
      if (off) subOff.set(off, minute);
      rows.push({
        kind: 'sub', side, minute, minuteLabel,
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
        primary: `${isFT ? '全场' : '半场'} ${h} - ${a}`, secondary: '', score: [h, a],
      });
    } else if (type === 'AddedTime') {
        rows.push({ kind: 'half', side: 'center', minute, minuteLabel, primary: str(e.text), secondary: '' });
    }
  }
  // 若数据里没有 Half 事件，按 45/90 分钟兜底补 HT/FT
  if (!rows.some((r) => r.kind === 'half' || r.kind === 'fulltime')) {
    const halfEnd = rows.filter((r) => r.minute <= 45);
    const lastHalf = halfEnd[halfEnd.length - 1];
    if (lastHalf?.score) {
      rows.push({ kind: 'half', side: 'center', minute: 45, minuteLabel: 'HT', primary: `半场 ${lastHalf.score[0]} - ${lastHalf.score[1]}`, secondary: '', score: lastHalf.score });
    }
    if (fm?.fetched_at && (raw.length || fm?.momentum?.length)) {
      // 有完整数据的已赛比赛才补 FT
      if (rows.some((r) => r.kind === 'goal') || hs + as > 0) {
        rows.push({ kind: 'fulltime', side: 'center', minute: 90, minuteLabel: 'FT', primary: `全场 ${hs} - ${as}`, secondary: '', score: [hs, as] });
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
        home: teamZh(homeEn), away: teamZh(awayEn), score: `${sh} - ${sa}`, result,
        homeCrest: crestFor(v.home), awayCrest: crestFor(v.away),
      },
    });
  }
  rows.sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
  return rows.slice(0, 5).map((x) => x.row);
}

/**
 * 同轮赛程：优先用 FotMob 联赛整季赛程（data/fotmob_fixtures.json）按本场轮次取同轮全部比赛；
 * 缺该联赛数据时回退 days 同联赛场次（不臆造）。
 */
function buildFixtures(
  competition: string, day: string, homeFmId?: any, awayFmId?: any, homeEn?: string, awayEn?: string,
): FmMatchData['fixtures'] {
  const all = (readJson('fotmob_fixtures.json') || {}).leagues || {};
  const league = all[competition];
  const rows: any[] = league?.matches || [];
  if (rows.length) {
    const hid = str(homeFmId);
    const aid = str(awayFmId);
    // 找本场对应的赛程行：优先主客队 id 匹配（同一天附近），否则按英文队名 + 日期兜底
    let self = rows.find((m) => str(m.home?.id) === hid && str(m.away?.id) === aid && str(m.utc).slice(0, 10) === day);
    if (!self) self = rows.find((m) => str(m.home?.id) === hid && str(m.away?.id) === aid);
    if (!self && homeEn && awayEn) {
      const hn = normName(homeEn);
      const an = normName(awayEn);
      self = rows.find((m) => normName(str(m.home?.name)) === hn && normName(str(m.away?.name)) === an);
    }
    if (self && str(self.round)) {
      const round = str(self.round);
      const out = rows
        .filter((m) => str(m.round) === round)
        .sort((a, b) => str(a.utc).localeCompare(str(b.utc)))
        .map((m) => {
          const score = str(m.score).replace(/\s*-\s*/, ' - ');
          return {
            home: teamZh(str(m.home?.name)),
            away: teamZh(str(m.away?.name)),
            score,
            finished: !!m.finished,
            date: str(m.utc).slice(0, 10),
            homeCrest: officialCrest(m.home?.id),
            awayCrest: officialCrest(m.away?.id),
            current: str(m.id) === str(self.id),
          };
        })
        .sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
      if (out.length) return out;
    }
  }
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
          home: teamZh(enName(str(m.home?.name))), away: teamZh(enName(str(m.away?.name))),
          score: full, finished: !!m.result, date: d,
          homeCrest: crestFor(str(m.home?.name)), awayCrest: crestFor(str(m.away?.name)),
          current: homeEn && awayEn
            ? (normName(enName(str(m.home?.name))) === normName(homeEn) && normName(enName(str(m.away?.name))) === normName(awayEn))
            : false,
        });
      }
    } catch {}
  }
  return out.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
}

function buildLeagueTable(competition: string): FmMatchData['leagueTable'] {
  const all = readJson('fotmob_leagues.json') || {};
  const league = all[competition];
  const rows: any[] = league?.table?.tables?.all || [];
  if (!rows.length) return null;
  return rows.map((r) => {
    const gfga = str(r.gf).split('-');
    return {
      pos: Number(r.pos) || 0,
      id: str(r.id),
      name: teamZh(str(r.name) || str(r.short)),
      crest: officialCrest(r.id),
      played: Number(r.played) || 0,
      wins: Number(r.wins) || 0,
      draws: Number(r.draws) || 0,
      losses: Number(r.losses) || 0,
      gf: Number(gfga[0]) || 0,
      ga: Number(gfga[1]) || 0,
      gd: Number(r.gd) || 0,
      pts: Number(r.pts) || 0,
    };
  });
}

function buildH2H(homeCn: string, awayCn: string, homeEn: string, awayEn: string, beforeDay: string): FmH2H | null {
  const all = readJson('results_data.json') || {};
  const matches: FmH2H['matches'] = [];
  let homeWins = 0;
  let draws = 0;
  let awayWins = 0;
  for (const [k, v] of Object.entries<any>(all)) {
    const date = k.slice(0, 10);
    if (!date || date >= beforeDay) continue;
    if (str(v.status) !== '2') continue;
    const isHome = v.home === homeCn && v.away === awayCn;
    const isAway = v.home === awayCn && v.away === homeCn;
    if (!isHome && !isAway) continue;
    const rawScore = str(v.score || v.fullScore).replace(':', '-');
    const sm = /^(\d+)\s*-\s*(\d+)$/.exec(rawScore);
    if (!sm) continue;
    const sh = Number(sm[1]);
    const sa = Number(sm[2]);
    const homeScore = isHome ? sh : sa;
    const awayScore = isHome ? sa : sh;
    if (homeScore > awayScore) homeWins++;
    else if (homeScore < awayScore) awayWins++;
    else draws++;
    const comp = str(v.league || v.competition);
    matches.push({
      date,
      home: teamZh(isHome ? homeEn : awayEn),
      away: teamZh(isHome ? awayEn : homeEn),
      score: `${isHome ? sh : sa} - ${isHome ? sa : sh}`,
      league: LEAGUE_EN[comp] || enName(comp) || comp,
    });
  }
  if (!matches.length) return null;
  matches.sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
  return { homeWins, draws, awayWins, matches: matches.slice(0, 12) };
}

function buildNextMatch(extras: any): FmMatchData['nextMatch'] {
  const hc = extras?.hc_fixture;
  if (!hc) return null;
  const cols: FmMatchData['nextMatch'] = [];
  for (const side of ['home', 'guest']) {
    const node = hc[side];
    const row = node?.rows?.[0];
    if (!row) continue;
    const dateTxt = str(row.date).replace(/^(\d{2})-(\d{2})-(\d{2})$/, (_, y, mo, da) => fmtNextDateZh(y, mo, da));
    cols.push({
      league: LEAGUE_EN[str(row.league)] || enName(str(row.league)), home: teamZh(enName(str(row.home))), away: teamZh(enName(str(row.away))), date: dateTxt,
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

const fmDetailCache = new Map<string, any | null>();
/** 单场 FotMob 明细（按场次分文件：data/fotmob_details/<match_id>.json）。 */
function readFmDetail(id: string): any | null {
  if (fmDetailCache.has(id)) return fmDetailCache.get(id) ?? null;
  const p = path.join(DATA_DIR, 'fotmob_details', `${id}.json`);
  let val: any = null;
  if (fs.existsSync(p)) {
    try { val = JSON.parse(fs.readFileSync(p, 'utf-8')); } catch { val = null; }
  }
  fmDetailCache.set(id, val);
  return val;
}

export function hasFmMatch(id: string): boolean {
  return !!readFmDetail(id);
}

/** 走 FotMob React 组件树的场次：凡有明细的场次统一走新组件树；
 *  富数据（热图/教练/裁判头像/完整射门坐标）有则显示，无则按缺省隐藏或回退明细。 */
export function getFmMatchIds(): string[] {
  const dir = path.join(DATA_DIR, 'fotmob_details');
  if (!fs.existsSync(dir)) return [];
  const idx = matchIndex();
  return fs.readdirSync(dir)
    .filter((f) => f.endsWith('.json'))
    .map((f) => f.slice(0, -5))
    .filter((id) => idx.has(id))
    .sort();
}

export function getFmMatchData(id: string): FmMatchData | null {
  const match = matchIndex().get(id);
  const fm = readFmDetail(id);
  if (!match || !fm) return null;
  const richAll = readJson('fotmob_rich.json') || {};
  const rich = (richAll.matches || {})[id] || null;
  const heatmapTemplate = str(richAll.heatmapTemplate);

  const extras = match.extras || {};
  const homeCn = str(match.home?.name);
  const awayCn = str(match.away?.name);
  const homeEn = str(fm.teams?.home?.name) || homeCn;
  const awayEn = str(fm.teams?.away?.name) || awayCn;
  const homeColor = str(fm.teams?.home?.color) || '#000001';
  const awayColor = str(fm.teams?.away?.color) || '#e10032';
  const competition = str(match.competition);
  // 页面展示中文联赛名（例如「澳超」），英文映射仅保留给数据里需要英文名的位置
  const leagueName = competition;
  const result = match.result || {};
  // 实时快照先于赛果回写到 days 的情况：以 FotMob 官方 finished/score 兜底，保证赛后阵容、评分与标签页可见。
  const liveEntry = (((readJson('fotmob_live.json') || {}).matches || {}) as Record<string, any>)[str(fm.match_id)] || {};
  const finished = !!result.full_score || !!str(result.settled_at) || !!liveEntry.finished;
  const roundRaw = str(match.round || extras.round || fm.round);
  const roundDigits = roundRaw.replace(/\D/g, '');
  // 数据源无显式轮次时，用积分榜已赛场次推导（已赛=本轮，未赛=下一轮）
  const playedN = Number(match.home?.played);
  const roundFromPlayed = Number.isFinite(playedN) && playedN > 0 ? String(finished ? playedN : playedN + 1) : '';
  const roundText = roundDigits ? `第${roundDigits}轮` : roundFromPlayed ? `第${roundFromPlayed}轮` : '';
  const scoreFromResult = (str(result.full_score) || (finished ? str(liveEntry.score) : '')).replace('-', ' - ');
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
      primary: `+${addedMinutes} 分钟补时`, secondary: '',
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
    const minute = eventClock(e).label || `${Number(e.minute) || 0}'`;
    (benefitHome ? scorers.home : scorers.away).push({ name, minute, own });
  }
  // 当场红牌（含两黄变红）：比分上方与进球摘要下方都要展示；只读官方 Card/Red 事件。
  const redCards = { home: [] as FmMatchData['redCards']['home'], away: [] as FmMatchData['redCards']['away'] };
  for (const e of fm.events || []) {
    if (e.type !== 'Card' || !/red/i.test(str(e.card))) continue;
    const name = str(e.short) || lastWord(str(e.player));
    const minute = eventClock(e).label || `${Number(e.minute) || 0}'`;
    if (name) (e.is_home ? redCards.home : redCards.away).push({ name, minute });
  }
  // FotMob 明细可能是赛前抓的（events 为空）：有 ESPN 赛后详情时补进球时间线
  if (!scorers.home.length && !scorers.away.length) {
    const espnTeams = md?.espn_teams || {};
    const espnHome = str(espnTeams.home);
    const espnAway = str(espnTeams.away);
    for (const e of md?.events || []) {
      const kind = str(e.type_key).toLowerCase();
      if (!(e.scoring || kind === 'goal' || kind === 'own-goal' || kind === 'penalty-goal')) continue;
      const team = str(e.team);
      const side = team && team === espnHome ? 'home' : (team && team === espnAway ? 'away' : '');
      const name = str(e.player);
      if (!side || !name) continue;
      const minute = str(e.minute).replace(/'/g, '');
      (side === 'home' ? scorers.home : scorers.away).push({
        name, minute: minute ? `${minute}'` : '', own: kind === 'own-goal',
      });
    }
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
    const raw = str(r.title) || labelMap[r.key] || '';
    return { title: zhStatTitle(labelMap[r.key] || raw), rawTitle: labelMap[r.key] || raw, stats: [h, a] as [string, string] };
  });
  const allStats = groups.map((g) => ({
    title: zhGroup(str(g.title)),
    rawTitle: str(g.title),
    rows: (g.rows || []).map((r: any) => {
      const [h, a] = parsePair(r.stats);
      const raw = str(r.title);
      return { title: zhStatTitle(raw), rawTitle: raw, stats: [h, a] as [string, string] };
    }),
  }));

  const lu = fm.lineup;
  const richLu = rich?.lineup || null;
  const buildCoach = (sideKey: 'home' | 'away', fallbackName: any): FmCoach => {
    const c = richLu?.[sideKey]?.coach;
    const fc = fm.lineup?.[sideKey]?.coach || {};
    return {
      id: str(fc.id) || str(c?.id),
      name: str(fc.name) || str(c?.name) || str(fallbackName),
      img: str(fc.img) || str(c?.img),
      yellow: !!c?.yellow,
      red: !!c?.red,
    };
  };
  const buildUnavailable = (sideKey: 'home' | 'away'): FmUnavailable[] => {
    const arr: any[] = richLu?.[sideKey]?.unavailable || [];
    return arr.map((u) => {
      const type = str(u.type);
      let sub = '';
      if (type === 'suspension') {
        const dt = zhUnavailableDate(str(u.expectedReturnDate));
        const ret = zhExpectedReturn(str(u.expectedReturn));
        sub = dt ? `停赛 / ${dt}` : (ret ? `停赛 / ${ret}` : '停赛');
      } else {
        sub = zhExpectedReturn(str(u.expectedReturn)) || (type === 'injury' ? '受伤' : '');
      }
      return {
        id: str(u.id), name: str(u.name), img: str(u.img), type,
        expectedReturn: str(u.expectedReturn), expectedReturnDate: str(u.expectedReturnDate), sub,
      };
    }).filter((u) => u.name);
  };
  const richSideFor = (sideKey: 'home' | 'away') => ({
    players: richLu?.[sideKey]?.players || {},
    heatmaps: rich?.heatmaps || {},
  });
  const lineup = lu?.home && lu?.away ? {
    home: {
      rating: Number(fm.teams?.home?.rating) ? Number(fm.teams.home.rating).toFixed(1) : '',
      formation: str(lu.home.formation || fm.teams?.home?.formation),
      starters: mapPlayers(lu.home.starters, subOff, fm.events, richSideFor('home')),
      subs: mapPlayers(lu.home.subs, subOff, fm.events, richSideFor('home')),
      coach: buildCoach('home', lu.home.coach?.name),
      unavailable: buildUnavailable('home'),
    },
    away: {
      rating: Number(fm.teams?.away?.rating) ? Number(fm.teams.away.rating).toFixed(1) : '',
      formation: str(lu.away.formation || fm.teams?.away?.formation),
      starters: mapPlayers(lu.away.starters, subOff, fm.events, richSideFor('away')),
      subs: mapPlayers(lu.away.subs, subOff, fm.events, richSideFor('away')),
      coach: buildCoach('away', lu.away.coach?.name),
      unavailable: buildUnavailable('away'),
    },
  } : null;

  // 射门数据（shot map）：x/y 即目标站 105×68 坐标系；主队按目标站规则镜像 x（105 - x）。
  const homeTeamId = str(fm.teams?.home?.id);
  const homeColorForShot = homeColor;
  const awayColorForShot = awayColor;
  const shots: FmShot[] = (fm.shots || []).map((s: any) => {
    const tid = str(s.team_id);
    const isHome = tid === homeTeamId;
    const xgNum = Number(s.xg);
    const own = !!s.is_own_goal;
    return {
      x: Number(s.x) || 0,
      y: Number(s.y) || 0,
      minute: Number(s.min) || 0,
      player: str(s.player),
      playerId: '',
      xg: Number.isFinite(xgNum) && xgNum > 0 ? xgNum.toFixed(2) : '-',
      xgot: '',
      onTarget: !!s.on_target,
      isGoal: !!s.is_goal,
      isOwnGoal: own,
      // 乌龙球按受益方球队着色（目标站射门地图/球门示意均如此），其余按射门方球队色。
      teamColor: own
        ? (isHome ? awayColorForShot : homeColorForShot)
        : (str(s.team_color) || (isHome ? homeColorForShot : awayColorForShot)),
      side: isHome ? 'home' : 'away',
      situation: str(s.situation),
      shotType: '',
      result: own ? 'OwnGoal' : (s.is_goal ? 'Goal' : (s.on_target ? 'AttemptSaved' : 'Miss')),
      onGoalShot: null,
      goalCrossedY: null,
      goalCrossedZ: null,
    };
  });

  // 按球员的完整射门明细（rich.shotmap）：弹层射门地图/球门示意/射门信息使用
  const shotsByPlayer: Record<string, FmShot[]> = {};
  const richShots: any[] = rich?.shotmap || [];
  for (const s of richShots) {
    const pid = str(s.playerId);
    if (!pid) continue;
    const tid = str(s.teamId);
    const isHome = tid === homeTeamId;
    const own = !!s.isOwnGoal;
    const xgNum = Number(s.expectedGoals);
    const xgotNum = Number(s.expectedGoalsOnTarget);
    const ogs = s.onGoalShot && typeof s.onGoalShot === 'object'
      ? { x: Number(s.onGoalShot.x) || 0, y: Number(s.onGoalShot.y) || 0, zoomRatio: Number(s.onGoalShot.zoomRatio) || 0 }
      : null;
    const col = own
      ? (isHome ? awayColorForShot : homeColorForShot)
      : (str(s.teamColor) || (isHome ? homeColorForShot : awayColorForShot));
    const shot: FmShot = {
      x: Number(s.x) || 0,
      y: Number(s.y) || 0,
      minute: Number(s.min) || 0,
      player: '',
      playerId: pid,
      xg: Number.isFinite(xgNum) && xgNum > 0 ? xgNum.toFixed(2) : '-',
      xgot: Number.isFinite(xgotNum) && xgotNum > 0 ? xgotNum.toFixed(2) : '-',
      onTarget: !!s.isOnTarget,
      isGoal: str(s.eventType) === 'Goal',
      isOwnGoal: own,
      teamColor: col,
      side: isHome ? 'home' : 'away',
      situation: str(s.situation),
      shotType: str(s.shotType),
      result: own ? 'OwnGoal' : str(s.eventType),
      onGoalShot: ogs,
      goalCrossedY: s.goalCrossedY !== null && s.goalCrossedY !== undefined && Number.isFinite(Number(s.goalCrossedY)) ? Number(s.goalCrossedY) : null,
      goalCrossedZ: s.goalCrossedZ !== null && s.goalCrossedZ !== undefined && Number.isFinite(Number(s.goalCrossedZ)) ? Number(s.goalCrossedZ) : null,
    };
    (shotsByPlayer[pid] ||= []).push(shot);
  }
  for (const arr of Object.values(shotsByPlayer)) arr.sort((a, b) => a.minute - b.minute);

  // 球员统计（player data 表）：优先用 rich.playerStats（含 hideInPopupCard 与 0 值行），缺则回退 details
  const richPS = rich?.playerStats || {};
  const playerStats: FmPlayerStat[] = [];
  if (lu?.home && lu?.away) {
    const sideById = new Map<string, 'home' | 'away'>();
    const nameById = new Map<string, string>();
    const shirtById = new Map<string, string>();
    for (const p of [...(lu.home.starters || []), ...(lu.home.subs || [])]) {
      if (p?.id) { sideById.set(str(p.id), 'home'); nameById.set(str(p.id), str(p.name)); shirtById.set(str(p.id), str(p.shirt)); }
    }
    for (const p of [...(lu.away.starters || []), ...(lu.away.subs || [])]) {
      if (p?.id) { sideById.set(str(p.id), 'away'); nameById.set(str(p.id), str(p.name)); shirtById.set(str(p.id), str(p.shirt)); }
    }
    const allPids = new Set<string>([...Object.keys(fm.player_stats || {}), ...Object.keys(richPS)]);
    for (const pid of allPids) {
      const side = sideById.get(pid);
      if (!side) continue;
      const rp = richPS[pid];
      const dp = (fm.player_stats || {})[pid];
      let groups: FmPlayerStatGroup[];
      if (rp?.groups?.length) {
        groups = rp.groups.map((g: any) => ({
          title: str(g.title),
          rows: Object.fromEntries(Object.entries<any>(g.rows || {}).map(([k, r]) => [k, { v: r.v, total: r.total ?? null, hide: !!r.hide }])),
        }));
      } else {
        const dg = (dp?.groups || []).filter((g: any) => g?.rows && Object.keys(g.rows).length);
        groups = dg.map((g: any) => ({ title: str(g.title), rows: g.rows }));
      }
      if (!groups.length) continue;
      playerStats.push({
        id: pid,
        name: str(dp?.name) || str(rp?.name) || nameById.get(pid) || '',
        shirt: str(dp?.shirt) || shirtById.get(pid) || '',
        img: /^\d+$/.test(pid) ? `https://images.fotmob.com/image_resources/playerimages/${pid}.png` : '',
        side,
        groups,
      });
    }
    const ratingOf = (p: FmPlayerStat) => {
      const top = p.groups.find((g) => g.title === 'Top stats');
      const r = Number(top?.rows?.['FotMob rating']?.v);
      return Number.isFinite(r) ? r : -1;
    };
    playerStats.sort((a, b) => ratingOf(b) - ratingOf(a));
  }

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
  const richTemp = rich?.weather !== undefined && rich?.weather !== null ? Number(rich.weather) : null;
  const temp = richTemp !== null && Number.isFinite(richTemp)
    ? `${richTemp}°C`
    : (weather.t_actual !== undefined ? `${weather.t_actual}°C` : '');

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
    dateText: fmtDateZh(str(match.day)),
    venue: str(venueObj.name),
    city: [str(venueObj.city), str(venueObj.country)].filter(Boolean).join(', '),
    capacity,
    attendance,
    attendancePct,
    surface: str(venueObj.surface) ? zhSurface(str(venueObj.surface)) : '',
    weatherTemp: temp,
    weatherIcon: temp ? (/晴/.test(str(weather.wx)) ? 'moon' : 'cloud') : '',
    statusText: finished ? '全场' : '未开始',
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
    redCards,
    momentum: (fm.momentum || []).map((p: any) => ({ minute: Number(p.minute) || 0, value: Number(p.value) || 0 })),
    possession,
    topRows,
    allStats,
    shots,
    shotsByPlayer,
    heatmapTemplate,
    playerStats,
    events,
    lineup,
    referee: fm.referee?.name ? {
      id: str(fm.referee.id) || str(rich?.referee?.id),
      name: str(fm.referee.name),
      country: str(fm.referee.country),
      // fm.referee.img 旧值是 teamlogo/<国家>.png（队徽），只接受真正的裁判本人头像 playerimages/<id>.png
      img: (/playerimages\//.test(str(fm.referee.img)) ? str(fm.referee.img) : '') || str(rich?.referee?.img),
      flag: flagFor(str(fm.referee.country)),
    } : null,
    insights,
    review,
    news,
    teamForm,
    nextMatch: buildNextMatch(extras),
    fixtures: buildFixtures(competition, str(match.day), fm.teams?.home?.id, fm.teams?.away?.id, homeEn, awayEn),
    leagueTable: buildLeagueTable(competition),
    h2h: buildH2H(homeCn, awayCn, homeEn, awayEn, str(match.day)),
    poll,
  };
  return { ...partial, about: parseAbout(partial) };
}
