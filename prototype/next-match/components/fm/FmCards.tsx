import { useEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode, type SyntheticEvent } from 'react';
import { line, curveCatmullRom } from 'd3-shape';
import type { FmMatchData, FmPlayer, FmEventRow, FmPlayerStatRow, FmUnavailable } from '../../lib/fmMatch';
import { BASE } from '../../lib/fmBase';
import { fmtMarketValue, zhPlayerStat } from '../../lib/fmZh';
import { fmTabHref } from './FmShell';
import { useFmTab } from './FmTabContext';
import { IconMomentumBall, IconEventCard, IconEventGoal, IconEventSub, IconCoachCard } from './FmIcons';
import FmPlayerModal, { buildModalPlayer, type FmModalPlayer } from './FmPlayerModal';

/* ---------------- 公共小图标 ---------------- */
const IconChevron = ({ dir = 'down' }: { dir?: 'down' | 'right' }) => (
  <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ transform: dir === 'right' ? 'rotate(-90deg)' : undefined }}>
    <path d="M6 9l6 6 6-6" />
  </svg>
);
const IconPin = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
    <path d="M7.99984 1.33344C5.15395 1.33344 2.5791 3.51528 2.5791 6.8897C2.5791 9.04444 4.2392 11.5786 7.55263 14.4991C7.81012 14.7227 8.19635 14.7227 8.45383 14.4991C11.7605 11.5786 13.4206 9.04444 13.4206 6.8897C13.4206 3.51528 10.8457 1.33344 7.99984 1.33344ZM7.99984 8.10936C7.25449 8.10936 6.64466 7.49953 6.64466 6.75418C6.64466 6.00883 7.25449 5.39899 7.99984 5.39899C8.7452 5.39899 9.35503 6.00883 9.35503 6.75418C9.35503 7.49953 8.7452 8.10936 7.99984 8.10936Z" fill="#222222" />
  </svg>
);
const IconStadium = () => (
  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M4 20V9a2 2 0 012-2h12a2 2 0 012 2v11" /><path d="M2 20h20M8 2v5M16 2v5M9 14h6" />
  </svg>
);
const IconPeople = () => (
  <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
    <g><g>
      <path fill="#333" d="M820.944 534.676a2.48 2.48 0 0 0 2.527 0 2.606 2.606 0 0 0 .9-.914 2.385 2.385 0 0 0 .335-1.244 2.445 2.445 0 0 0-.335-1.261 2.581 2.581 0 0 0-.9-.914 2.481 2.481 0 0 0-2.527 0 2.623 2.623 0 0 0-.9.914 2.447 2.447 0 0 0-.335 1.261 2.422 2.422 0 0 0 .335 1.255 2.578 2.578 0 0 0 .9.903z" transform="translate(-809.8 -529.997)" />
      <path fill="#333" d="M828.388 545.461v-6.994q0-.436.357-.436t.356.436v5.121a1.143 1.143 0 0 0 .3.842 1.106 1.106 0 0 0 1.5 0 1.141 1.141 0 0 0 .3-.842v-5.255a3.851 3.851 0 0 0-1.429-3.229 8.255 8.255 0 0 0-8.307 0 3.85 3.85 0 0 0-1.441 3.231v4.832l-3.29-1.93a2.006 2.006 0 0 1 .205-.463 3.476 3.476 0 0 1 .46-.631q.249-.267.512-.506t.51-.5a3.161 3.161 0 0 0 .448-.6 2.7 2.7 0 0 0 .235-.489 1.856 1.856 0 0 0 .079-.375.625.625 0 0 0-.053-.32.577.577 0 0 0-.25-.251l-2.638-1.523a.261.261 0 0 0-.235-.023.363.363 0 0 0-.19.169 1.4 1.4 0 0 0-.119.328 2.326 2.326 0 0 1-.247.547 3.152 3.152 0 0 1-.445.6q-.247.26-.509.5c-.175.161-.346.33-.513.509a3.406 3.406 0 0 0-.46.629 2.745 2.745 0 0 0-.234.486 1.852 1.852 0 0 0-.078.375.637.637 0 0 0 .043.315.545.545 0 0 0 .242.248l6.612 3.817a1.144 1.144 0 0 0 .2.35 1.117 1.117 0 0 0 1.514 0 1.142 1.142 0 0 0 .3-.842v-5.121q0-.436.357-.436t.356.436v6.994z" transform="translate(-813.204 -527.92)" />
    </g></g>
  </svg>
);
const IconSurface = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
    <path d="M13.0535 2.05333L2.10021 13.0067C2.16021 13.2333 2.28021 13.44 2.44021 13.6067C2.60688 13.7667 2.81354 13.8867 3.04021 13.9467L14.0002 2.99333C13.8735 2.53333 13.5135 2.17333 13.0535 2.05333ZM7.96688 2L2.04688 7.92V9.80667L9.85354 2H7.96688ZM3.38021 2C2.64688 2 2.04688 2.6 2.04688 3.33333V4.66667L4.71354 2H3.38021ZM12.7135 14C13.0802 14 13.4135 13.8533 13.6535 13.6067C13.9002 13.3667 14.0469 13.0333 14.0469 12.6667V11.3333L11.3802 14H12.7135ZM6.24021 14H8.12687L14.0469 8.08V6.19333L6.24021 14Z" fill="#222222" />
  </svg>
);
const IconTemp = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
    <path d="M8.01021 16C5.79064 16 4 14.2107 4 11.9636C4 10.847 4.41532 9.85522 5.23915 9.09233C5.38213 8.96055 5.40255 8.88427 5.40255 8.69701V2.84352C5.40255 1.14434 6.45787 0 8.01021 0C9.54894 0 10.5974 1.14434 10.5974 2.84352V8.69701C10.5974 8.88427 10.6247 8.95362 10.7609 9.09233C11.5711 9.87603 12 10.847 12 11.9636C12 14.2107 10.2094 16 8.01021 16ZM8.01021 14.495C9.39234 14.495 10.5157 13.3437 10.5157 11.922C10.5157 11.0273 10.1072 10.2852 9.39234 9.80668C9.18809 9.66797 9.10638 9.54313 9.10638 9.26571V2.89207C9.10638 2.06675 8.65702 1.51192 8.01021 1.51192C7.34979 1.51192 6.89362 2.06675 6.89362 2.89207V9.26571C6.89362 9.54313 6.81872 9.66797 6.60766 9.80668C5.89957 10.2852 5.48426 11.0273 5.48426 11.922C5.48426 13.3437 6.61447 14.495 8.01021 14.495ZM8.0034 3.35674C7.75149 3.35674 7.54723 3.14868 7.54723 2.89207C7.54723 2.63546 7.75149 2.42739 8.0034 2.42739C8.25532 2.42739 8.45957 2.63546 8.45957 2.89207C8.45957 3.14868 8.25532 3.35674 8.0034 3.35674ZM8.0034 4.9935C7.75149 4.9935 7.54723 4.78544 7.54723 4.52883C7.54723 4.27222 7.75149 4.06415 8.0034 4.06415C8.25532 4.06415 8.45957 4.27222 8.45957 4.52883C8.45957 4.78544 8.25532 4.9935 8.0034 4.9935ZM8.0034 6.63026C7.75149 6.63026 7.54723 6.42219 7.54723 6.16558C7.54723 5.90897 7.75149 5.70091 8.0034 5.70091C8.25532 5.70091 8.45957 5.90897 8.45957 6.16558C8.45957 6.42219 8.25532 6.63026 8.0034 6.63026ZM8.0034 13.5587C7.1183 13.5587 6.4034 12.8305 6.4034 11.922C6.4034 11.2909 6.75064 10.7707 7.26128 10.4863C7.47234 10.3684 7.54723 10.2852 7.54723 9.95925V7.80234C7.54723 7.55267 7.75149 7.33767 8.0034 7.33767C8.25532 7.33767 8.45957 7.55267 8.45957 7.80234V9.95925C8.45957 10.2852 8.52766 10.3684 8.74553 10.4863C9.25617 10.7707 9.6034 11.2909 9.6034 11.922C9.6034 12.8305 8.88851 13.5587 8.0034 13.5587Z" fill="#333333" />
  </svg>
);
const IconWeather = ({ kind }: { kind?: string }) => kind === 'cloud' ? (
  <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
    <path d="M5.20898 19.9746C3.37207 18.9326 2.56641 17.332 2.56641 15.5811C2.56641 13.3789 4.02734 11.4883 6.11133 10.8867C6.46582 8.1582 8.80762 6.03125 11.6113 6.03125C13.3623 6.03125 14.877 6.77246 15.9619 8.2334C16.4023 8.09375 16.8428 8.01855 17.3262 8.01855C18.9053 8.01855 20.1729 8.75977 20.71 9.80176C18.5508 9.64062 16.7354 10.3496 15.6719 12.0146C15.3604 11.9824 15.0381 11.9395 14.7051 11.9395C12.2129 11.9395 9.97852 13.3682 9.18359 15.8818C7.23926 16.2148 5.63867 17.708 5.20898 19.9746ZM11.0635 25.9688C8.36719 25.9688 6.46582 24.0244 6.46582 21.4893C6.46582 19.2441 8.15234 17.375 10.3975 17.0957C10.8809 15.0762 12.7393 13.5938 14.8662 13.5938C15.2852 13.5938 15.6719 13.6475 16.0693 13.7441C17.0684 12.3477 18.6475 11.5312 20.4092 11.5312C23.2129 11.5312 25.5332 13.6582 25.8877 16.3867C27.9609 16.9883 29.4326 18.8896 29.4326 21.0918C29.4326 23.8525 27.3271 25.9688 24.3301 25.9688H11.0635Z" fill="#dedede" />
  </svg>
) : (
  <svg width="32" height="32" viewBox="0 0 24 24" aria-hidden="true">
    <path d="M20 14.5A8.5 8.5 0 019.5 4a8.5 8.5 0 1010.5 10.5z" fill="#dedede" />
  </svg>
);

