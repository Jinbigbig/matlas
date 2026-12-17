/**
 * 单场页中文化词典（对齐 FotMob zh-Hans 页面用语，不臆造新译名）。
 * 静态 UI 文案直接写在组件里；数据层返回的英文指标名/枚举值在此统一映射。
 */

export const STAT_GROUP_ZH: Record<string, string> = {
  'Top stats': '重点数据',
  Shots: '射门',
  'Expected goals (xG)': '预期进球(xG)',
  Passes: '传球',
  Attack: '进攻',
  Defense: '防守',
  Defence: '防守',
  Duels: '对抗',
  Discipline: '犯规',
  'Physical performance': '体能指标',
};

export const STAT_TITLE_ZH: Record<string, string> = {
  'Ball possession': '控球率',
  'Expected goals (xG)': '预期进球(xG)',
  'Total shots': '射门次数',
  'Shots on target': '射中',
  'Touches in opposition box': '对方禁区内触球',
  'Big chances': '得分机会',
  'Big chances missed': '错失得分机会',
  'Accurate passes': '精准传球',
  'Yellow cards': '黄牌',
  'Corners': '角球',
  Shots: '射门',
  'Shots off target': '射偏',
  'Blocked shots': '射门被封堵',
  'Hit woodwork': '击中门框',
  'Shots inside box': '禁区内射门',
  'Shots outside box': '禁区外射门',
  'xG open play': 'xG 运动战',
  'xG set play': '定位球预期进球',
  'xG non-penalty': '非点球xG',
  'xG on target (xGOT)': '射正xG（xGOT）',
  Passes: '传球',
  'Own half': '我方半场',
  'Opposition half': '对方半场',
  'Accurate long balls': '精准长传',
  'Accurate crosses': '精准传中',
  Throws: '掷球',
  Offsides: '越位',
  Defence: '防守',
  Tackles: '抢断',
  Interceptions: '拦截',
  Blocks: '阻挡',
  Clearances: '解围',
  'Keeper saves': '扑救',
  Duels: '对抗',
  'Duels won': '对抗成功',
  'Ground duels won': '地面对抗成功',
  'Aerial duels won': '争顶成功',
  'Successful dribbles': '盘带成功',
  Discipline: '犯规',
  'Red cards': '红牌',
  'Fouls committed': '犯规',
  'Physical performance': '体能指标',
  'Distance covered': '覆盖距离',
  'Running distance': '跑动距离',
  'Sprinting distance': '冲刺距离',
  'Number of sprints': '冲刺次数',
  'Walking distance': '步行距离',
};

export function zhGroup(t: string): string {
  return STAT_GROUP_ZH[t] || t;
}
export function zhStatTitle(t: string): string {
  return STAT_TITLE_ZH[t] || t;
}

export const SURFACE_ZH: Record<string, string> = {
  grass: '天然草皮',
  'natural grass': '天然草皮',
  'artificial turf': '人造草坪',
  'artificial grass': '人造草坪',
  hybrid: '混合草皮',
  'hybrid grass': '混合草皮',
};
export function zhSurface(s: string): string {
  return SURFACE_ZH[s.toLowerCase()] || s;
}

export const SITUATION_ZH: Record<string, string> = {
  RegularPlay: '常规射门',
  FastBreak: '快攻',
  SetPiece: '定位球',
  FromCorner: '角球',
  FreeKick: '任意球',
  ThrowInSetPiece: '界外球',
  Penalty: '点球',
  IndividualPlay: '个人突破',
};
export function zhSituation(s: string): string {
  return SITUATION_ZH[s] || s || '-';
}

