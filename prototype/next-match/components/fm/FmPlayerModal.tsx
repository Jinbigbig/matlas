'use client';

import { useEffect } from 'react';
import { createPortal } from 'react-dom';
import type { FmMatchData, FmPlayer, FmPlayerStatGroup, FmShot } from '../../lib/fmMatch';
import { BASE } from '../../lib/fmBase';
import { fmtMarketValue, zhPlayerStat } from '../../lib/fmZh';
import { GoalNetSvg } from './FmIcons';

export type FmModalPlayer = {
  id: string;
  name: string;
  short: string;
  shirt: string;
  img: string;
  rating: string;
  position: string;
  country: string;
  countryFlag: string;
  age: number | null;
  marketValue: number | null;
  color: string;
  groups: FmPlayerStatGroup[];
  shots: FmShot[];
};

const norm = (s: string) => (s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z ]/g, ' ').replace(/\s+/g, ' ').trim();

function shotsOfPlayer(d: FmMatchData, name: string): FmShot[] {
  const n = norm(name);
  const last = n.split(' ').pop() || '';
  return d.shots.filter((s) => {
    const sn = norm(s.player);
    if (!sn) return false;
    return sn === n || (last.length > 2 && sn.split(' ').pop() === last);
  });
}

export function buildModalPlayer(d: FmMatchData, p: FmPlayer, side?: 'home' | 'away'): FmModalPlayer {
  const stat = d.playerStats.find((x) => x.id === p.id) || d.playerStats.find((x) => norm(x.name) === norm(p.name));
  const actualSide = side || (d.lineup ? ([...d.lineup.home.starters, ...d.lineup.home.subs].some((x) => x.id === p.id) ? 'home' : 'away') : 'home');
  const color = d.shots.find((s) => norm(s.player) === norm(p.name))?.teamColor
    || (actualSide === 'home' ? d.home.color : d.away.color);
  return {
    id: p.id,
    name: p.name,
    short: p.short,
    shirt: p.shirt,
    img: p.img,
    rating: p.rating,
    position: p.position || '',
    country: p.country,
    countryFlag: p.countryFlag,
    age: p.age,
    marketValue: p.marketValue,
    color,
    groups: stat?.groups || [],
    shots: shotsOfPlayer(d, p.name),
  };
}

export function buildModalPlayerByName(d: FmMatchData, name: string): FmModalPlayer | null {
  if (!d.lineup) return null;
  const all: { p: FmPlayer; side: 'home' | 'away' }[] = [
    ...d.lineup.home.starters.map((p) => ({ p, side: 'home' as const })),
    ...d.lineup.home.subs.map((p) => ({ p, side: 'home' as const })),
    ...d.lineup.away.starters.map((p) => ({ p, side: 'away' as const })),
    ...d.lineup.away.subs.map((p) => ({ p, side: 'away' as const })),
  ];
  const n = norm(name);
  const hay = n.split(' ').pop() || '';
  const hit = all.find((x) => norm(x.p.name) === n)
    || all.find((x) => hay.length > 2 && norm(x.p.name).endsWith(hay));
  if (hit) return buildModalPlayer(d, hit.p, hit.side);
  // 不在阵容中但 player_stats 存在同名球员时仍展示统计数据
  const stat = d.playerStats.find((x) => norm(x.name) === n || (hay.length > 2 && norm(x.name).endsWith(hay)));
  if (!stat) return null;
  return {
    id: stat.id, name: stat.name, short: stat.name.split(/\s+/).pop() || stat.name,
    shirt: stat.shirt, img: stat.img, rating: '', position: '', country: '', countryFlag: '',
    age: null, marketValue: null, color: d.away.color, groups: stat.groups, shots: shotsOfPlayer(d, stat.name),
  };
}

function fmtStatVal(v: number | string | null, total: number | null): string {
  if (v === null || v === undefined || v === '') return '-';
  const num = Number(v);
  if (total !== null && total !== undefined && Number.isFinite(Number(total)) && Number(total) > 0 && Number.isFinite(num)) {
    return `${num}/${Number(total)} (${Math.round((num / Number(total)) * 100)}%)`;
  }
  if (typeof v === 'number') {
    if (Number.isInteger(v)) return String(v);
    return String(Number(v.toFixed(2)));
  }
  return String(v);
}

function ratingBg(r: string): string {
  const n = parseFloat(r);
  if (!Number.isFinite(n)) return '#717171';
  if (n >= 8.0) return '#14a0ff';
  if (n >= 7.0) return '#33c771';
  return '#f08022';
}

