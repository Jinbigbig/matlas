'use client';

import { useMemo, useState } from 'react';
import type { FmMatchData, FmPlayerStat, FmPlayerStatRow, FmShot } from '../../lib/fmMatch';
import { zhPlayerStat, zhSituation } from '../../lib/fmZh';
import { GoalNetSvg, IconEventGoal } from './FmIcons';
import FmPlayerModal, { buildModalPlayerByName } from './FmPlayerModal';
import { playerImgFallback } from './fmImageFallback';

function ratingBg(r: string): string {
  const n = parseFloat(r);
  if (!Number.isFinite(n)) return '#717171';
  if (n >= 8.0) return '#14a0ff';
  if (n >= 7.0) return '#33c771';
  return '#f08022';
}

/** 目标站规则：多数指标值大者领先；错失机会/黄红牌/犯规/越位等值小者领先。 */
function betterSide(rawTitle: string, h: string, a: string): 'home' | 'away' | 'none' {
  const nh = parseFloat(h);
  const na = parseFloat(a);
  if (!Number.isFinite(nh) || !Number.isFinite(na) || nh === na) return 'none';
  const lowerBetter = /missed|yellow card|red card|fouls committed|offsides|dispossessed/i.test(rawTitle);
  if (lowerBetter) return nh < na ? 'home' : 'away';
  return nh > na ? 'home' : 'away';
}

function lastWord(name: string): string {
  const parts = (name || '').trim().split(/\s+/).filter(Boolean);
  return parts[parts.length - 1] || name;
}

function ShotPlayerIcon({ d, shot }: { d: FmMatchData; shot: FmShot }) {
  const player = useMemo(() => {
    if (!d.lineup) return null;
    const all = [...d.lineup.home.starters, ...d.lineup.home.subs, ...d.lineup.away.starters, ...d.lineup.away.subs];
    const target = shot.player.toLowerCase();
    return all.find((p) => p.name.toLowerCase() === target)
      || all.find((p) => target.endsWith(p.name.split(/\s+/).pop()!.toLowerCase()))
      || all.find((p) => p.name.toLowerCase().endsWith(lastWord(shot.player).toLowerCase()))
      || null;
  }, [d, shot]);
  return (
    <span className="fmx-shot-player-icon">
      {player?.img
        ? <img src={player.img} alt="" width={44} height={44} onError={playerImgFallback} />
        : <span className="fmx-shot-player-ph">{lastWord(shot.player).slice(0, 1)}</span>}
    </span>
  );
}

