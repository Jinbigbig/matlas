import fs from 'fs';
import path from 'path';

/**
 * 阶段 2：比赛详情页顶部比赛卡（fm-mh）数据层。
 * 只读 data/*.json，计算口径与 matlas/render/pages.py::_fm_match_hero +
 * _fm_goal_scorers 完全一致：返回赛事链接 / 联赛徽标 / 赛事名与轮次 /
 * 日期时间 / 场馆 / 外侧队名内侧队徽 / 大比分 / 红牌方块 / 进球球员行。
 * 无真实源处不渲染对应片段，不臆造。
 */

const ROOT = path.resolve(process.cwd(), '../..');
const DATA_DIR = path.join(ROOT, 'data');
const ASSETS = path.join(ROOT, 'assets');

export const BASE = process.env.NEXT_BASE
  ? '/' + process.env.NEXT_BASE.replace(/^\/+|\/+$/g, '')
  : '';

/** 与 pages.py::_FM_LEAGUE_ID 同源（FotMob 官方联赛 id）。 */
const FM_LEAGUE_ID: Record<string, number> = {
  英超: 47, 英冠: 48, 英联杯: 133, 英锦标赛: 142, 足总杯: 132,
  西甲: 87, 西乙: 140, 国王杯: 138,
  意甲: 55, 意乙: 86, 意大利杯: 141,
  德甲: 54, 德乙: 146, 德国杯: 209,
  法甲: 53, 法乙: 110, 法国杯: 134,
  荷甲: 57, 荷乙: 111, 荷兰杯: 235, 葡超: 61,
  巴甲: 268, 巴西杯: 9067, 解放者杯: 45,
  日职联: 223, 日职乙: 8974, 日联赛杯: 224,
  澳超: 113, 挪超: 59, 瑞超: 67, 美职联: 130,
  沙特联: 536, 韩K联: 9080,
  欧冠: 42, 欧罗巴: 73, 欧协联: 10216, 欧国联: 9806,
  世界杯: 77, 国际赛: 77, 杯赛: 10703,
  亚冠精英: 525, 亚冠乙: 9469, 亚运男足: 9833,
};

export type HeaderData = {
  base: string;
  matchId: string;
  backHref: string;
  leagueIcon: string;
  leagueLine: string;
  dateText: string;
  venue: string;
  homeName: string;
  awayName: string;
  homeCrestHtml: string;
  awayCrestHtml: string;
  finished: boolean;
  scoreTop: string;
  ftText: string;
  redHome: number;
  redAway: number;
  homeScorers: Scorer[];
  awayScorers: Scorer[];
};

/** 进球者显示项：label 与旧站逐字一致，minute 供「进球可点」定位事件行。 */
export type Scorer = { label: string; minute: string };

function readJson(rel: string): any {
  const p = path.join(DATA_DIR, rel);
  if (!fs.existsSync(p)) return null;
  try { return JSON.parse(fs.readFileSync(p, 'utf-8')); } catch { return null; }
}

const str = (v: any): string => (v === null || v === undefined ? '' : String(v).trim());
const escHtml = (s: string): string => s
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const escAttr = (s: string): string => escHtml(s).replace(/"/g, '&quot;').replace(/'/g, '&#x27;');

let indexCache: Map<string, any> | null = null;
function matchIndex(): Map<string, any> {
  if (indexCache) return indexCache;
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
  indexCache = index;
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

/** 官方 teamId 对应图片存在才返回 src；缺图时不写死 URL，退到本站映射。 */
function officialTeamCrestSrc(fid: any): string {
  const id = str(fid);
  if (!/^\d+$/.test(id)) return '';
  const rel = `assets/logo/fmteams/${id}.png`;
  const candidates = [
    path.join(ROOT, rel),
    path.join(process.cwd(), 'public', rel),
  ];
  return candidates.some((p) => fs.existsSync(p)) ? `${BASE}/${rel}` : '';
}

/** 联赛徽标：优先 FotMob 官方 id（目标站同源），文件缺失时回退本站映射，再缺失不渲染。 */
function leagueIconFor(competition: string): string {
  const fid = FM_LEAGUE_ID[competition];
  if (fid) {
    const rel = `assets/logo/competitions/leagues/${fid}.png`;
    if (fs.existsSync(path.join(ROOT, rel))) return `${BASE}/${rel}`;
  }
  const rel2 = leagueCrestMap()[competition];
  if (rel2) {
    const full = `assets/logo/competitions/${rel2}.png`;
    if (fs.existsSync(path.join(ROOT, full))) return `${BASE}/${full}`;
  }
  return '';
}

/** 队徽 HTML：与 components.py::crest_img 同口径（有 logo 出 img，无则首字占位圆）。 */
function crestImgHtml(name: string): string {
  const official = officialTeamCrestSrc(fmTeamIdMap()[name]);
  if (official) {
    return `<img class="crest" src="${escAttr(official)}" alt="${escAttr(name)}队徽" loading="lazy" width="48" height="48">`;
  }
  const file = crestMap()[name];
  if (file) {
    // crest_full 已改为带前缀相对路径（fmteams/ 或 wy_ 文件，无球小策编号）。
    const src = file.includes('/') ? `${BASE}/assets/logo/${file}` : `${BASE}/assets/logo/teams/${file}`;
    return `<img class="crest" src="${escAttr(src)}" alt="${escAttr(name)}队徽" loading="lazy" width="48" height="48">`;
  }
  const initial = (name || '?').trim().slice(0, 1) || '?';
  return `<div class="crest crest-ph" aria-hidden="true">${escHtml(initial)}</div>`;
}

/** 单侧队徽槽：FotMob 有数字 id 且图片落盘用官方图，否则用本站队徽 fb 容器。 */
function sideCrestHtml(fmTeams: any, side: 'home' | 'away', name: string): string {
  const official = officialTeamCrestSrc((fmTeams || {})[side]?.id);
  if (official) {
    return `<img class="fm-mh-crest" src="${escAttr(official)}" alt="" loading="lazy">`;
  }
  return `<span class="fm-mh-crest fm-mh-crest-fb">${crestImgHtml(name)}</span>`;
}

/** 日期时间：2026-12-15 16:30 -> 12月15日周二, 16:30（与 pages.py 同口径）。 */
function dateTextFor(kickoff: any): string {
  const ko = str(kickoff).slice(0, 16);
  const m = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})$/.exec(ko);
  if (!m) return ko;
  const [, , mo, d, h, mi] = m;
  const dt = new Date(Number(m[1]), Number(mo) - 1, Number(d), Number(h), Number(mi));
  const wd = ['日', '一', '二', '三', '四', '五', '六'][dt.getDay()];
  return `${dt.getMonth() + 1}月${dt.getDate()}日周${wd}, ${h}:${mi}`;
}

