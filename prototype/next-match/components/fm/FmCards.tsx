import { line, curveCatmullRom } from 'd3-shape';
import type { FmMatchData, FmPlayer, FmEventRow } from '../../lib/fmMatch';
import { BASE } from '../../lib/fmMatch';

/* ---------------- 公共小图标 ---------------- */
const IconChevron = ({ dir = 'down' }: { dir?: 'down' | 'right' }) => (
  <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ transform: dir === 'right' ? 'rotate(-90deg)' : undefined }}>
    <path d="M6 9l6 6 6-6" />
  </svg>
);
const IconPin = () => (
  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z" /><circle cx="12" cy="10" r="2.4" />
  </svg>
);
const IconStadium = () => (
  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M4 20V9a2 2 0 012-2h12a2 2 0 012 2v11" /><path d="M2 20h20M8 2v5M16 2v5M9 14h6" />
  </svg>
);
const IconPeople = () => (
  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <circle cx="9" cy="8" r="3" /><path d="M3 20c0-3 2.7-5 6-5s6 2 6 5" /><path d="M16 7a3 3 0 010 6M18 20c0-2.2-1-4-3-4.8" />
  </svg>
);
const IconSurface = () => (
  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M4 7l16-3M4 13l16-3M4 19l16-3M7 4v16M12 3v16M17 2v16" />
  </svg>
);
const IconTemp = () => (
  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M14 14.5V5a2 2 0 10-4 0v9.5a4 4 0 104 0z" />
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
  // 进球图标：主队进球在顶部，客队进球在底部
  const goals = d.events.filter((e) => e.kind === 'goal').map((e) => {
    const own = !!e.ownGoal;
    const homeGoal = e.side === 'home' ? !own : own;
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
    return { key: `${e.minute}-${e.primary}`, x: xAt(idx) - 9, y: homeGoal ? 0 : 174, homeGoal };
  });
  const tickStyle = { fontSize: 14, fontWeight: 700, fill: '#222', paintOrder: 'stroke' as const, stroke: '#fff', strokeWidth: 5, strokeLinejoin: 'round' as const };
  return (
    <div className="fmx-momentum-chart">
      <svg viewBox={`0 0 ${MOM_W} ${MOM_H}`} width="100%" height={MOM_H} preserveAspectRatio="none" role="img" aria-label="Momentum">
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
        <text x={htX} y="222" textAnchor="middle" {...tickStyle}>HT</text>
        <text x={MOM_PADX + MOM_PLOT_W} y="222" textAnchor="middle" {...tickStyle}>FT</text>
        {goals.map((g) => (
          <g key={g.key} transform={`translate(${g.x},${g.y})`}>
            <circle cx="9" cy="9" r="9" fill="#fff" />
            <circle cx="9" cy="9" r="7.2" fill={g.homeGoal ? '#222' : '#e55e5b'} />
            <path d="M9 5.2l2.4 1.7-.9 2.8H7.5L6.6 6.9z" fill="#fff" />
            <path d="M9 2.3v2.9M13.3 5.2l-1.9 1.6M12.5 12.4l-1.1-2.7M5.5 12.4l1.1-2.7M4.7 5.2l1.9 1.6" stroke="#fff" strokeWidth="1" fill="none" strokeLinecap="round" />
          </g>
        ))}
      </svg>
    </div>
  );
}

export function FmMomentumStatsCard({ d }: { d: FmMatchData }) {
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
          <div className="fmx-title-row"><h2 className="fmx-title">Momentum</h2></div>
          <MomentumChart d={d} />
        </section>
        <div className="fmx-topstats">
          <div className="fmx-stat-group">
            <div className="fmx-title-row"><h2 className="fmx-title">Top stats</h2></div>
            <ul className="fmx-stat-list">
              <li className="fmx-poss-row">
                <span className="fmx-stat-title">Ball possession</span>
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
      <button type="button" className="fmx-all-stats-btn">All stats <IconChevron dir="right" /></button>
    </section>
  );
}

