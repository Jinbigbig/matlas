'use client';

import { useEffect, useMemo, useState } from 'react';
import { createPortal } from 'react-dom';
import type { FmMatchData, FmPlayer, FmPlayerStatGroup, FmShot } from '../../lib/fmMatch';
import { BASE } from '../../lib/fmBase';
import { fmtMarketValue, zhPlayerStat, zhGroup, zhShotType, zhSituation, zhShotResult } from '../../lib/fmZh';
import { GoalNetSvg, IconHeatArrows } from './FmIcons';
import { PITCH_105_SVG, SHOT_PITCH_305_SVG } from '../../lib/fmSvg';
import { playerImgFallback } from './fmImageFallback';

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
  heatmap: string;
  heatmapTemplate: string;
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
  const richShots = d.shotsByPlayer?.[p.id];
  return {
    id: p.id,
    name: p.name,
    short: p.short,
    shirt: p.shirt,
    img: p.img,
    rating: p.rating,
    position: p.posCode || p.position || '',
    country: p.country,
    countryFlag: p.countryFlag,
    age: p.age,
    marketValue: p.marketValue,
    color,
    groups: stat?.groups || [],
    shots: richShots && richShots.length ? richShots : shotsOfPlayer(d, p.name),
    heatmap: p.heatmap || '',
    heatmapTemplate: d.heatmapTemplate || '',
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
    age: null, marketValue: null, color: d.away.color, groups: stat.groups,
    shots: d.shotsByPlayer?.[stat.id] || shotsOfPlayer(d, stat.name),
    heatmap: '', heatmapTemplate: d.heatmapTemplate || '',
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

function hexRgba(hex: string, alpha: number): string {
  const h = (hex || '').trim();
  const m = /^#?([0-9a-f]{6})$/i.exec(h);
  if (!m) return `rgba(0,0,1,${alpha})`;
  const n = parseInt(m[1], 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
}

const SHOT_SCALE = 472 / 105; // 目标站射门地图纵向映射系数（goal line y=146，x=105）
const WIDTH_SCALE = 305 / 68; // 横向：球场宽 68m → 305px

/** 射门点坐标（与目标站 DOM 实测一致）：cx = y/68*305；cy = 146 - (105-x)*472/105。 */
function shotPoint(s: FmShot): { cx: number; cy: number } {
  const cx = (s.y / 68) * 305;
  const cy = 146 - (105 - s.x) * SHOT_SCALE;
  return { cx, cy };
}

/** 射门连线终点：球门线上与 goalCrossedY 对应位置；缺失时取球门中点。 */
function shotLineEnd(s: FmShot): { x: number; y: number } {
  const y = s.goalCrossedY !== null && s.goalCrossedY !== undefined ? (s.goalCrossedY / 68) * 305 : (34 / 68) * 305;
  return { x: y, y: 146 };
}

function ShotMapSection({ player }: { player: FmModalPlayer }) {
  const shots = player.shots;
  const [sel, setSel] = useState(shots.length ? shots.length - 1 : 0);
  const active = shots[Math.min(sel, Math.max(0, shots.length - 1))];
  if (!shots.length) return null;
  const col = active.teamColor || player.color;
  const end = shotLineEnd(active);
  const activePt = shotPoint(active);
  const dx = end.x - activePt.cx;
  const dy = end.y - activePt.cy;
  const len = Math.hypot(dx, dy) || 1;
  return (
    <div className="fmx-pm-statsec">
      <h3 className="fmx-pm-h3">射门地图</h3>
      <div className="fmx-pm-shotbox">
        <div className="fmx-pm-shotcanvas">
          <div className="fmx-pm-shotpitch" aria-hidden="true" dangerouslySetInnerHTML={{ __html: SHOT_PITCH_305_SVG }} />
          <svg viewBox="0 0 305 146" className="fmx-pm-shotoverlay" aria-hidden="true">
            {shots.map((s, i) => {
              const pt = shotPoint(s);
              const c = s.teamColor || player.color;
              const isSel = i === sel;
              const fill = s.isGoal ? c : (s.onTarget ? hexRgba(c, 0.5) : 'none');
              const e = shotLineEnd(s);
              const ddx = e.x - pt.cx;
              const ddy = e.y - pt.cy;
              const ll = Math.hypot(ddx, ddy) || 1;
              const visible = isSel || s.onTarget || s.isGoal;
              return (
                <g key={i} onClick={() => setSel(i)} style={{ cursor: 'pointer' }}>
                  {visible && (
                    <line
                      x1={pt.cx + (ddx / ll) * 7.2}
                      y1={pt.cy + (ddy / ll) * 7.2}
                      x2={e.x}
                      y2={e.y}
                      stroke={isSel ? 'red' : hexRgba(c, 0.55)}
                      strokeWidth={isSel ? 1.6 : 2}
                      strokeLinecap={isSel ? 'round' : undefined}
                    />
                  )}
                  <circle cx={pt.cx} cy={pt.cy} r={6.4} fill={fill} stroke={c} strokeWidth={1.6} />
                  {isSel && <circle cx={pt.cx} cy={pt.cy} r={9.6} fill="none" stroke="red" strokeWidth={1.6} />}
                </g>
              );
            })}
          </svg>
        </div>
        <ul className="fmx-pm-shotmins">
          {shots.map((s, i) => (
            <li key={i}>
              <button
                type="button"
                className={`fmx-pm-shotmin${i === sel ? ' active' : ''}`}
                aria-pressed={i === sel}
                onClick={() => setSel(i)}
              >{s.minute}&apos;</button>
            </li>
          ))}
        </ul>
        <div className="fmx-pm-shotinfo-row">
          <div className="fmx-pm-shotinfo">
            <span className="fmx-pm-si-title">射门类型</span>
            <span className="fmx-pm-si-val">{zhShotType(active.shotType)}</span>
            <span className="fmx-pm-si-title">状况</span>
            <span className="fmx-pm-si-val">{zhSituation(active.situation)}</span>
            <span className="fmx-pm-si-title">比分</span>
            <span className="fmx-pm-si-val">{zhShotResult(active.result, active.isOwnGoal)}</span>
          </div>
          <div className="fmx-pm-goalwrap">
            <div className="fmx-pm-goal">
              <GoalNetSvg className="fmx-pm-net" />
              {active.onGoalShot && (
                <svg viewBox="0 0 2 0.68" className="fmx-pm-goal-shot" aria-hidden="true">
                  <circle
                    cx={active.onGoalShot.x}
                    cy={0.68 - active.onGoalShot.y}
                    r={0.08}
                    fill={col}
                    stroke="#333"
                    strokeWidth={0.03}
                    fillOpacity={0.5}
                  />
                </svg>
              )}
            </div>
            <div className="fmx-pm-xg">
              <span className="fmx-pm-xg-val">{active.xg}</span>
              <span className="fmx-pm-xg-title">xG</span>
              <span className="fmx-pm-xg-val">{active.xgot || '-'}</span>
              <span className="fmx-pm-xg-title">xGOT</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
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

  const heatSvg = useMemo(() => {
    if (!player.heatmapTemplate) return '';
    return player.heatmapTemplate.replace('{{circles__placeholder}}', player.heatmap || '');
  }, [player.heatmapTemplate, player.heatmap]);

  if (typeof document === 'undefined') return null;
  const top = player.groups.find((g) => g.title === 'Top stats') || player.groups[0];
  const topRows = top
    ? Object.entries(top.rows || {}).filter(([k, r]) =>
      !/^FotMob rating$/i.test(k) && k !== 'Shotmap' && !r?.hide && r && r.v !== null && r.v !== undefined && r.v !== '')
    : [];
  const otherGroups = player.groups.filter((g) => g.title !== 'Top stats' && g.title !== 'Shots');
  const touches = top?.rows?.['Touches']?.v;
  const playerLink = player.id ? `https://www.fotmob.com/zh-Hans/players/${player.id}` : '';

  const renderStatList = (rows: [string, { v: number | string | null; total: number | null }][]) => (
    <ul className="fmx-pm-stats">
      {rows.map(([k, r]) => (
        <li key={k}>
          <span>{zhPlayerStat(k)}</span>
          <b className="fmx-pm-statval">{fmtStatVal(r.v, r.total)}</b>
        </li>
      ))}
    </ul>
  );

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
              {player.img ? <img src={player.img} alt="" width={64} height={64} onError={playerImgFallback} /> : <span>{player.name.slice(0, 1)}</span>}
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
          <div className="fmx-pm-col fmx-pm-col-left">
            <section className="fmx-pm-statsec">
              <div className="fmx-pm-heat-head">
                <h3 className="fmx-pm-h3">热图</h3>
                {touches !== undefined && (
                  <span className="fmx-pm-touches">触球次数<b>{touches}</b></span>
                )}
              </div>
              <div className="fmx-pm-heatbox">
                <div className="fmx-pm-heat-arrows" aria-hidden="true"><IconHeatArrows /></div>
                <div className="fmx-pm-heatfield">
                  <svg width="105" height="68" viewBox="0 0 105 68" fill="none" className="fmx-pm-pitch105" aria-hidden="true"
                    dangerouslySetInnerHTML={{ __html: PITCH_105_SVG }} />
                  {heatSvg && (
                    <div className="fmx-pm-heatlayer" aria-hidden="true" dangerouslySetInnerHTML={{ __html: heatSvg }} />
                  )}
                </div>
                {!player.heatmap && <div className="fmx-pm-heat-empty">暂无热图数据</div>}
              </div>
            </section>
            <ShotMapSection key={player.id} player={player} />
            {player.marketValue ? (
              <div className="fmx-pm-touches fmx-pm-mv">
                <span className="fmx-pm-sec-title">转会价值</span>
                <b>{fmtMarketValue(player.marketValue)}</b>
              </div>
            ) : null}
          </div>

          <div className="fmx-pm-col fmx-pm-col-right">
            <section className="fmx-pm-statsec">
              <h3 className="fmx-pm-h3">重点数据</h3>
              {topRows.length > 0 ? renderStatList(topRows) : <div className="fmx-pm-empty">暂无球员数据</div>}
            </section>
            {otherGroups.map((g) => {
              const rows = Object.entries(g.rows || {}).filter(([, r]) => r && !r.hide && r.v !== null && r.v !== undefined);
              if (!rows.length) return null;
              return (
                <section className="fmx-pm-statsec" key={g.title}>
                  <h3 className="fmx-pm-h3">{zhGroup(g.title) === g.title ? g.title : zhGroup(g.title)}</h3>
                  {renderStatList(rows)}
                </section>
              );
            })}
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
