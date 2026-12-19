import fs from 'fs';
import path from 'path';

/**
 * 联赛页构建期数据：近 5 场战绩、下一场对手、赛程轮次（全部来自 data/fotmob_fixtures.json）。
 * 只读真实赛程，不臆造。
 */
const DATA_DIR = path.resolve(process.cwd(), '../..', 'data');

function readJson<T>(rel: string, fb: T): T {
  try {
    const p = path.join(DATA_DIR, rel);
    if (!fs.existsSync(p)) return fb;
    return JSON.parse(fs.readFileSync(p, 'utf-8')) as T;
  } catch {
    return fb;
  }
}

export type Fixture = {
  round?: string; id?: string; utc?: string; finished?: boolean; started?: boolean; score?: string;
  home?: { id?: string; name?: string }; away?: { id?: string; name?: string };
};

export type TeamForm = {
  form: ('W' | 'D' | 'L')[];
  next: { id: string; name: string } | null;
};

export function getLeagueFixtures(leagueName: string): Fixture[] {
  const fx = readJson<any>('fotmob_fixtures.json', {});
  const lg = (fx?.leagues || {})[leagueName];
  return Array.isArray(lg?.matches) ? (lg.matches as Fixture[]) : [];
}

export function teamFormAndNext(matches: Fixture[]): Record<string, TeamForm> {
  const out: Record<string, TeamForm> = {};
  const sorted = [...matches].sort((a, b) => String(a.utc || '').localeCompare(String(b.utc || '')));
  for (const m of sorted) {
    for (const side of ['home', 'away'] as const) {
      const me = m[side];
      const opp = side === 'home' ? m.away : m.home;
      const id = String(me?.id || '');
      if (!id) continue;
      const rec = out[id] || (out[id] = { form: [], next: null });
      if (m.finished && typeof m.score === 'string') {
        const g = m.score.split('-').map((s) => parseInt(s.trim(), 10));
        if (g.length === 2 && !Number.isNaN(g[0]) && !Number.isNaN(g[1])) {
          const mine = side === 'home' ? g[0] : g[1];
          const other = side === 'home' ? g[1] : g[0];
          rec.form.push(mine > other ? 'W' : mine < other ? 'L' : 'D');
        }
      } else if (!rec.next && !m.finished) {
        rec.next = { id: String(opp?.id || ''), name: String(opp?.name || '') };
      }
    }
  }
  for (const k of Object.keys(out)) out[k].form = out[k].form.slice(-5);
  return out;
}

export function getLeagueXi(leagueName: string): { round: string; label: string; players: any[] }[] {
  const all = readJson<Record<string, any[]>>('next/league_xi.json', {});
  return Array.isArray(all?.[leagueName]) ? all[leagueName] : [];
}

export function getLeagueNews(leagueName: string, fallbackAll = false): any[] {
  const all = readJson<any[]>('next/news.json', []);
  if (!Array.isArray(all)) return [];
  const own = all.filter((n) => String(n?.competition || '') === leagueName);
  // 目标站联赛页的 News 入口是通用足球新闻流；本联赛无单独稿件时回退到全站最新新闻，不留空页。
  if (own.length || !fallbackAll) return own.slice(0, 20);
  return all.slice(0, 20);
}

// 仅用于展示：ISO 国家代码 → 英文国家名（与 FotMob 标题行一致）
const COUNTRY_EN: Record<string, string> = {
  ENG: 'England', ESP: 'Spain', ITA: 'Italy', GER: 'Germany', FRA: 'France', NED: 'Netherlands',
  POR: 'Portugal', BRA: 'Brazil', ARG: 'Argentina', USA: 'United States', KSA: 'Saudi Arabia',
  JPN: 'Japan', KOR: 'South Korea', AUS: 'Australia', NOR: 'Norway', SWE: 'Sweden',
  INT: 'International', SCO: 'Scotland', BEL: 'Belgium', TUR: 'Türkiye', GRE: 'Greece',
  MEX: 'Mexico', DEN: 'Denmark', SUI: 'Switzerland', AUT: 'Austria', POL: 'Poland',
  CHN: 'China', QAT: 'Qatar', UAE: 'United Arab Emirates', IRN: 'Iran',
};

export function countryName(code: string): string {
  return COUNTRY_EN[String(code || '').toUpperCase()] || String(code || '');
}

