/**
 * 单场页中文化词典（对齐 FotMob zh-Hans 页面用语，不臆造新译名）。
 * 静态 UI 文案直接写在组件里；数据层返回的英文指标名/枚举值在此统一映射。
 */

export const STAT_GROUP_ZH: Record<string, string> = {
  'Top stats': '重点数据',
  Shots: '射门',
  'Expected goals (xG)': '预期进球(xG)',
  Passes: '传球',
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
  'Expected goals (xG)': 'xG',
  'Expected assists (xA)': 'xA',
  'xG + xA': '预期进球 + 预期助攻',
  'Defensive actions': '防守动作',
  'Total shots': '射门次数',
  'Shots on target': '射正',
  'Shots off target': '射偏',
  'Blocked shots': '射门被封堵',
  'Hit woodwork': '击中门框',
  'Shot accuracy': '射正率',
  'Chances created': '关键传球',
  'Accurate passes': '精准传球',
  'Passes into final third': '传入前场三区',
  'Accurate crosses': '精准传中',
  'Accurate long balls': '精准长传',
  Touches: '触球次数',
  'Touches in opposition box': '对方禁区内触球',
  Dispossessed: '失去球权',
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
  'Expected goals on target (xGOT)': '射正xG（xGOT）',
  'Big chances created': '创造得分机会',
  'Big chances missed': '错失得分机会',
  'Penalties won': '获得点球',
  'Conceded penalty': '送出点球',
  'Saved penalties': '扑出点球',
  'Missed penalty': '罚失点球',
  Offsides: '越位',
  'Fantasy assists': '梦幻助攻',
  'Last man tackle': '最后一人抢断',
  'Line breaking passes': '穿透防线传球',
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

/** 身价显示：对齐目标站（≥1亿显示 x.xx亿，否则按 10 万进位取整，如 €960万 / €3.17亿）。 */
export function fmtMarketValue(v: number | null | undefined): string {
  if (!v || !Number.isFinite(v) || v <= 0) return '';
  if (v >= 1e8) return `€${(v / 1e8).toFixed(2)}亿`;
  return `€${Math.round(v / 1e5) * 10}万`;
}