/** 球员统计表字段（player_stats 的英文 key → 中文列名）。 */
export const PLAYER_STAT_ZH: Record<string, string> = {
  'FotMob rating': '球员评分',
  'Minutes played': '上场时间',
  Goals: '进球',
  Assists: '助攻',
  'Expected goals (xG)': '预期进球(xG)',
  'Expected assists (xA)': '预期助攻(xA)',
  'xG + xA': '预期进球 + 预期助攻',
  'Defensive actions': '防守动作',
  'Total shots': '射门次数',
  'Shots on target': '射中',
  'Shots off target': '射偏',
  'Blocked shots': '射门被封堵',
  'Hit woodwork': '击中门框',
  'Shot accuracy': '射门准确度',
  'Chances created': '创造机会',
  'Accurate passes': '精准传球',
  'Passes into final third': '传球进入对方三区次数',
  'Line breaking passes': '破线传球',
  'Accurate crosses': '精准传中',
  'Accurate long balls': '精准长传',
  Touches: '触球次数',
  'Touches in opposition box': '对方禁区内触球',
  Dispossessed: '被抢断',
  Tackles: '抢断',
  Interceptions: '拦截',
  Blocks: '阻挡',
  Clearances: '解围',
  Recoveries: '抢回球权',
  'Dribbled past': '被过',
  'Clearance off the line': '门线解围',
  'Ground duels won': '地面对抗成功',
  'Aerial duels won': '争顶成功',
  'Was fouled': '被犯规',
  'Fouls committed': '犯规',
  'Duels won': '对抗成功',
  'Duels lost': '对抗失败',
  'Successful dribbles': '盘带成功',
  Saves: '扑救',
  'Goals conceded': '失球数',
  'xGOT faced': '面对射正预期进球',
  'Goals prevented': '阻止进球',
  'Diving save': '飞身扑救',
  'Saves inside box': '禁区救球',
  'Acted as sweeper': '清道夫门将',
  Punches: '拳击解围',
  Throws: '掷球',
  'High claim': '接住高球',
  'Errors led to shot': '导致射门的失误',
  'Error led to goal': '导致失球的失误',
  'Headed clearance': '头球解围',
  'xG Non-penalty': '非点球xG',
  'Expected goals on target (xGOT)': '射正预期进球 (xGOT)',
  'Big chances created': '创造得分机会',
  'Big chances missed': '错失得分机会',
  'Penalties won': '获得点球',
  'Conceded penalty': '送出点球',
  'Saved penalties': '扑出点球',
  'Missed penalty': '罚失点球',
  Offsides: '越位',
  'Fantasy assists': '梦幻助攻',
  'Last man tackle': '最后一人抢断',
  'Top speed': '最高速度',
  'Distance covered': '覆盖距离',
  Running: '跑动',
  Sprinting: '冲刺',
  'Number of sprints': '冲刺次数',
  Walking: '步行',
  Jogging: '慢跑',
  'Fantasy points': '梦幻积分',
};
export function zhPlayerStat(t: string): string {
  return PLAYER_STAT_ZH[t] || t;
}

/** 射门类型（matchDetails playerStats shotmap.shotType）→ 目标站中文。 */
export const SHOT_TYPE_ZH: Record<string, string> = {
  RightFoot: '右脚',
  LeftFoot: '左脚',
  Header: '头球',
  OtherBodyParts: '其他部位',
};
export function zhShotType(t: string): string {
  return SHOT_TYPE_ZH[t] || t || '-';
}

/** 射门结果（shotmap.eventType）→ 目标站弹层「比分」行文案。 */
export const SHOT_RESULT_ZH: Record<string, string> = {
  Goal: '进球',
  OwnGoal: '乌龙球',
  AttemptSaved: '射中',
  Miss: '射偏',
  Post: '击中门框',
};
export function zhShotResult(t: string, ownGoal?: boolean): string {
  if (ownGoal) return '乌龙球';
  return SHOT_RESULT_ZH[t] || t || '-';
}

/**
 * FotMob 位置枚举 positionId → 目标站位置短码（弹层头部位置、替补席位置）。
 * 枚举取自 FotMob 官方位置层级（同一位置区间），覆盖 data/fotmob_rich.json 全部取值。
 */