/* ---------------- 赛后回顾 / Match review ---------------- */
export function FmReviewCard({ d }: { d: FmMatchData }) {
  if (!d.review) return null;
  return (
    <section className="fmx-card fmx-review">
      <div className="fmx-title-row"><h2 className="fmx-title">Match review</h2></div>
      <a className="fmx-review-link" href={d.review.href}>
        <div className="fmx-review-article">
          <div className="fmx-review-img">
            {d.review.img
              ? <img src={d.review.img} alt="" loading="lazy" />
              : <span className="fmx-review-img-ph" />}
          </div>
          <div className="fmx-review-text">
            <h3>{d.review.title}</h3>
            <p>{d.review.desc}</p>
          </div>
        </div>
      </a>
    </section>
  );
}

/* ---------------- 势头 + 顶部统计 ---------------- */
const MOM_W = 463;
const MOM_H = 248;
const MOM_PADX = MOM_W / 32;
const MOM_PLOT_W = MOM_W - MOM_PADX * 2;
const MOM_XA = 30; // X 轴高度
const MOM_BASE_Y = 96; // 零轴（value=0）：paddingTop 28 + 100/200*(plotH-28-54) = 96
const MOM_SCALE = 0.68; // 每 1 单位 = 0.68px（136px / 200 单位）