function Shotmap({ d, shots, onPlayerClick }: { d: FmMatchData; shots: FmShot[]; onPlayerClick: (name: string) => void }) {
  const defaultIdx = (list: FmShot[]) => {
    for (let i = list.length - 1; i >= 0; i--) {
      if (list[i].isGoal || list[i].isOwnGoal) return i;
    }
    return Math.max(0, list.length - 1);
  };
  const [selIdx, setSelIdx] = useState(() => defaultIdx(shots));
  const activeIdx = selIdx >= 0 && selIdx < shots.length ? selIdx : defaultIdx(shots);
  const shot = shots[activeIdx] as FmShot | undefined;

  if (!shot) {
    return (
      <div className="fmx-shotmap-col">
        <div className="fmx-stats-title">射门地图</div>
        <div className="fmx-shotmap-empty">暂无射门数据</div>
      </div>
    );
  }

  const scoreText = shot.isOwnGoal ? '乌龙球' : shot.isGoal ? '进球' : shot.onTarget ? '射正' : '射偏';
  const step = (dir: number) => setSelIdx((activeIdx + dir + shots.length) % shots.length);

  // 主队按目标站规则镜像 x（105-x），客队保持原 x；目标站射门坐标为 105×68。
  const plotX = (s: FmShot) => (s.side === 'home' ? 105 - s.x : s.x);

  return (
    <div className="fmx-shotmap-col">
      <div className="fmx-stats-title">射门地图</div>
      <div className="fmx-shot-info">
        <div className="fmx-shot-player-row">
          <button type="button" className="fmx-shot-player" onClick={() => onPlayerClick(shot.player)} aria-label={`查看 ${shot.player} 详情`}>
            <ShotPlayerIcon d={d} shot={shot} />
            <span className="fmx-shot-player-name" title={shot.player}>{lastWord(shot.player)}</span>
          </button>
          <div className="fmx-shot-browse">
            <button type="button" className="fmx-shot-nav" aria-label="之前" onClick={() => step(-1)}>
              <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M15 5l-7 7 7 7" /></svg>
            </button>
            <span className="fmx-shot-min">{shot.minute}&apos;</span>
            <button type="button" className="fmx-shot-nav" aria-label="之后" onClick={() => step(1)}>
              <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M9 5l7 7-7 7" /></svg>
            </button>
          </div>
        </div>
        <div className="fmx-shot-detail">
          <dl className="fmx-shot-meta">
            <div><dt>射门类型</dt><dd>-</dd></div>
            <div><dt>状况</dt><dd>{zhSituation(shot.situation)}</dd></div>
            <div><dt>比分</dt><dd>{scoreText}</dd></div>
          </dl>
          <div className="fmx-shot-xg">
            <div className="fmx-shot-goal">
              <GoalNetSvg className="fmx-shot-net" />
              {(() => {
                const gx = 33 + Math.max(-1, Math.min(1, (shot.y - 34) / 12)) * 22;
                const gy = 12.5;
                return (
                  <span className="fmx-shot-goal-dot" style={{ left: `${(gx / 90) * 100}%`, top: `${(gy / 30) * 100}%` }} aria-hidden="true">
                    <IconEventGoal color={shot.isOwnGoal ? '#e10032' : (shot.teamColor || '#222')} className="fmx-shot-goal-ic" />
                  </span>
                );
              })()}
            </div>
            <div className="fmx-shot-xg-vals">
              <div><b>{shot.xg}</b><span>xG</span></div>
              <div><b>-</b><span>xGOT</span></div>
            </div>
          </div>
        </div>
      </div>
      <div className="fmx-shot-pitch">
        <svg viewBox="0 0 105 68" role="img" aria-label="射门地图">
          <rect x="0.4" y="0.4" width="104.2" height="67.2" rx="2.4" fill="#fafafa" stroke="#dddddd" strokeWidth="0.7" />
          <line x1="52.5" y1="4" x2="52.5" y2="64" stroke="#dddddd" strokeWidth="0.7" />
          <circle cx="52.5" cy="34" r="9.15" fill="none" stroke="#dddddd" strokeWidth="0.7" />
          <circle cx="52.5" cy="34" r="0.5" fill="#dddddd" />
          <rect x="0" y="13.84" width="16.5" height="40.32" fill="none" stroke="#dddddd" strokeWidth="0.7" />
          <rect x="88.5" y="13.84" width="16.5" height="40.32" fill="none" stroke="#dddddd" strokeWidth="0.7" />
          <rect x="0" y="24.84" width="5.5" height="18.32" fill="none" stroke="#dddddd" strokeWidth="0.7" />
          <rect x="99.5" y="24.84" width="5.5" height="18.32" fill="none" stroke="#dddddd" strokeWidth="0.7" />
          <circle cx="11" cy="34" r="0.55" fill="#dddddd" />
          <circle cx="94" cy="34" r="0.55" fill="#dddddd" />
          <path d="M16.5 26.1a9.15 9.15 0 0 1 0 15.8M88.5 26.1a9.15 9.15 0 0 0 0 15.8" fill="none" stroke="#dddddd" strokeWidth="0.7" />
          {shots.map((s, i) => {
            if (i === activeIdx) return null;
            const cx = plotX(s);
            const cy = s.y;
            const color = s.teamColor || '#222';
            if (s.isGoal) {
              return (
                <g key={i} style={{ cursor: 'pointer' }} onClick={() => setSelIdx(i)}>
                  <g transform={`translate(${cx - 2.1},${cy - 2.1}) scale(0.21)`}>
                    <IconEventGoal color={color} />
                  </g>
                </g>
              );
            }
            return (
              <circle
                key={i}
                cx={cx}
                cy={cy}
                r="1.3"
                fill={s.onTarget ? color : '#fff'}
                fillOpacity={s.onTarget ? 0.85 : 1}
                stroke={color}
                strokeWidth="0.5"
                style={{ cursor: 'pointer' }}
                onClick={() => setSelIdx(i)}
              />
            );
          })}
          {(() => {
            const cx = plotX(shot);
            const cy = shot.y;
            const color = shot.teamColor || '#e10032';
            return (
              <g className="fmx-shot-selected" style={{ cursor: 'pointer' }} onClick={() => onPlayerClick(shot.player)}>
                {shot.isGoal ? (
                  <g transform={`translate(${cx - 2.5},${cy - 2.5}) scale(0.25)`}>
                    <IconEventGoal color={color} />
                  </g>
                ) : (
                  <>
                    <circle cx={cx} cy={cy} r="1.7" fill="#fff" stroke={color} strokeWidth="0.5" />
                    <circle cx={cx} cy={cy} r="0.9" fill={color} />
                  </>
                )}
                <circle cx={cx} cy={cy} r="2.7" fill="none" stroke="#e10032" strokeWidth="0.45" />
                <line x1={cx + 2.5} y1={cy - 0.5} x2={Math.min(104, cx + 5.6)} y2={cy - 1.6} stroke="#e10032" strokeWidth="0.45" strokeLinecap="round" />
              </g>
            );
          })()}
        </svg>
      </div>
    </div>
  );
}