export function FmAllStatsPanel({ d }: { d: FmMatchData }) {
  return (
    <section className="fmx-card fmx-allstats">
      <div className="fmx-title-row"><h2 className="fmx-title">Stats</h2></div>
      <div className="fmx-allstats-body">
        {d.allStats.map((g, gi) => (
          <div className="fmx-allstats-group" key={gi}>
            <h3>{g.title}</h3>
            <ul>
              {g.rows.map((r, i) => (
                <li key={i}>
                  <span className="v">{r.stats[0]}</span>
                  <span className="t">{r.title}</span>
                  <span className="v">{r.stats[1]}</span>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}

/* ---------------- 事件时间线 ---------------- */
function EventIcon({ row }: { row: FmEventRow }) {
  if (row.kind === 'card') {
    const red = row.card === 'Red';
    return (
      <svg viewBox="0 0 24 24" width="22" height="26" aria-hidden="true">
        <rect x="6" y="2" width="12" height="20" rx="2" fill={red ? '#e10032' : '#f6c700'} />
      </svg>
    );
  }
  if (row.kind === 'goal') {
    return (
      <svg viewBox="0 0 26 26" width="24" height="24" aria-hidden="true">
        <circle cx="13" cy="13" r="10" fill="#fff" stroke="#222" strokeWidth="1.6" />
        <path d="M13 6.5l3.6 2.6-1.4 4.2h-4.4L9.4 9.1z" fill="#222" />
        <path d="M13 6.5V3.2M16.6 9.1l3-1.4M15.2 13.3l2 3.2M10.8 13.3l-2 3.2M9.4 9.1l-3-1.4" stroke="#222" strokeWidth="1.2" fill="none" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
      <path d="M7 17l10-10M17 7h-6M17 7v6" fill="none" stroke="#009a5f" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M17 17L7 7M7 7h6M7 7v6" fill="none" stroke="#e10032" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function FmEventsCard({ d }: { d: FmMatchData }) {
  if (!d.events.length) return null;
  return (
    <section className="fmx-card fmx-events">
      <div className="fmx-events-wrap">
        <div className="fmx-events-inner">
          <div className="fmx-title-row"><h2 className="fmx-title">Events</h2></div>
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

function PitchBadge({ kind }: { kind: 'subOff' | 'subIn' | 'goal' | 'assist' | 'yellow' | 'red' }) {
  if (kind === 'goal') {
    return (
      <span className="fmx-pbadge" role="img" aria-label="Goal">
        <svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true">
          <circle cx="7" cy="7" r="5.4" fill="#222" />
          <path d="M7 4l1.8 1.3-.7 2.1H5.9L5.2 5.3z" fill="#fff" />
          <path d="M7 1.7v1.6M10.3 4l-1.5 1.2M9.7 10.4l-.9-2M4.3 10.4l.9-2M3.7 4l1.5 1.2" stroke="#fff" strokeWidth="0.9" fill="none" />
        </svg>
      </span>
    );
  }
  if (kind === 'assist') {
    return (
      <span className="fmx-pbadge" role="img" aria-label="Assist">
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
        <svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true">
          <rect x="4" y="1.5" width="6" height="11" rx="1" fill={kind === 'yellow' ? '#f6c700' : '#e10032'} />
        </svg>
      </span>
    );
  }
  return (
    <span className="fmx-pbadge" role="img" aria-label={kind === 'subOff' ? 'Subbed off' : 'Subbed in'}>
      <svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
        <circle cx="6" cy="6" r="6" fill={kind === 'subOff' ? '#e10032' : '#009a5f'} />
        <path d={kind === 'subOff' ? 'M7.6 3.2L4.4 6l3.2 2.8' : 'M4.4 3.2L7.6 6l-3.2 2.8'} fill="none" stroke="#fff" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}

function PitchPlayer({ p, side }: { p: FmPlayer; side: 'home' | 'away' }) {
  const subKind = p.subOff !== null ? 'subOff' : p.subIn !== null ? 'subIn' : null;
  const subTime = p.subOff !== null ? `${p.subOff}'` : p.subIn !== null ? `${p.subIn}'` : '';
  const hasBottom = p.goal || p.assist;
  const hasLeftBottom = p.assist && !p.goal;
  return (
    <div className={`fmx-pitch-player ${side}`}>
      <a href="#" className="fmx-pitch-player-link">
        <div className="fmx-pitch-head">
          <span className="fmx-shirt">
            {p.img && <img className="fmx-face" src={p.img} alt="" width={40} height={40} loading="lazy" />}
            <span className="fmx-shirt-num">{p.shirt || '–'}</span>
          </span>
          {p.rating && <span className="fmx-pitch-rating" style={{ background: ratingBg(p.rating) }}><span>{p.rating}</span></span>}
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
      </a>
    </div>
  );
}

function PitchHalf({ players, side, formation }: { players: FmPlayer[]; side: 'home' | 'away'; formation: string }) {
  return (
    <div className={`fmx-pitch-half ${side}`}>
      {players.map((p, i) => {
        // fotmob_details 的 x 为 0~1（对应本半场 0~0.5 全场），y 为纵向 0~1（自上而下）
        const x = p.x !== null ? p.x : (0.2 + (i % 4) * 0.2);
        const y = p.y !== null ? p.y : 0.2 + Math.floor(i / 4) * 0.2;
        const leftPct = side === 'home' ? x * 100 : (1 - x) * 100;
        return (
          <div key={p.id || i} className="fmx-pitch-slot" style={{ left: `${leftPct}%`, top: `${y * 100}%` }}>
            <PitchPlayer p={p} side={side} />
          </div>
        );
      })}
      <span className="sr-only">{formation}</span>
    </div>
  );
}

function BenchRow({ p }: { p: FmPlayer }) {
  const active = p.subIn !== null;
  return (
    <li className="fmx-bench-row">
      <div className="fmx-bench-left">
        <span className="fmx-bench-avatar">
          {p.img ? <img src={p.img} alt="" width={29} height={29} loading="lazy" /> : (p.name.slice(0, 1) || '')}
        </span>
        {p.rating ? <span className="fmx-bench-rating" style={{ background: ratingBg(p.rating) }}><span>{p.rating}</span></span> : <span className="fmx-bench-rating empty" />}
        <span className="fmx-bench-shirt">{p.shirt}</span>
        <div className="fmx-bench-text">
          <span className="fmx-bench-name">{p.name}</span>
          {p.position && <span className="fmx-bench-pos">{p.position}</span>}
        </div>
      </div>
      {active && (
        <div className="fmx-bench-sub">
          <span className="fmx-bench-subtime">{p.subIn}&apos;</span>
          <svg viewBox="0 0 18 18" width="18" height="18" aria-hidden="true">
            <circle cx="9" cy="9" r="8" fill="#fff" stroke="#00985f" strokeWidth="1.2" />
            <path d="M9 13V6M6 8.6L9 5.6l3 3" fill="none" stroke="#00985f" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
      )}
    </li>
  );
}

export function FmLineupCard({ d }: { d: FmMatchData }) {
  const lu = d.lineup;
  if (!lu) return null;
  const homeStarters = lu.home.starters;
  const awayStarters = lu.away.starters;
  return (
    <section className="fmx-card fmx-lineup">
      <div className="fmx-lu-head">
        <header className="fmx-lu-title">
          <div className="fmx-lu-team home">
            <span className="fmx-lu-rating" style={{ background: ratingBg(lu.home.rating) }}>{lu.home.rating}</span>
            <a className="fmx-lu-team-link" href="#">
              {d.home.crest && <img className="fmx-lu-crest" src={d.home.crest} alt="" width={28} height={28} loading="lazy" />}
              <h2><span>{d.home.name}</span></h2>
            </a>
            <span className="fmx-lu-formation">{lu.home.formation}</span>
          </div>
          <div className="fmx-lu-title-mid" />
          <div className="fmx-lu-team away">
            <span className="fmx-lu-rating" style={{ background: ratingBg(lu.away.rating) }}>{lu.away.rating}</span>
            <a className="fmx-lu-team-link" href="#">
              {d.away.crest && <img className="fmx-lu-crest" src={d.away.crest} alt="" width={28} height={28} loading="lazy" />}
              <h2><span>{d.away.name}</span></h2>
            </a>
            <span className="fmx-lu-formation">{lu.away.formation}</span>
          </div>
        </header>
        <div className="fmx-lu-filters">
          <button type="button" className="fmx-lu-chip">Transfer value</button>
          <button type="button" className="fmx-lu-chip">Age</button>
          <button type="button" className="fmx-lu-chip">Country</button>
          <button type="button" className="fmx-lu-chip">Stats <IconChevron /></button>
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
        <PitchHalf players={homeStarters} side="home" formation={lu.home.formation} />
        <PitchHalf players={awayStarters} side="away" formation={lu.away.formation} />
      </section>
      <div className="fmx-coach-row">
        <div className="fmx-coach home">
          <span className="fmx-coach-avatar">{lu.home.coach.slice(0, 1)}</span>
          <span className="fmx-coach-name">{lu.home.coach}</span>
        </div>
        <span className="fmx-coach-label">Coach</span>
        <div className="fmx-coach away">
          <span className="fmx-coach-name">{lu.away.coach}</span>
          <span className="fmx-coach-avatar">{lu.away.coach.slice(0, 1)}</span>
        </div>
      </div>
      <div className="fmx-title-row fmx-sub-title"><h2 className="fmx-title">Substitutes</h2></div>
      <section className="fmx-benches">
        <ul className="fmx-bench-col">
          {lu.home.subs.slice(0, 5).map((p, i) => <BenchRow key={p.id || i} p={p} />)}
        </ul>
        <ul className="fmx-bench-col">
          {lu.away.subs.slice(0, 5).map((p, i) => <BenchRow key={p.id || i} p={p} />)}
        </ul>
      </section>
      <button type="button" className="fmx-lu-expand">Bench / Injured and suspended players <IconChevron /></button>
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
      <div className="fmx-title-row"><h2 className="fmx-title">Team form</h2></div>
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
      <div className="fmx-title-row"><h2 className="fmx-title">Next match</h2></div>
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
      <div className="fmx-title-row"><h2 className="fmx-title">News</h2></div>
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
      <div className="fmx-title-row"><h2 className="fmx-title">About the match</h2></div>
      <div className="fmx-about-clip">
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
        <button type="button" className="fmx-about-btn">Expand</button>
      </div>
    </section>
  );
}

export { IconPin, IconStadium, IconPeople, IconSurface, IconTemp };
export { BASE };