function MomentumChart({ d }: { d: FmMatchData }) {
  const pts = d.momentum;
  if (pts.length < 2) return <div className="fmx-momentum-chart empty" />;
  const n = pts.length;
  const xAt = (i: number) => MOM_PADX + (i * MOM_PLOT_W) / (n - 1);
  const yAt = (v: number) => MOM_BASE_Y - MOM_SCALE * v;
  const coords: [number, number][] = pts.map((p, i) => [xAt(i), yAt(p.value)]);
  const curve = line().curve(curveCatmullRom.alpha(0.5));
  const strokeD = curve(coords) || '';
  const areaD = `${strokeD}L${xAt(n - 1).toFixed(3)},${MOM_BASE_Y}L${xAt(0).toFixed(3)},${MOM_BASE_Y}Z`;
  const vals = pts.map((p) => p.value);
  const vmax = Math.max(...vals);
  const vmin = Math.min(...vals);
  const split = vmax - vmin !== 0 ? vmax / (vmax - vmin) : 0.5;
  const gid = `fmxSplit-${d.id.replace(/[^a-z0-9]/gi, '')}`;
  // 半场线：45'（有 45.5 则取 45.5）
  let htIdx = pts.findIndex((p) => p.minute === 45.5);
  if (htIdx < 0) htIdx = pts.findIndex((p) => p.minute === 45);
  if (htIdx < 0) htIdx = Math.min(n - 2, Math.round((n - 1) / 2));
  const htX = xAt(htIdx);
  // 进球图标（对齐目标站）：主队进球贴顶 y=0、客队进球贴底 y=174；常规进球为深色足球图标，乌龙球为红色足球图标
  const goals = d.events.filter((e) => e.kind === 'goal').map((e) => {
    let idx = pts.findIndex((p) => p.minute === e.minute);
    if (idx < 0) {
      let best = 0;
      let diff = Infinity;
      pts.forEach((p, i) => {
        const dd = Math.abs(p.minute - e.minute);
        if (dd < diff) { diff = dd; best = i; }
      });
      idx = best;
    }
    return {
      key: `${e.minute}-${e.primary}`,
      x: xAt(idx) - 9,
      y: e.side === 'home' ? 0 : 174,
      own: !!e.ownGoal,
    };
  });
  const tickStyle = { fontSize: 14, fontWeight: 700, fill: '#222', paintOrder: 'stroke' as const, stroke: '#fff', strokeWidth: 5, strokeLinejoin: 'round' as const };
  return (
    <div className="fmx-momentum-chart">
      <svg viewBox={`0 0 ${MOM_W} ${MOM_H}`} width="100%" height={MOM_H} preserveAspectRatio="none" role="img" aria-label="比赛势头">
        <defs>
          <clipPath id={`${gid}-clip`}>
            <rect x={MOM_PADX} y="0" width={MOM_PLOT_W} height={MOM_H - MOM_XA} />
          </clipPath>
          <linearGradient id={gid} x1="0" y1="0" x2="0" y2="1">
            <stop offset={split} stopColor={d.home.color} stopOpacity={1} />
            <stop offset={split} stopColor={d.away.color} stopOpacity={1} />
          </linearGradient>
        </defs>
        <line x1={htX} y1="0" x2={htX} y2="192" stroke="#e8e8e8" strokeWidth="3" strokeDasharray="0.0001 9.6" strokeLinecap="round" />
        <g clipPath={`url(#${gid}-clip)`}>
          <path d={areaD} fill={`url(#${gid})`} fillOpacity={0.9} stroke="none" />
          <path d={strokeD} fill="none" stroke={`url(#${gid})`} strokeWidth="1" strokeOpacity={0.9} />
        </g>
        <line x1={MOM_PADX} y1={MOM_H - MOM_XA} x2={MOM_PADX + MOM_PLOT_W} y2={MOM_H - MOM_XA} stroke="#e8e8e8" strokeWidth="3" strokeDasharray="0.0001 9.54" strokeLinecap="round" />
        <text x={MOM_PADX} y="222" textAnchor="middle" {...tickStyle}>0&apos;</text>
        <text x={htX} y="222" textAnchor="middle" {...tickStyle}>半场</text>
        <text x={MOM_PADX + MOM_PLOT_W} y="222" textAnchor="middle" {...tickStyle}>全场</text>
        {goals.map((g) => (
          <g key={g.key} transform={`translate(${g.x},${g.y})`}>
            <IconMomentumBall color={g.own ? '#e10032' : '#222'} />
          </g>
        ))}
      </svg>
    </div>
  );
}