export default function FmPlayerModal({
  player, onClose, onPrev, onNext,
}: {
  player: FmModalPlayer;
  onClose: () => void;
  onPrev?: () => void;
  onNext?: () => void;
}) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.style.overflow = prevOverflow;
    };
  }, [onClose]);

  if (typeof document === 'undefined') return null;
  const top = player.groups.find((g) => g.title === 'Top stats') || player.groups[0];
  const statRows = top
    ? Object.entries(top.rows || {}).filter(([k, r]) => k !== 'Shotmap' && !/^FotMob rating$/i.test(k) && r && r.v !== null && r.v !== undefined && r.v !== '')
    : [];
  const touches = top?.rows?.['Touches']?.v;
  const playerLink = player.id ? `https://www.fotmob.com/zh-Hans/players/${player.id}` : '';

  return createPortal(
    <div className="fmx-pm-overlay" role="dialog" aria-modal="true" aria-label={`${player.name} 球员详情`} onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="fmx-pm-panel">
        <header className="fmx-pm-head">
          <button type="button" className="fmx-pm-nav prev" aria-label="上一名球员" onClick={onPrev} disabled={!onPrev}>
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M15 5l-7 7 7 7" /></svg>
          </button>
          <button type="button" className="fmx-pm-nav next" aria-label="下一名球员" onClick={onNext} disabled={!onNext}>
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M9 5l7 7-7 7" /></svg>
          </button>
          <div className="fmx-pm-avatar-wrap">
            <span className="fmx-pm-avatar">
              {player.img ? <img src={player.img} alt="" width={56} height={56} /> : <span>{player.name.slice(0, 1)}</span>}
            </span>
            {player.rating && <span className="fmx-pm-rating" style={{ background: ratingBg(player.rating) }}>{player.rating}</span>}
          </div>
          <h3 className="fmx-pm-name">{player.name}</h3>
          <div className="fmx-pm-meta">
            <div><b>{player.position || '-'}</b><span>位置</span></div>
            <div>
              <b className="fmx-pm-country">
                {player.countryFlag ? <img src={player.countryFlag} alt="" width={16} height={16} /> : null}
                {player.country || '-'}
              </b>
              <span>国家</span>
            </div>
            <div><b>{player.age ?? '-'}</b><span>年龄</span></div>
          </div>
        </header>

        <div className="fmx-pm-body">
          <div className="fmx-pm-col">
            {touches !== undefined && (
              <div className="fmx-pm-touches">
                <span className="fmx-pm-sec-title">触球次数</span>
                <b>{touches}</b>
              </div>
            )}
            <div className="fmx-pm-sec-title">射门地图</div>
            {player.shots.length > 0 ? (
              <div className="fmx-pm-shotmap">
                <div className="fmx-pm-goal">
                  <GoalNetSvg className="fmx-pm-net" />
                  {player.shots.map((s, i) => {
                    const x = 33 + Math.max(-1, Math.min(1, (s.y - 34) / 12)) * 22;
                    const y = 12 + ((s.minute % 7) - 3) * 0.9;
                    const col = s.teamColor || player.color;
                    return (
                      <span
                        key={i}
                        className={`fmx-pm-goal-dot${s.isGoal ? ' goal' : ''}${s.isOwnGoal ? ' own' : ''}`}
                        style={{ left: `${(x / 90) * 100}%`, top: `${(y / 30) * 100}%`, borderColor: col }}
                        title={`${s.minute}' ${s.isOwnGoal ? '乌龙球' : s.isGoal ? '进球' : s.onTarget ? '射正' : '射偏'}`}
                      />
                    );
                  })}
                </div>
                <ul className="fmx-pm-shots">
                  {player.shots.map((s, i) => (
                    <li key={i}>
                      <span className="fmx-pm-shot-min">{s.minute}&apos;</span>
                      <span>{s.isOwnGoal ? '乌龙球' : s.isGoal ? '进球' : s.onTarget ? '射正' : '射偏'}</span>
                      <span className="fmx-pm-shot-xg">xG {s.xg}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <div className="fmx-pm-empty">暂无射门数据</div>
            )}
            {player.marketValue ? (
              <div className="fmx-pm-touches fmx-pm-mv">
                <span className="fmx-pm-sec-title">转会价值</span>
                <b>{fmtMarketValue(player.marketValue)}</b>
              </div>
            ) : null}
          </div>

          <div className="fmx-pm-col">
            <div className="fmx-pm-sec-title">重点数据</div>
            {statRows.length > 0 ? (
              <ul className="fmx-pm-stats">
                {statRows.map(([k, r]) => (
                  <li key={k}>
                    <span>{zhPlayerStat(k)}</span>
                    <b>{fmtStatVal(r.v, r.total)}</b>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="fmx-pm-empty">暂无球员数据</div>
            )}
          </div>
        </div>

        <footer className="fmx-pm-foot">
          {playerLink ? (
            <a className="fmx-pm-profile" href={playerLink} target="_blank" rel="noreferrer">
              <span className="fmx-pm-info" aria-hidden="true">i</span>球员档案
            </a>
          ) : <span />}
          <button type="button" className="fmx-pm-done" onClick={onClose}>完成</button>
        </footer>
      </div>
    </div>,
    document.body,
  );
}

export { BASE };