const COUNTRY_ZH: Record<string, string> = {
  ENG: '英格兰', ESP: '西班牙', ITA: '意大利', GER: '德国', FRA: '法国', NED: '荷兰',
  POR: '葡萄牙', BRA: '巴西', ARG: '阿根廷', USA: '美国', KSA: '沙特', JPN: '日本',
  KOR: '韩国', AUS: '澳大利亚', NOR: '挪威', SWE: '瑞典', INT: '国际', SCO: '苏格兰',
  BEL: '比利时', TUR: '土耳其', GRE: '希腊', MEX: '墨西哥', DEN: '丹麦', SUI: '瑞士',
  AUT: '奥地利', POL: '波兰', CHN: '中国', QAT: '卡塔尔', UAE: '阿联酋', IRN: '伊朗',
};

export function countryNameZh(code: string): string {
  const c = String(code || '').toUpperCase();
  return COUNTRY_ZH[c] || countryName(c);
}

export function beijingTime(utc: string | undefined): string {
  if (!utc) return '';
  const d = new Date(utc);
  if (Number.isNaN(d.getTime())) return '';
  const t = new Date(d.getTime() + 8 * 3600 * 1000);
  const mm = String(t.getUTCMonth() + 1).padStart(2, '0');
  const dd = String(t.getUTCDate()).padStart(2, '0');
  const hh = String(t.getUTCHours()).padStart(2, '0');
  const mi = String(t.getUTCMinutes()).padStart(2, '0');
  return `${mm}-${dd} ${hh}:${mi}`;
}

// 球员数据 / 球队数据卡片标题：源数据为英文，展示时统一中文
const STAT_LABEL: Record<string, string> = {
  'Accurate crosses per match': '场均精准传中',
  'Accurate long balls per 90': '每90分钟精准长传',
  'Accurate long balls per match': '场均精准长传',
  'Accurate passes per 90': '每90分钟精准传球',
  'Accurate passes per match': '场均精准传球',
  'Assists': '助攻',
  'Attendance': '场均观众',
  'Average possession': '平均控球率',
  'Big chances': '绝佳机会',
  'Big chances created': '创造绝佳机会',
  'Big chances missed': '错失绝佳机会',
  'Blocks per 90': '每90分钟封堵',
  'Chances created': '创造机会',
  'Clean sheets': '零封',
  'Clearances per 90': '每90分钟解围',
  'Clearances per match': '场均解围',
  'Corners': '角球',
  'Defensive actions per 90': '每90分钟防守动作',
  'Distance per 90': '每90分钟跑动距离',
  'Distance per match': '场均跑动距离',
  'Errors led to shot': '失误导致射门',
  'Expected assist (xA)': '预期助攻 xA',
  'Expected assist (xA) per 90': '每90分钟预期助攻 xA',
  'Expected goals': '预期进球',
  'Expected goals (xG)': '预期进球 xG',
  'Expected goals (xG) per 90': '每90分钟预期进球 xG',
  'Expected goals on target (xGOT)': '射正预期进球 xGOT',
  'FotMob rating': '评分',
  'Fouls committed per 90': '每90分钟犯规',
  'Fouls per match': '场均犯规',
  'Goals + Assists': '进球+助攻',
  'Goals conceded per 90': '每90分钟失球',
  'Goals conceded per match': '场均失球',
  'Goals per 90': '每90分钟进球',
  'Goals per match': '场均进球',
  'Goals prevented': '阻止失球',
  'High claims per 90': '每90分钟高空球摘取',
  'Interceptions per 90': '每90分钟拦截',
  'Interceptions per match': '场均拦截',
  'Line-breaking passes per 90': '每90分钟穿透传球',
  'Minutes played': '出场分钟',
  'Penalties awarded': '判罚点球',
  'Penalties conceded': '送出点球',
  'Penalties won': '获得点球',
  'Penalty saves': '扑出点球',
  'Possession won final 3rd per 90': '每90分钟前场夺回球权',
  'Possession won final 3rd per match': '场均前场夺回球权',
  'Recoveries per 90': '每90分钟夺回球权',
  'Red cards': '红牌',
  'Save percentage': '扑救成功率',
  'Saves per 90': '每90分钟扑救',
  'Saves per match': '场均扑救',
  'Set piece goals': '定位球进球',
  'Set piece goals conceded': '定位球失球',
  'Shots on target per 90': '每90分钟射正',
  'Shots on target per match': '场均射正',
  'Shots per 90': '每90分钟射门',
  'Sprints per 90': '每90分钟冲刺',
  'Squad value': '球队身价',
  'Successful dribbles per 90': '每90分钟成功过人',
  'Sweeper actions per 90': '每90分钟门将出击',
  'Tackles per 90': '每90分钟抢断',
  'Tackles per match': '场均抢断',
  'Top scorer': '最佳射手',
  'Top speed': '最高速度',
  'Total distance': '总跑动距离',
  'Total sprints': '总冲刺',
  'Touches in opposition box': '对方禁区内触球',
  'Touches in opposition box per 90': '每90分钟对方禁区内触球',
  'Yellow cards': '黄牌',
  'xG + xA per 90': '每90分钟 xG+xA',
  'xG conceded': '预期失球',
  'xG difference': '预期净胜球',
};