function StatPill({ value, lead, color }: { value: string; lead: boolean; color?: string }) {
  if (!value) return <span className="fmx-spill empty" />;
  if (!lead) return <span className="fmx-spill plain">{value}</span>;
  return <span className="fmx-spill lead" style={color ? { background: color } : undefined}>{value}</span>;
}

const GROUP_ORDER = ['Expected goals (xG)', 'Shots', 'Passes', 'Defence', 'Discipline', 'Duels', 'Physical performance'];

type PCol = { key: string; label: string; mode?: 'rating' | 'pct' | 'num2' };

const PLAYER_TABS: { key: string; label: string; cols: PCol[] }[] = [
  {
    key: 'top', label: '重点数据', cols: [
      { key: 'Goals', label: '进球' },
      { key: 'Assists', label: '助攻' },
      { key: 'Expected goals (xG)', label: 'xG', mode: 'num2' },
      { key: 'Expected assists (xA)', label: 'xA', mode: 'num2' },
      { key: 'xG + xA', label: '预期进球 + 预期助攻', mode: 'num2' },
      { key: 'Defensive actions', label: '防守动作' },
    ],
  },
  {
    key: 'attack', label: '进攻', cols: [
      { key: 'Total shots', label: '射门次数' },
      { key: 'Shots on target', label: '射正' },
      { key: 'Shots off target', label: '射偏' },
      { key: 'Blocked shots', label: '射门被封堵' },
      { key: 'Hit woodwork', label: '击中门框' },
      { key: 'Shot accuracy', label: '射正率', mode: 'pct' },
      { key: 'Chances created', label: '关键传球' },
      { key: 'Touches', label: '触球' },
      { key: 'Touches in opposition box', label: '对方禁区内触球' },
      { key: 'Dispossessed', label: '失去球权' },
    ],
  },
  {
    key: 'pass', label: '传球', cols: [
      { key: 'Accurate passes', label: '精准传球', mode: 'pct' },
      { key: 'Chances created', label: '关键传球' },
      { key: 'Passes into final third', label: '传入前场三区' },
      { key: 'Accurate crosses', label: '精准传中', mode: 'pct' },
      { key: 'Accurate long balls', label: '精准长传', mode: 'pct' },
      { key: 'Touches', label: '触球' },
    ],
  },
  {
    key: 'defence', label: '防守', cols: [
      { key: 'Defensive actions', label: '防守动作' },
      { key: 'Tackles', label: '抢断' },
      { key: 'Interceptions', label: '拦截' },
      { key: 'Blocks', label: '阻挡' },
      { key: 'Clearances', label: '解围' },
      { key: 'Recoveries', label: '夺回球权' },
      { key: 'Dribbled past', label: '被过' },
      { key: 'Clearance off the line', label: '门线解围' },
    ],
  },
  {
    key: 'duels', label: '对抗', cols: [
      { key: 'Duels won', label: '对抗成功' },
      { key: 'Ground duels won', label: '地面对抗成功', mode: 'pct' },
      { key: 'Aerial duels won', label: '争顶成功', mode: 'pct' },
      { key: 'Successful dribbles', label: '盘带成功', mode: 'pct' },
      { key: 'Was fouled', label: '被犯规' },
      { key: 'Fouls committed', label: '犯规' },
      { key: 'Duels lost', label: '对抗失败' },
    ],
  },
  {
    key: 'gk', label: '守门', cols: [
      { key: 'Saves', label: '扑救' },
      { key: 'Goals conceded', label: '失球' },
      { key: 'xGOT faced', label: '面对xGOT', mode: 'num2' },
      { key: 'Goals prevented', label: '阻止进球', mode: 'num2' },
      { key: 'Saves inside box', label: '禁区内扑救' },
      { key: 'Diving save', label: '飞身扑救' },
      { key: 'Punches', label: '拳击球' },
      { key: 'High claim', label: '高接球' },
      { key: 'Acted as sweeper', label: '出击解围' },
    ],
  },
];