function intOr0(v: any): number {
  const n = parseInt(String(v ?? ''), 10);
  return Number.isFinite(n) ? n : 0;
}

/** 进球球员行：与 pages.py::_fm_goal_scorers 同口径，含真实阵容推断的乌龙球。 */
function buildScorers(fm: any): { home: Scorer[]; away: Scorer[] } {
  const events: any[] = fm?.events || [];
  const lu = fm?.lineup || {};
  const names = (side: string): Set<string> => {
    const node = lu?.[side] || {};
    const out = new Set<string>();
    for (const p of [...(node.starters || []), ...(node.subs || [])]) {
      if (p?.name) out.add(String(p.name).trim());
    }
    return out;
  };
  const homeNames = names('home');
  const awayNames = names('away');
  const home: Scorer[] = [];
  const away: Scorer[] = [];
  for (const e of events) {
    if (e?.type !== 'Goal' || !e?.player) continue;
    const name = String(e.player).trim();
    const short = str(e.short) || (name ? name.split(/\s+/).pop() || name : name);
    const own = !!e.own_goal || (homeNames.has(name) && !e.is_home) || (awayNames.has(name) && !!e.is_home);
    const minute = str(e.minute);
    const label = `${short} ${minute}'` + (own ? '（乌龙球）' : '');
    (e.is_home ? home : away).push({ label, minute });
  }
  return { home, away };
}

export function getMatchHeaderData(id: string): HeaderData {
  const match = matchIndex().get(id);
  const empty: HeaderData = {
    base: BASE, matchId: id, backHref: `${BASE}/`,
    leagueIcon: '', leagueLine: '', dateText: '', venue: '',
    homeName: '—', awayName: '—', homeCrestHtml: '', awayCrestHtml: '',
    finished: false, scoreTop: 'VS', ftText: '',
    redHome: 0, redAway: 0, homeScorers: [], awayScorers: [],
  };
  if (!match) return empty;

  const extras = match.extras || {};
  const fm = (readJson('fotmob_details.json') || {})[id] || {};
  const competition = str(match.competition);

  // 赛事名 + 轮次（与 pages.py 同口径）
  let leagueLine = competition;
  const roundTxt = str(match.round || extras.round || fm.round);
  if (roundTxt) {
    const digits = roundTxt.replace(/\D/g, '');
    leagueLine += digits ? ` 第${digits}轮` : ` · ${roundTxt}`;
  }

  const dateText = dateTextFor(match.kickoff);
  const venue = str((fm.venue || {}).name) || str(match.venue) || str(extras.venue);

  const homeName = str(match.home?.name) || '—';
  const awayName = str(match.away?.name) || '—';

  const finished = !!(match.result && match.result.full_score);
  const scoreTop = finished ? str(match.result.full_score) : 'VS';

  const rc = extras.red_cards || {};
  const scorers = finished ? buildScorers(fm) : { home: [], away: [] };

  return {
    base: BASE,
    matchId: id,
    backHref: `${BASE}/`,
    leagueIcon: leagueIconFor(competition),
    leagueLine,
    dateText,
    venue,
    homeName,
    awayName,
    homeCrestHtml: sideCrestHtml(fm.teams, 'home', homeName),
    awayCrestHtml: sideCrestHtml(fm.teams, 'away', awayName),
    finished,
    scoreTop,
    ftText: finished ? '全场' : '',
    redHome: Math.min(intOr0(rc.home), 5),
    redAway: Math.min(intOr0(rc.away), 5),
    homeScorers: scorers.home,
    awayScorers: scorers.away,
  };
}