export function FmMomentumStatsCard({ d }: { d: FmMatchData }) {
  const goTab = useFmTab();
  if (!d.topRows.length) return null;
  const statRows = d.topRows;
  const [ph, pa] = d.possession;
  const total = ph + pa || 1;
  const hw = Math.round((ph / total) * 100);
  const aw = 100 - hw;
  const lead = (h: string, a: string): 'home' | 'away' | 'none' => {
    const nh = parseFloat(h);
    const na = parseFloat(a);
    if (!Number.isFinite(nh) || !Number.isFinite(na)) return 'none';
    if (nh > na) return 'home';
    if (na > nh) return 'away';
    return 'none';
  };
  return (
    <section className="fmx-card fmx-mom-card">
      <div className="fmx-mom-grid">
        <section className="fmx-momentum">
          <div className="fmx-title-row"><h2 className="fmx-title">比赛势头</h2></div>
          <MomentumChart d={d} />
        </section>
        <div className="fmx-topstats">
          <div className="fmx-stat-group">
            <div className="fmx-title-row"><h2 className="fmx-title">重点数据</h2></div>
            <ul className="fmx-stat-list">
              <li className="fmx-poss-row">
                <span className="fmx-stat-title">控球率</span>
                <div className="fmx-poss-bar">
                  <div className="fmx-poss-seg home" style={{ width: `${hw}%`, background: d.home.color }}>
                    <span>{ph}%</span>
                  </div>
                  <div className="fmx-poss-seg away" style={{ width: `${aw}%`, background: d.away.color }}>
                    <span>{pa}%</span>
                  </div>
                </div>
              </li>
              {statRows.map((r, i) => {
                const l = lead(r.stats[0], r.stats[1]);
                return (
                  <li className="fmx-stat-row" key={i}>
                    <div className="fmx-stat-box left">
                      <span className={`fmx-stat-pill${l === 'home' ? ' lead' : ''}`} style={l === 'home' ? { background: d.home.color } : undefined}>{r.stats[0]}</span>
                    </div>
                    <span className="fmx-stat-title center">{r.title}</span>
                    <div className="fmx-stat-box right">
                      <span className={`fmx-stat-pill${l === 'away' ? ' lead' : ''}`} style={l === 'away' ? { background: d.away.color } : undefined}>{r.stats[1]}</span>
                    </div>
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      </div>
      <a className="fmx-all-stats-btn" href={fmTabHref(d.id, 'stats')} onClick={(e) => { e.preventDefault(); goTab('stats'); }}>所有统计 <IconChevron dir="right" /></a>
    </section>
  );
}

/* ---------------- 事件时间线 ---------------- */
function EventIcon({ row }: { row: FmEventRow }) {
  if (row.kind === 'card') {
    const red = row.card === 'Red';
    return (
      <span className={`fmx-ev-ic fmx-ev-ic-card${red ? ' red' : ''}`}>
        <IconEventCard color={red ? '#e10032' : '#f6c700'} />
      </span>
    );
  }
  if (row.kind === 'goal') {
    return (
      <span className="fmx-ev-ic fmx-ev-ic-goal">
        <IconEventGoal color={row.ownGoal ? '#e10032' : '#222'} />
      </span>
    );
  }
  return (
    <span className="fmx-ev-ic fmx-ev-ic-sub">
      <IconEventSub />
    </span>
  );
}

export function FmEventsCard({ d }: { d: FmMatchData }) {
  if (!d.events.length) return null;
  return (
    <section className="fmx-card fmx-events">
      <div className="fmx-events-wrap">
        <div className="fmx-events-inner">
          <div className="fmx-title-row"><h2 className="fmx-title">事件</h2></div>
          {d.events.map((ev, i) => {
            if (ev.kind === 'half' || ev.kind === 'fulltime' || ev.kind === 'added') {
              return (
                <div className="fmx-ev-center-row" key={i}>
                  <span>{ev.primary}</span>
                </div>
              );
            }
            const side = ev.side;
            return (
              <div className={`fmx-ev-row ${side}`} id={`event-${ev.minute}`} key={i} data-event-min={ev.minute}>
                <div className="fmx-ev-col home">
                  {side === 'home' && (
                    <>
                      <div className="fmx-ev-text right">
                        <span className="fmx-ev-primary">
                          {ev.kind === 'sub'
                            ? <span className="fmx-sub-on">{ev.subOn}</span>
                            : ev.primary}
                        </span>
                        {ev.secondary && (
                          <span className="fmx-ev-secondary">
                            {ev.kind === 'sub' ? <span className="fmx-sub-off">{ev.secondary}</span> : ev.secondary}
                          </span>
                        )}
                      </div>
                      <span className="fmx-ev-icon"><EventIcon row={ev} /></span>
                    </>
                  )}
                </div>
                <div className="fmx-ev-time-col">
                  <span className="fmx-ev-clock">{ev.minuteLabel}</span>
                </div>
                <div className="fmx-ev-col away">
                  {side === 'away' && (
                    <>
                      <span className="fmx-ev-icon"><EventIcon row={ev} /></span>
                      <div className="fmx-ev-text left">
                        <span className="fmx-ev-primary">
                          {ev.kind === 'sub'
                            ? <span className="fmx-sub-on">{ev.subOn}</span>
                            : ev.primary}
                        </span>
                        {ev.secondary && (
                          <span className="fmx-ev-secondary">
                            {ev.kind === 'sub' ? <span className="fmx-sub-off">{ev.secondary}</span> : ev.secondary}
                          </span>
                        )}
                      </div>
                    </>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

/* ---------------- 首发阵容 ---------------- */
function ratingBg(r: string): string {
  const n = parseFloat(r);
  if (!Number.isFinite(n)) return '#717171';
  if (n >= 8.0) return '#14a0ff';
  if (n >= 7.0) return '#33c771';
  return '#f08022';
}

// 个别边缘球员 FotMob 没有可用头像（图片地址返回 403）；失败时换成本地内联轮廓，避免破图/空圆。
const PLAYER_FALLBACK = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect width="48" height="48" fill="#e5e5e5"/><circle cx="24" cy="18" r="8" fill="#a8a8a8"/><path d="M7 48c0-11 7-18 17-18s17 7 17 18" fill="#a8a8a8"/></svg>'
);
function playerImgFallback(e: SyntheticEvent<HTMLImageElement>) {
  const img = e.currentTarget;
  if (img.dataset.fallback === '1') return;
  img.dataset.fallback = '1';
  img.src = PLAYER_FALLBACK;
}

function PitchBadge({ kind }: { kind: 'subOff' | 'subIn' | 'goal' | 'assist' | 'yellow' | 'red' }) {
  if (kind === 'goal') {
    return (
      <span className="fmx-pbadge" role="img" aria-label="进球">
        <IconEventGoal color="#222" className="fmx-pbadge-svg" />
      </span>
    );
  }
  if (kind === 'assist') {
    return (
      <span className="fmx-pbadge" role="img" aria-label="助攻">
        <svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true">
          <path d="M2 11c2-4 4-5 8-5" stroke="#222" strokeWidth="1.6" fill="none" strokeLinecap="round" />
          <circle cx="10.6" cy="6" r="1.8" fill="none" stroke="#222" strokeWidth="1.4" />
        </svg>
      </span>
    );
  }
  if (kind === 'yellow' || kind === 'red') {
    return (
      <span className="fmx-pbadge" role="img" aria-label={kind === 'yellow' ? 'Yellow card' : 'Red card'}>
        <IconEventCard color={kind === 'yellow' ? '#f6c700' : '#e10032'} className="fmx-pbadge-svg" />
      </span>
    );
  }
  return (
    <span className="fmx-pbadge" role="img" aria-label={kind === 'subOff' ? '换下' : '换上'}>
      <svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true">
        <circle cx="7" cy="7" r="7" fill={kind === 'subOff' ? '#e10032' : '#009a5f'} />
        <path d={kind === 'subOff' ? 'M8.8 3.6L5.2 7l3.6 3.4' : 'M5.2 3.6L8.8 7l-3.6 3.4'} fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}

type LineupView = 'value' | 'age' | 'country' | 'stat' | null;
const STAT_CHIP_KEYS = ['FotMob rating', 'Goals', 'Assists', 'Total shots', 'Shots on target', 'Chances created', 'Accurate passes', 'Tackles', 'Clearances', 'Touches', 'Duels won', 'Saves'];

function fmtChipStat(row: FmPlayerStatRow | undefined): string {
  if (!row) return '';
  const v = row.v;
  if (v === null || v === undefined || v === '') return '';
  const num = Number(v);
  if (row.total !== null && row.total !== undefined && Number(row.total) > 0 && Number.isFinite(num)) {
    return `${num}/${row.total}`;
  }
  if (typeof v === 'number') {
    return Number.isInteger(v) ? String(v) : String(Number(v.toFixed(2)));
  }
  return String(v);
}

function PitchPlayer({
  p, side, view, statVal, onOpen,
}: {
  p: FmPlayer; side: 'home' | 'away'; view: LineupView; statVal: string; onOpen: (p: FmPlayer) => void;
}) {
  const subKind = p.subOff !== null ? 'subOff' : p.subIn !== null ? 'subIn' : null;
  const subTime = p.subOff !== null ? `${p.subOff}'` : p.subIn !== null ? `${p.subIn}'` : '';
  const hasBottom = p.goal || p.assist;
  const hasLeftBottom = p.assist && !p.goal;
  const valuePill = view === 'value' ? fmtMarketValue(p.marketValue) : view === 'age' ? (p.age !== null ? String(p.age) : '') : view === 'stat' ? statVal : '';
  const showRating = !view && p.rating;
  return (
    <div className={`fmx-pitch-player ${side}`}>
      <button type="button" className="fmx-pitch-player-link" onClick={() => onOpen(p)} aria-label={`查看 ${p.name} 详情`}>
        <div className="fmx-pitch-head">
          <span className="fmx-shirt">
            {p.img && <img className="fmx-face" src={p.img} alt="" width={40} height={40} loading="lazy" onError={playerImgFallback} />}
            <span className="fmx-shirt-num">{p.shirt || '–'}</span>
          </span>
          {showRating && <span className="fmx-pitch-rating" style={{ background: ratingBg(p.rating) }}><span>{p.rating}</span></span>}
          {valuePill && <span className="fmx-pitch-info-pill">{valuePill}</span>}
          {view === 'country' && (
            p.countryFlag
              ? <span className="fmx-pitch-flag" title={p.country}><img src={p.countryFlag} alt="" width={16} height={16} loading="lazy" /></span>
              : <span className="fmx-pitch-flag fallback" title={p.country}>{p.country.slice(0, 3).toUpperCase()}</span>
          )}
          {subKind && (
            <span className="fmx-pitch-sub">
              <span className="fmx-pitch-subtime">{subTime}</span>
              <PitchBadge kind={subKind} />
            </span>
          )}
          {(p.yellow || p.red) && (
            <span className="fmx-pitch-card"><PitchBadge kind={p.red ? 'red' : 'yellow'} /></span>
          )}
          {hasBottom && (
            <span className={`fmx-pitch-badge ${hasLeftBottom ? 'left' : 'right'}`}>
              <PitchBadge kind={p.goal ? 'goal' : 'assist'} />
            </span>
          )}
        </div>
        <span className="fmx-pitch-name">{p.shirt && <span className="fmx-pitch-shirt">{p.shirt}</span>}{p.short}</span>
      </button>
    </div>
  );
}

function PitchHalf({
  players, side, formation, view, statOf, onOpen, label,
}: {
  players: FmPlayer[]; side: 'home' | 'away'; formation: string; view: LineupView;
  statOf: (p: FmPlayer) => string; onOpen: (p: FmPlayer) => void;
  label: ReactNode;
}) {
  return (
    <div className={`fmx-pitch-half ${side}`}>
      <div className="fmx-pitch-half-label">{label}</div>
      {players.map((p, i) => {
        // fotmob_details 的 x 为 0~1（对应本半场 0~0.5 全场），y 为纵向 0~1（自上而下）
        const x = p.x !== null ? p.x : (0.2 + (i % 4) * 0.2);
        const y = p.y !== null ? p.y : 0.2 + Math.floor(i / 4) * 0.2;
        return (
          <div key={p.id || i} className="fmx-pitch-slot"
            style={{ '--mx': side === 'home' ? x : 1 - x, '--my': y, '--mz': x } as CSSProperties}>
            <PitchPlayer p={p} side={side} view={view} statVal={statOf(p)} onOpen={onOpen} />
          </div>
        );
      })}
      <span className="sr-only">{formation}</span>
    </div>
  );
}

/** 仅手机端显示：目标站移动端是一整块竖版球场，上方主队、下方客队，两队相向排布。 */
function MobilePitchArt() {
  return (
    <div className="fmx-pitch-art" aria-hidden="true">
      <svg viewBox="0 0 364 1100" preserveAspectRatio="none">
        <g fill="none" stroke="#0d9f68" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
          <rect x="8" y="8" width="348" height="1084" rx="14" />
          <line x1="8" y1="550" x2="356" y2="550" />
          <circle cx="182" cy="550" r="54" />
          <rect x="70" y="8" width="224" height="150" rx="2" />
          <rect x="130" y="8" width="104" height="58" rx="2" />
          <path d="M 141 158 A 54 54 0 0 0 223 158" />
          <g transform="translate(0,1100) scale(1,-1)">
            <rect x="70" y="8" width="224" height="150" rx="2" />
            <rect x="130" y="8" width="104" height="58" rx="2" />
            <path d="M 141 158 A 54 54 0 0 0 223 158" />
          </g>
        </g>
        <circle cx="182" cy="550" r="3.5" fill="#0d9f68" />
        <circle cx="182" cy="98" r="3" fill="#0d9f68" />
        <circle cx="182" cy="1002" r="3" fill="#0d9f68" />
      </svg>
    </div>
  );
}

function BenchRow({
  p, view, statVal, onOpen,
}: { p: FmPlayer; view: LineupView; statVal: string; onOpen: (p: FmPlayer) => void }) {
  const active = p.subIn !== null;
  const valuePill = view === 'value' ? fmtMarketValue(p.marketValue) : view === 'age' ? (p.age !== null ? String(p.age) : '') : view === 'stat' ? statVal : '';
  const posText = p.usualPos || p.position;
  return (
    <li className="fmx-bench-row">
      <button type="button" className="fmx-bench-btn" onClick={() => onOpen(p)} aria-label={`查看 ${p.name} 详情`}>
        <div className="fmx-bench-left">
          <span className="fmx-bench-avatar">
            {p.img ? <img src={p.img} alt="" width={32} height={32} loading="lazy" onError={playerImgFallback} /> : (p.name.slice(0, 1) || '')}
          </span>
          {view === 'country' && p.countryFlag && (
            <span className="fmx-bench-flag" title={p.country}><img src={p.countryFlag} alt="" width={14} height={14} loading="lazy" /></span>
          )}
          {valuePill
            ? <span className="fmx-bench-pill">{valuePill}</span>
            : (active && p.rating ? <span className="fmx-bench-rating" style={{ background: ratingBg(p.rating) }}><span>{p.rating}</span></span> : null)}
          <span className="fmx-bench-shirt">{p.shirt}</span>
          <div className="fmx-bench-text">
            <span className="fmx-bench-name">{p.name}</span>
            {posText && <span className="fmx-bench-pos">{posText}</span>}
          </div>
        </div>
        {active && (
          <div className="fmx-bench-sub">
            <span className="fmx-bench-subtime">{p.subIn}&apos;</span>
            <PitchBadge kind="subIn" />
          </div>
        )}
      </button>
    </li>
  );
}

function UnavailableRow({ u }: { u: FmUnavailable }) {
  return (
    <li className="fmx-unavail-row">
      <span className="fmx-unavail-avatar">
        {u.img ? <img src={u.img} alt="" width={32} height={32} loading="lazy" /> : (u.name.slice(0, 1) || '')}
      </span>
      <div className="fmx-unavail-text">
        <span className="fmx-unavail-name">{u.name}</span>
        {u.sub && <span className="fmx-unavail-sub">{u.sub}</span>}
      </div>
    </li>
  );
}

function UnavailableCard({ home, away }: { home: FmUnavailable[]; away: FmUnavailable[] }) {
  if (!home.length && !away.length) return null;
  return (
    <section className="fmx-card fmx-unavail">
      <div className="fmx-unavail-head"><h2 className="fmx-title">受伤及禁赛球员</h2></div>
      <div className="fmx-unavail-cols">
        <ul className="fmx-unavail-col">
          {home.map((u) => <UnavailableRow key={u.id || u.name} u={u} />)}
        </ul>
        <ul className="fmx-unavail-col">
          {away.map((u) => <UnavailableRow key={u.id || u.name} u={u} />)}
        </ul>
      </div>
    </section>
  );
}

export function FmLineupCard({ d, full = false }: { d: FmMatchData; full?: boolean }) {
  const lu = d.lineup;
  const [view, setView] = useState<LineupView>(null);
  const [statKey, setStatKey] = useState<string>('Goals');
  const [menuOpen, setMenuOpen] = useState(false);
  const [modal, setModal] = useState<{ idx: number } | null>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const allPlayers = useMemo(() => {
    if (!lu) return [];
    return [...lu.home.starters, ...lu.away.starters, ...lu.home.subs, ...lu.away.subs];
  }, [lu]);

  const statMap = useMemo(() => {
    const m = new Map<string, Record<string, FmPlayerStatRow>>();
    for (const p of allPlayers) {
      const st = d.playerStats.find((x) => x.id === p.id) || d.playerStats.find((x) => x.name === p.name);
      const rows: Record<string, FmPlayerStatRow> = {};
      if (st) for (const g of st.groups) Object.assign(rows, g.rows || {});
      m.set(p.id, rows);
    }
    return m;
  }, [allPlayers, d.playerStats]);

  const statOptions = useMemo(() => {
    const present = STAT_CHIP_KEYS.filter((k) => allPlayers.some((p) => {
      const r = statMap.get(p.id)?.[k];
      return r && r.v !== null && r.v !== undefined && r.v !== '';
    }));
    return present.length ? present : STAT_CHIP_KEYS.slice(0, 6);
  }, [allPlayers, statMap]);

  useEffect(() => {
    if (!menuOpen) return;
    const onDoc = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenuOpen(false);
    };
    document.addEventListener('mousedown', onDoc);
    return () => document.removeEventListener('mousedown', onDoc);
  }, [menuOpen]);

  if (!lu) return null;
  const homeStarters = lu.home.starters;
  const awayStarters = lu.away.starters;

  const statOf = (p: FmPlayer) => {
    if (view !== 'stat') return '';
    const rows = statMap.get(p.id);
    const row = rows?.[statKey];
    if (!row) return '';
    if (statKey === 'FotMob rating') {
      const n = Number(row.v);
      return Number.isFinite(n) ? n.toFixed(1) : '';
    }
    return fmtChipStat(row);
  };

  const teamAgg = (side: 'home' | 'away'): string | null => {
    const arr = lu[side].starters;
    if (view === 'value') {
      const sum = arr.reduce((s, p) => s + (p.marketValue || 0), 0);
      return sum > 0 ? fmtMarketValue(sum) : lu[side].rating;
    }
    if (view === 'age') {
      const ages = arr.map((p) => p.age).filter((x): x is number => x !== null);
      if (!ages.length) return lu[side].rating;
      return (ages.reduce((a, b) => a + b, 0) / ages.length).toFixed(1);
    }
    return null;
  };

  const openPlayer = (p: FmPlayer) => {
    const idx = allPlayers.findIndex((x) => x.id === p.id);
    setModal({ idx: idx >= 0 ? idx : 0 });
  };
  const preview = modal && allPlayers[modal.idx];
  const modalPlayer: FmModalPlayer | null = preview ? buildModalPlayer(d, preview) : null;
  const stepModal = (dir: number) => {
    if (!modal || !allPlayers.length) return;
    setModal({ idx: (modal.idx + dir + allPlayers.length) % allPlayers.length });
  };

  return (
    <section className="fmx-card fmx-lineup">
      <div className="fmx-lu-head">
        <header className="fmx-lu-title">
          <div className="fmx-lu-team home">
            <span className="fmx-lu-rating" style={{ background: ratingBg(lu.home.rating) }}>{teamAgg('home') ?? lu.home.rating}</span>
            <a className="fmx-lu-team-link" href="#">
              {d.home.crest && <img className="fmx-lu-crest" src={d.home.crest} alt="" width={28} height={28} loading="lazy" />}
              <h2><span>{d.home.nameCn || d.home.name}</span></h2>
            </a>
            <span className="fmx-lu-formation">{lu.home.formation}</span>
          </div>
          <div className="fmx-lu-title-mid" />
          <div className="fmx-lu-team away">
            <span className="fmx-lu-rating" style={{ background: ratingBg(lu.away.rating) }}>{teamAgg('away') ?? lu.away.rating}</span>
            <a className="fmx-lu-team-link" href="#">
              {d.away.crest && <img className="fmx-lu-crest" src={d.away.crest} alt="" width={28} height={28} loading="lazy" />}
              <h2><span>{d.away.nameCn || d.away.name}</span></h2>
            </a>
            <span className="fmx-lu-formation">{lu.away.formation}</span>
          </div>
        </header>
        <div className="fmx-lu-filters" ref={menuRef}>
          <button type="button" className={`fmx-lu-chip${view === 'value' ? ' active' : ''}`} aria-pressed={view === 'value'} onClick={() => setView((v) => (v === 'value' ? null : 'value'))}>转会价值</button>
          <button type="button" className={`fmx-lu-chip${view === 'age' ? ' active' : ''}`} aria-pressed={view === 'age'} onClick={() => setView((v) => (v === 'age' ? null : 'age'))}>年龄</button>
          <button type="button" className={`fmx-lu-chip${view === 'country' ? ' active' : ''}`} aria-pressed={view === 'country'} onClick={() => setView((v) => (v === 'country' ? null : 'country'))}>国家</button>
          <div className="fmx-lu-statfilter">
            <button
              type="button"
              className={`fmx-lu-chip fmx-lu-chip-stat${view === 'stat' || menuOpen ? ' active' : ''}`}
              aria-haspopup="menu"
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen((o) => !o)}
            >技术统计 <IconChevron dir={menuOpen ? 'down' : 'down'} /></button>
            {menuOpen && (
              <ul className="fmx-lu-menu" role="menu" aria-label="技术统计指标">
                {statOptions.map((k) => (
                  <li key={k} role="none">
                    <button
                      type="button"
                      role="menuitemradio"
                      aria-checked={view === 'stat' && statKey === k}
                      className={`fmx-lu-menu-item${view === 'stat' && statKey === k ? ' active' : ''}`}
                      onClick={() => { setStatKey(k); setView('stat'); setMenuOpen(false); }}
                    >{zhPlayerStat(k)}</button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
      <section className="fmx-pitch">
        <span className="fmx-pitch-goal left" aria-hidden="true">
          <svg width="276" height="154" viewBox="0 0 316 174" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g fill="#0d9f68" transform="translate(84.168)">
              <path d="M57 0h5.907v50.136a5.92 5.92 0 0 0 5.907 5.9H192.85a5.92 5.92 0 0 0 5.907-5.9V0h5.907v50.136a11.84 11.84 0 0 1-11.813 11.8H68.813A11.84 11.84 0 0 1 57 50.136z" transform="translate(-57)" />
            </g>
            <path fill="#0d9f68" d="M11.813 150.407h90.813a76.778 76.778 0 0 0 110.748 0h90.813A11.839 11.839 0 0 0 316 138.61V0h-5.906v138.61a5.92 5.92 0 0 1-5.907 5.9H11.813a5.92 5.92 0 0 1-5.907-5.9V0H0v138.61a11.84 11.84 0 0 0 11.813 11.797zm193 0a70.761 70.761 0 0 1-93.619 0z" />
          </svg>
        </span>
        <div className="fmx-pitch-mid" aria-hidden="true" />
        <span className="fmx-pitch-goal right" aria-hidden="true">
          <svg width="276" height="154" viewBox="0 0 316 174" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g fill="#0d9f68" transform="translate(84.168)">
              <path d="M57 0h5.907v50.136a5.92 5.92 0 0 0 5.907 5.9H192.85a5.92 5.92 0 0 0 5.907-5.9V0h5.907v50.136a11.84 11.84 0 0 1-11.813 11.8H68.813A11.84 11.84 0 0 1 57 50.136z" transform="translate(-57)" />
            </g>
            <path fill="#0d9f68" d="M11.813 150.407h90.813a76.778 76.778 0 0 0 110.748 0h90.813A11.839 11.839 0 0 0 316 138.61V0h-5.906v138.61a5.92 5.92 0 0 1-5.907 5.9H11.813a5.92 5.92 0 0 1-5.907-5.9V0H0v138.61a11.84 11.84 0 0 0 11.813 11.797zm193 0a70.761 70.761 0 0 1-93.619 0z" />
          </svg>
        </span>
        <MobilePitchArt />
        <PitchHalf players={homeStarters} side="home" formation={lu.home.formation} view={view} statOf={statOf} onOpen={openPlayer}
          label={<>
            {d.home.crest && <img className="fmx-pitch-half-crest" src={d.home.crest} alt="" width={20} height={20} loading="lazy" />}
            <span className="fmx-pitch-half-name">{d.home.nameCn || d.home.name}</span>
            <span className="fmx-pitch-half-formation">{lu.home.formation}</span>
            <span className="fmx-pitch-half-rating" style={{ background: ratingBg(lu.home.rating) }}>{lu.home.rating}</span>
          </>} />
        <PitchHalf players={awayStarters} side="away" formation={lu.away.formation} view={view} statOf={statOf} onOpen={openPlayer}
          label={<>
            {d.away.crest && <img className="fmx-pitch-half-crest" src={d.away.crest} alt="" width={20} height={20} loading="lazy" />}
            <span className="fmx-pitch-half-name">{d.away.nameCn || d.away.name}</span>
            <span className="fmx-pitch-half-formation">{lu.away.formation}</span>
            <span className="fmx-pitch-half-rating" style={{ background: ratingBg(lu.away.rating) }}>{lu.away.rating}</span>
          </>} />
      </section>
      <div className="fmx-coach-row">
        <div className="fmx-coach home">
          <span className="fmx-coach-avatar">
            {lu.home.coach.img ? <img src={lu.home.coach.img} alt="" width={50} height={50} loading="lazy" /> : (lu.home.coach.name.slice(0, 1) || '')}
          </span>
          <span className="fmx-coach-name">{lu.home.coach.name}</span>
          {(lu.home.coach.yellow || lu.home.coach.red) && (
            <span className="fmx-coach-card"><IconCoachCard color={lu.home.coach.red ? '#e10032' : '#fece2f'} /></span>
          )}
        </div>
        <span className="fmx-coach-label">教练</span>
        <div className="fmx-coach away">
          {(lu.away.coach.yellow || lu.away.coach.red) && (
            <span className="fmx-coach-card"><IconCoachCard color={lu.away.coach.red ? '#e10032' : '#fece2f'} /></span>
          )}
          <span className="fmx-coach-name">{lu.away.coach.name}</span>
          <span className="fmx-coach-avatar">
            {lu.away.coach.img ? <img src={lu.away.coach.img} alt="" width={50} height={50} loading="lazy" /> : (lu.away.coach.name.slice(0, 1) || '')}
          </span>
        </div>
      </div>
      {(() => {
        const homePlayed = lu.home.subs.filter((p) => p.subIn !== null);
        const awayPlayed = lu.away.subs.filter((p) => p.subIn !== null);
        const homeBench = lu.home.subs.filter((p) => p.subIn === null);
        const awayBench = lu.away.subs.filter((p) => p.subIn === null);
        const hPlayed = full ? homePlayed : homePlayed.slice(0, 5);
        const aPlayed = full ? awayPlayed : awayPlayed.slice(0, 5);
        const hasMore = homeBench.length > 0 || awayBench.length > 0 || lu.home.unavailable.length > 0 || lu.away.unavailable.length > 0;
        return (
          <>
            {(hPlayed.length > 0 || aPlayed.length > 0) && (
              <>
                <div className="fmx-title-row fmx-sub-title"><h2 className="fmx-title">替补球员</h2></div>
                <section className="fmx-benches">
                  <ul className="fmx-bench-col">
                    {hPlayed.map((p, i) => <BenchRow key={p.id || i} p={p} view={view} statVal={statOf(p)} onOpen={openPlayer} />)}
                  </ul>
                  <ul className="fmx-bench-col">
                    {aPlayed.map((p, i) => <BenchRow key={p.id || i} p={p} view={view} statVal={statOf(p)} onOpen={openPlayer} />)}
                  </ul>
                </section>
              </>
            )}
            {full && (homeBench.length > 0 || awayBench.length > 0) && (
              <>
                <div className="fmx-title-row fmx-sub-title"><h2 className="fmx-title">替补席</h2></div>
                <section className="fmx-benches">
                  <ul className="fmx-bench-col">
                    {homeBench.map((p, i) => <BenchRow key={p.id || i} p={p} view={view} statVal={statOf(p)} onOpen={openPlayer} />)}
                  </ul>
                  <ul className="fmx-bench-col">
                    {awayBench.map((p, i) => <BenchRow key={p.id || i} p={p} view={view} statVal={statOf(p)} onOpen={openPlayer} />)}
                  </ul>
                </section>
              </>
            )}
            {full && <UnavailableCard home={lu.home.unavailable} away={lu.away.unavailable} />}
            {!full && hasMore && (
              <button type="button" className="fmx-lu-expand">替补席 / 受伤及禁赛球员 <IconChevron /></button>
            )}
          </>
        );
      })()}
      {modalPlayer && (
        <FmPlayerModal
          player={modalPlayer}
          onClose={() => setModal(null)}
          onPrev={() => stepModal(-1)}
          onNext={() => stepModal(1)}
        />
      )}
    </section>
  );
}

/* ---------------- 近期战绩 Team form ---------------- */
export function FmTeamFormCard({ d }: { d: FmMatchData }) {
  const tf = d.teamForm;
  if (!tf || (!tf.home.length && !tf.away.length)) return null;
  const cls = (r: string) => (r === 'W' ? 'win' : r === 'L' ? 'loss' : 'draw');
  return (
    <section className="fmx-card fmx-teamform">
      <div className="fmx-title-row"><h2 className="fmx-title">球队状态</h2></div>
      <div className="fmx-teamform-grid">
        <ul className="fmx-form-list">
          {tf.home.map((r, i) => (
            <li key={i}>
              <a href="#" className="fmx-form-row">
                <span className="fmx-form-name left">{r.home}</span>
                <span className={`fmx-form-score ${cls(r.result)}`}>{r.score}</span>
                <span className="fmx-form-name right">{r.away}</span>
              </a>
            </li>
          ))}
        </ul>
        <ul className="fmx-form-list">
          {tf.away.map((r, i) => (
            <li key={i}>
              <a href="#" className="fmx-form-row">
                <span className="fmx-form-name left">{r.home}</span>
                <span className={`fmx-form-score ${cls(r.result)}`}>{r.score}</span>
                <span className="fmx-form-name right">{r.away}</span>
              </a>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

/* ---------------- 下一场 Next match ---------------- */
export function FmNextMatchCard({ d }: { d: FmMatchData }) {
  const cols = d.nextMatch;
  if (!cols || !cols.length) return null;
  return (
    <section className="fmx-card fmx-nextmatch">
      <div className="fmx-title-row"><h2 className="fmx-title">下一场比赛</h2></div>
      <div className="fmx-next-grid">
        {cols.map((c, i) => (
          <div className="fmx-next-col" key={i}>
            <div className="fmx-next-head">
              <a href="#" className="fmx-next-league">
                <span>{c.league}</span>
                {d.leagueIcon && <img className="fmx-next-league-icon" src={d.leagueIcon} alt="" width={24} height={24} loading="lazy" />}
              </a>
            </div>
            <a href="#" className="fmx-next-link">
              <div className="fmx-next-team">
                {c.homeCrest && <img src={c.homeCrest} alt="" width={32} height={32} />}
                <span className="fmx-next-tname">{c.home}</span>
              </div>
              <div className="fmx-next-status">
                <span className="fmx-next-date">{c.date}</span>
              </div>
              <div className="fmx-next-team">
                {c.awayCrest && <img src={c.awayCrest} alt="" width={32} height={32} />}
                <span className="fmx-next-tname">{c.away}</span>
              </div>
            </a>
          </div>
        ))}
      </div>
    </section>
  );
}

/* ---------------- 新闻 News ---------------- */
export function FmNewsCard({ d }: { d: FmMatchData }) {
  if (!d.news.length) return null;
  return (
    <section className="fmx-card fmx-news">
      <div className="fmx-title-row"><h2 className="fmx-title">新闻</h2></div>
      <div className="fmx-news-grid">
        {d.news.map((n, i) => (
          <a className="fmx-news-row" href={n.href} key={i}>
            <div className="fmx-news-text">
              <span className="fmx-news-title">{n.title}</span>
              <span className="fmx-news-meta"><span className="fmx-news-source">{n.source}</span><span className="fmx-news-time">{n.time ? ` · ${n.time}` : ''}</span></span>
            </div>
            <div className="fmx-news-img">
              {n.img ? <img src={n.img} alt="" loading="lazy" /> : <span className="fmx-news-img-ph" />}
            </div>
          </a>
        ))}
      </div>
    </section>
  );
}

/* ---------------- 关于比赛 About the match ---------------- */
export function FmAboutCard({ d }: { d: FmMatchData }) {
  const [aboutOpen, setAboutOpen] = useState(false);
  const dateLong = (() => {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d.day || '');
    if (!m) return d.dateText || '';
    try {
      return new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]), 12)).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' });
    } catch { return d.dateText || ''; }
  })();
  const home = d.home.name;
  const away = d.away.name;
  const league = d.leagueName || '';
  const venueTxt = d.venue ? ` at ${d.venue}` : '';
  const intro = `${home} faces ${away}${venueTxt} on ${dateLong}. This match is part of the ${league}. You can check the recent head-to-head encounters, as well as full H2H record on this page to see how ${home} and ${away} have fared against each other in the past. On FotMob, you can follow the ${home} vs ${away} live score with a full set of match features, including:`;
  const bullets = [
    'Live updates: Every goal, card, substitution and key moment instantly delivered on FotMob.',
    'Real-time extensive stats powered by Opta: Possession, shots, corners, big chances created, xG, momentum, and shot maps.',
  ];
  const extras: string[] = [];
  const lu = d.lineup;
  if (lu) {
    const fmt = (p: FmPlayer[]) => p.map((x) => x.name).join(', ');
    extras.push(`The lineups are: ${home} (${lu.home.formation}): ${fmt(lu.home.starters)}. ${away} (${lu.away.formation}): ${fmt(lu.away.starters)}.`);
  }
  if (d.referee?.name) extras.push(`The match is officiated by ${d.referee.name}.`);
  for (const ins of d.insights) {
    const t = ins.text.trim();
    if (t) extras.push(/[.!?]$/.test(t) ? t : `${t}.`);
  }
  const linkTerms = [home, away, league, 'FotMob'].filter(Boolean).sort((a, b) => b.length - a.length);
  const renderLinks = (text: string) => {
    const nodes: (string | JSX.Element)[] = [];
    let rest = text;
    let key = 0;
    while (rest.length) {
      let at = -1;
      let hit = '';
      for (const t of linkTerms) {
        const i = rest.indexOf(t);
        if (i >= 0 && (at < 0 || i < at)) { at = i; hit = t; }
      }
      if (at < 0) { nodes.push(rest); break; }
      if (at > 0) nodes.push(rest.slice(0, at));
      nodes.push(<a className="fmx-about-link" href="#" key={`l${key++}`}>{hit}</a>);
      rest = rest.slice(at + hit.length);
    }
    return nodes;
  };
  return (
    <section className="fmx-card fmx-about">
      <div className="fmx-title-row"><h2 className="fmx-title">关于比赛</h2></div>
      <div className={`fmx-about-clip${aboutOpen ? ' expanded' : ''}`}>
        <div className="fmx-about-body">
          <p>{renderLinks(intro)}</p>
          <ul className="fmx-about-bullets">
            {bullets.map((b, i) => (
              <li key={i}><p>{b}</p></li>
            ))}
          </ul>
          {extras.map((t, i) => <p key={`x${i}`}>{t}</p>)}
        </div>
      </div>
      <div className="fmx-about-btn-wrap">
        <button type="button" className="fmx-about-btn" aria-expanded={aboutOpen}
          onClick={() => setAboutOpen((v) => !v)}>{aboutOpen ? '收起' : '展开'}</button>
      </div>
    </section>
  );
}

export { IconPin, IconStadium, IconPeople, IconSurface, IconTemp, IconWeather };
export { BASE };