function playerRowMap(p: FmPlayerStat): Record<string, FmPlayerStatRow> {
  const map: Record<string, FmPlayerStatRow> = {};
  for (const g of p.groups) Object.assign(map, g.rows || {});
  return map;
}

function fmtPlayerVal(row: FmPlayerStatRow | undefined, mode?: PCol['mode']): string {
  if (!row) return '';
  const v = row.v;
  if (v === null || v === undefined || v === '') return '';
  if (mode === 'rating') {
    const n = Number(v);
    return Number.isFinite(n) ? n.toFixed(1) : String(v);
  }
  if (mode === 'pct') {
    const total = Number(row.total);
    if (Number.isFinite(total) && total > 0) return `${v} (${Math.round((Number(v) / total) * 100)}%)`;
    return String(v);
  }
  if (mode === 'num2') {
    const n = Number(v);
    return Number.isFinite(n) ? n.toFixed(2) : String(v);
  }
  if (typeof v === 'number') {
    if (Number.isInteger(v)) return String(v);
    return String(Number(v.toFixed(2)));
  }
  return String(v);
}

function PlayerTable({ players, onPlayerClick }: { players: FmPlayerStat[]; onPlayerClick: (name: string) => void }) {
  const [tab, setTab] = useState('top');
  const conf = PLAYER_TABS.find((t) => t.key === tab) || PLAYER_TABS[0];
  const rows = players.map((p) => {
    const map = playerRowMap(p);
    const ratingRaw = map['FotMob rating']?.v;
    const ratingNum = Number(ratingRaw);
    const rating = Number.isFinite(ratingNum) ? ratingNum.toFixed(1) : '';
    return { p, map, rating, ratingNum: Number.isFinite(ratingNum) ? ratingNum : -1 };
  });
  const best = rows.reduce((m, r) => (r.ratingNum > m ? r.ratingNum : m), -1);
  return (
    <>
      <div className="fmx-pd-head">球员数据</div>
      <div className="fmx-pd-tabs" role="tablist" aria-label="球员数据分类">
        {PLAYER_TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            role="tab"
            aria-selected={tab === t.key}
            className={`fmx-pd-tab${tab === t.key ? ' active' : ''}`}
            onClick={() => setTab(t.key)}
          >{t.label}</button>
        ))}
      </div>
      <div className="fmx-ptable-wrap">
        <table className="fmx-ptable">
          <thead>
            <tr>
              <th className="player">球员</th>
              <th>球员评分</th>
              <th>上场时间</th>
              {conf.cols.map((c) => <th key={c.key}>{c.label}</th>)}
            </tr>
          </thead>
          <tbody>
            {rows.map(({ p, map, rating, ratingNum }) => (
              <tr key={p.id} className="fmx-pt-row" onClick={() => onPlayerClick(p.name)}>
                <td className="player">
                  <button type="button" className="fmx-pt-player" onClick={(e) => { e.stopPropagation(); onPlayerClick(p.name); }} aria-label={`查看 ${p.name} 详情`}>
                    <span className="fmx-pt-avatar">
                      {p.img ? <img src={p.img} alt="" width={32} height={32} loading="lazy" onError={playerImgFallback} /> : <span>{p.name.slice(0, 1)}</span>}
                    </span>
                    <span className="fmx-pt-name">{p.name}</span>
                  </button>
                </td>
                <td>
                  {rating ? (
                    <span className="fmx-pt-rating" style={{ background: ratingBg(rating) }}>
                      {rating}{ratingNum === best ? <span className="fmx-pt-star">★</span> : null}
                    </span>
                  ) : ''}
                </td>
                <td>{fmtPlayerVal(map['Minutes played'], undefined)}</td>
                {conf.cols.map((c) => (
                  <td key={c.key}>{fmtPlayerVal(map[c.key], c.mode)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

function modalNeighbors(d: FmMatchData, name: string): { prev?: string; next?: string } {
  if (!d.lineup) return {};
  const all = [...d.lineup.home.starters, ...d.lineup.away.starters, ...d.lineup.home.subs, ...d.lineup.away.subs];
  const norm = (x: string) => (x || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z ]/g, ' ').trim();
  const n = norm(name);
  const last = n.split(' ').pop() || '';
  const idx = all.findIndex((p) => norm(p.name) === n || (last.length > 2 && norm(p.name).split(' ').pop() === last));
  if (idx < 0) return {};
  return {
    prev: all[(idx - 1 + all.length) % all.length]?.name,
    next: all[(idx + 1) % all.length]?.name,
  };
}

export default function FmStatsPanel({ d }: { d: FmMatchData }) {
  const [filter, setFilter] = useState<'all' | 'first' | 'second'>('all');
  const [modalName, setModalName] = useState<string | null>(null);
  const { home, away } = d;

  const filteredShots = useMemo(() => {
    if (filter === 'first') return d.shots.filter((s) => s.minute <= 45);
    if (filter === 'second') return d.shots.filter((s) => s.minute > 45);
    return d.shots;
  }, [d.shots, filter]);

  const topStatsGroup = d.allStats.find((g) => g.rawTitle === 'Top stats');
  const keyRows = (topStatsGroup?.rows || []).filter((r) => r.rawTitle !== 'Ball possession' && (r.stats[0] !== '' || r.stats[1] !== ''));
  const [ph, pa] = d.possession;
  const total = ph + pa || 1;
  const hw = Math.round((ph / total) * 100);

  const groups = d.allStats
    .filter((g) => g.rawTitle !== 'Top stats')
    .map((g) => ({
      ...g,
      rows: g.rows.filter((r) => r.stats[0] !== '' || r.stats[1] !== ''),
    }))
    .filter((g) => g.rows.length > 0)
    .sort((a, b) => {
      const ia = GROUP_ORDER.indexOf(a.rawTitle);
      const ib = GROUP_ORDER.indexOf(b.rawTitle);
      return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
    });

  return (
    <>
      <section className="fmx-card fmx-stats-card">
        <div className="fmx-stats-filters" role="group" aria-label="筛选">
          {([['all', '全部'], ['first', '上半场'], ['second', '下半场']] as const).map(([k, label]) => (
            <button
              key={k}
              type="button"
              aria-pressed={filter === k}
              className={`fmx-stats-filter${filter === k ? ' active' : ''}`}
              onClick={() => setFilter(k)}
            >{label}</button>
          ))}
        </div>
        <div className={`fmx-stats-top${filteredShots.length ? '' : ' no-shot'}`}>
          {d.shots.length > 0 && <Shotmap key={filter} d={d} shots={filteredShots} onPlayerClick={setModalName} />}
          <div className="fmx-stats-key">
            <div className="fmx-stats-title">重点数据</div>
            <div className="fmx-stats-poss-title">控球率</div>
            <div className="fmx-stats-possbar">
              <div className="fmx-stats-poss-seg" style={{ width: `${hw}%`, background: home.color }}><span>{ph}%</span></div>
              <div className="fmx-stats-poss-seg away" style={{ width: `${100 - hw}%`, background: away.color }}><span>{pa}%</span></div>
            </div>
            <ul className="fmx-stats-key-list">
              {keyRows.map((r, i) => {
                const lead = betterSide(r.rawTitle, r.stats[0], r.stats[1]);
                return (
                  <li className="fmx-stats-key-row" key={i}>
                    <span className="fmx-stats-key-val left">
                      <StatPill value={r.stats[0]} lead={lead === 'home'} color={home.color} />
                    </span>
                    <span className="fmx-stats-key-title">{r.title}</span>
                    <span className="fmx-stats-key-val right">
                      <StatPill value={r.stats[1]} lead={lead === 'away'} color={away.color} />
                    </span>
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
        {groups.length > 0 && (
          <div className="fmx-sgroups">
            {groups.map((g, gi) => (
              <section className={`fmx-sgroup${gi % 2 === 0 ? ' left' : ' right'}`} key={g.rawTitle}>
                <h3>{g.title}</h3>
                <ul>
                  {g.rows.map((r, i) => {
                    const lead = betterSide(r.rawTitle, r.stats[0], r.stats[1]);
                    return (
                      <li className="fmx-srow" key={i}>
                        <span className="fmx-srow-val left"><StatPill value={r.stats[0]} lead={lead === 'home'} color={home.color} /></span>
                        <span className="fmx-srow-title">{r.title}</span>
                        <span className="fmx-srow-val right"><StatPill value={r.stats[1]} lead={lead === 'away'} color={away.color} /></span>
                      </li>
                    );
                  })}
                  {g.rawTitle === 'Expected goals (xG)' && (
                    <li className="fmx-sgroup-note">
                      <span>预期进球(xG)是什么意思？</span>
                      <span className="fmx-sgroup-q" aria-hidden="true">?</span>
                    </li>
                  )}
                </ul>
              </section>
            ))}
          </div>
        )}
      </section>
      {d.playerStats.length > 0 && (
        <section className="fmx-card fmx-players-card">
          <PlayerTable players={d.playerStats} onPlayerClick={setModalName} />
        </section>
      )}
      {modalName && (() => {
        const mp = buildModalPlayerByName(d, modalName);
        if (!mp) return null;
        const nb = modalNeighbors(d, modalName);
        const prevMp = nb.prev ? buildModalPlayerByName(d, nb.prev) : null;
        const nextMp = nb.next ? buildModalPlayerByName(d, nb.next) : null;
        return (
          <FmPlayerModal
            player={mp}
            onClose={() => setModalName(null)}
            onPrev={prevMp ? () => setModalName(nb.prev!) : undefined}
            onNext={nextMp ? () => setModalName(nb.next!) : undefined}
          />
        );
      })()}
    </>
  );
}