export function statLabel(h: string | undefined): string {
  const k = String(h || '');
  return STAT_LABEL[k] || k;
}

/** 赛季冠军/球队统计里的队名 → FotMob 队徽 id（先走英文→中文→官方 id 表，再按原名查）。 */
export function getTeamIdForName(name: string): string {
  const raw = String(name || '').trim();
  if (!raw) return '';
  const ids = readJson<Record<string, string>>('fotmob_team_ids.json', {});
  const zh = readJson<Record<string, Record<string, string>>>('fotmob_team_zh.json', {});
  const cn = zh?.names?.[raw] || raw;
  return String(ids[cn] || ids[raw] || '');
}

let teamNormCache: Record<string, string> | null = null;
const normTeam = (s: string) => s.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]/g, '');

/** 英文队名 → 中文：先查英文映射表（含去重音/标点归一），再按 FotMob 球队 id 反查既有中文队名表。 */
export function teamZhName(name: string, id?: any): string {
  const raw = String(name || '').trim();
  if (!raw) return '';
  const zh = readJson<Record<string, Record<string, string>>>('fotmob_team_zh.json', {});
  const hit = zh?.names?.[raw];
  if (hit) return hit;
  if (!teamNormCache) {
    teamNormCache = {};
    for (const [en, cn] of Object.entries(zh?.names || {})) {
      const key = normTeam(en);
      if (key && !teamNormCache[key]) teamNormCache[key] = cn;
    }
  }
  const normHit = teamNormCache[normTeam(raw)];
  if (normHit) return normHit;
  const ids = readJson<Record<string, string>>('fotmob_team_ids.json', {});
  const tid = String(id || getTeamIdForName(raw) || '');
  if (tid) {
    // fotmob_team_ids 同时收录英文别名和中文名（如 Bodo/Glimt、博德闪耀），反查必须只取中文键。
    for (const [cn, v] of Object.entries(ids)) {
      if (String(v) === tid && /[\u4e00-\u9fff]/.test(cn)) return cn;
    }
  }
  return raw;
}

// 世界杯总览：ESPN 采集的小组积分榜（data/worldcup.json），按 A-L 组返回。
export type WcRow = {
  rank: number; name: string; flag: string;
  p: number; w: number; d: number; l: number; gf: number; ga: number; gd: number; pts: number;
};
export type WcGroup = { key: string; label: string; rows: WcRow[] };
export type WorldCupInfo = { champion: string; runnerUp: string; groups: WcGroup[] };

export function getWorldCupInfo(): WorldCupInfo {
  const wc = readJson<any>('worldcup.json', {});
  const groups = wc?.groups || {};
  const keys = Object.keys(groups).sort((a, b) => a.localeCompare(b));
  return {
    champion: String(wc?.champion || ''),
    runnerUp: String(wc?.runner_up || ''),
    groups: keys.map((k) => {
      const m = /([A-Za-z0-9]+)\s*$/.exec(k);
      const rows: WcRow[] = (groups[k] || []).map((t: any) => ({
        rank: Number(t.rank) || 0,
        name: String(t.name_cn || t.team || ''),
        flag: String(t.flag || ''),
        p: Number(t.p) || 0, w: Number(t.w) || 0, d: Number(t.d) || 0, l: Number(t.l) || 0,
        gf: Number(t.gf) || 0, ga: Number(t.ga) || 0, gd: Number(t.gd) || 0, pts: Number(t.pts) || 0,
      })).sort((a, b) => a.rank - b.rank);
      return { key: k, label: m ? `${m[1]}组` : k, rows };
    }),
  };
}