const POS_ID_SHORT: Record<number, string> = {
  11: 'GK',
  21: 'RB', 22: 'RB', 31: 'RB', 32: 'RB', 41: 'RB', 42: 'RB',
  28: 'LB', 29: 'LB', 38: 'LB', 39: 'LB', 48: 'LB', 49: 'LB',
  23: 'CB', 24: 'CB', 25: 'CB', 26: 'CB', 27: 'CB',
  33: 'CB', 34: 'CB', 35: 'CB', 36: 'CB', 37: 'CB',
  43: 'CB', 44: 'CB', 45: 'CB', 46: 'CB', 47: 'CB',
  54: 'CB', 55: 'CB', 56: 'CB',
  57: 'LWB', 58: 'LWB', 59: 'LWB', 68: 'LWB', 69: 'LWB',
  51: 'RWB', 52: 'RWB', 53: 'RWB', 61: 'RWB', 62: 'RWB',
  63: 'DM', 64: 'DM', 65: 'DM', 66: 'DM', 67: 'DM',
  71: 'RM', 72: 'RM',
  78: 'LM', 79: 'LM',
  73: 'CM', 74: 'CM', 75: 'CM', 76: 'CM', 77: 'CM',
  84: 'AM', 85: 'AM', 86: 'AM', 93: 'AM', 94: 'AM', 95: 'AM', 96: 'AM', 97: 'AM',
  87: 'LW', 88: 'LW', 89: 'LW', 98: 'LW', 99: 'LW', 107: 'LW', 108: 'LW', 109: 'LW', 118: 'LW', 119: 'LW',
  81: 'RW', 82: 'RW', 83: 'RW', 91: 'RW', 92: 'RW', 101: 'RW', 102: 'RW', 103: 'RW', 111: 'RW', 112: 'RW',
  104: 'ST', 105: 'ST', 106: 'ST', 113: 'ST', 114: 'ST', 115: 'ST', 116: 'ST', 117: 'ST',
};
export function posShort(posId: any): string {
  const n = Number(posId);
  return Number.isFinite(n) ? (POS_ID_SHORT[n] || '') : '';
}

/** usualPlayingPositionId（0 门将 / 1 后卫 / 2 中场 / 3 前锋）→ 目标站中文位置。 */
export const USUAL_POS_ZH: Record<number, string> = {
  0: '守门员',
  1: '后卫',
  2: '中场球员',
  3: '前锋',
};
export function usualPosZh(v: any): string {
  const n = Number(v);
  return Number.isFinite(n) ? (USUAL_POS_ZH[n] || '') : '';
}

/** 伤停预计回归时间（英文相对时间）→ 目标站中文。 */
export function zhExpectedReturn(s: string): string {
  const t = (s || '').trim();
  if (!t) return '';
  if (/^out for season$/i.test(t)) return '无缘本赛季';
  if (/^doubtful$/i.test(t)) return '不确定';
  if (/^out indefinitely$/i.test(t)) return '无限期缺阵';
  const m = /^(early|mid|late)?\s*([A-Za-z]+)\s+(\d{4})$/.exec(t);
  if (m) {
    const monthMap: Record<string, number> = {
      january: 1, february: 2, march: 3, april: 4, may: 5, june: 6,
      july: 7, august: 8, september: 9, october: 10, november: 11, december: 12,
    };
    const mn = monthMap[(m[2] || '').toLowerCase()];
    if (mn) {
      const pre = /^early$/i.test(m[1] || '') ? '上旬' : /^mid$/i.test(m[1] || '') ? '中旬' : /^late$/i.test(m[1] || '') ? '下旬' : '';
      return `${m[3]}年${mn}月${pre}`;
    }
  }
  const md = /^(\d{4})-(\d{2})-(\d{2})/.exec(t);
  if (md) return `${Number(md[2])}月${Number(md[3])}日`;
  return t;
}

/** 伤停日期（ISO）→ 目标站「2026年12月14日」。 */
export function zhUnavailableDate(s: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec((s || '').trim());
  if (!m) return '';
  return `${m[1]}年${Number(m[2])}月${Number(m[3])}日`;
}

/** 身价显示：对齐目标站（≥1亿显示 x.xx亿，否则按 10 万进位取整，如 €960万 / €3.17亿）。 */
export function fmtMarketValue(v: number | null | undefined): string {
  if (!v || !Number.isFinite(v) || v <= 0) return '';
  if (v >= 1e8) return `€${(v / 1e8).toFixed(2)}亿`;
  return `€${Math.round(v / 1e5) * 10}万`;
}
