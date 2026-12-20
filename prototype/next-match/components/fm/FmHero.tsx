'use client';

import { useEffect, useState } from 'react';
import type { FmMatchData } from '../../lib/fmMatch';
import { BASE } from '../../lib/fmBase';
import { IconHeroGoal } from './FmIcons';
import { fmLiveStatusText, type FmLiveMatch } from './useFmLiveMatch';

const STAR_KEY = 'matlas_star_v1';

function readStars(): { id: string }[] {
  try {
    const arr = JSON.parse(localStorage.getItem(STAR_KEY) || '[]');
    return Array.isArray(arr) ? arr : [];
  } catch {
    return [];
  }
}

function writeStars(arr: { id: string }[]) {
  try {
    localStorage.setItem(STAR_KEY, JSON.stringify(arr.slice(0, 120)));
  } catch {
    /* ignore */
  }
}

const IconBack = () => (
  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M15 6l-6 6 6 6" />
  </svg>
);
const IconCalendar = () => (
  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <rect x="3" y="5" width="18" height="16" rx="3" /><path d="M8 3v4M16 3v4M3 10h18" />
  </svg>
);
const IconPin = () => (
  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z" /><circle cx="12" cy="10" r="2.4" />
  </svg>
);

const IconRedCard = () => (
  <svg aria-hidden="true" width="10" height="10" viewBox="0 0 10 10" fill="none">
    <path d="M6.81836 0.605469H3.182C2.42888 0.605469 1.81836 1.21599 1.81836 1.96911V8.02956C1.81836 8.78268 2.42888 9.3932 3.182 9.3932H6.81836C7.57148 9.3932 8.182 8.78268 8.182 8.02956V1.96911C8.182 1.21599 7.57148 0.605469 6.81836 0.605469Z" fill="#DD3636" />
  </svg>
);

type HeroPersonEvent = { name: string; minute: string; own?: boolean };

/** 头部摘要按人合并：同一人多次进球/多次红牌只占一行，分钟逗号分隔。 */
function groupPersonEvents(rows: HeroPersonEvent[]): HeroPersonEvent[] {
  const out: HeroPersonEvent[] = [];
  const byName = new Map<string, HeroPersonEvent>();
  for (const row of rows) {
    const key = row.name.trim();
    const prev = byName.get(key);
    if (prev) {
      prev.minute += `, ${row.minute}`;
      if (row.own) prev.own = true;
    } else {
      const next = { ...row };
      byName.set(key, next);
      out.push(next);
    }
  }
  return out;
}

function TeamMarkup({ side, name, crest, href }: { side: 'home' | 'away'; name: string; crest: string; href: string }) {
  return (
    <a href={href} className={`fmx-hero-team-link ${side}`}>
      <div className={`fmx-team-markup ${side}`}>
        <span className="fmx-team-name"><span className="fmx-team-name-text">{name}</span></span>
        <div className="fmx-team-icon">
          {crest ? <img src={crest} alt="" width={40} height={40} /> : <span className="fmx-crest-ph">{name.slice(0, 1)}</span>}
        </div>
      </div>
    </a>
  );
}

export default function FmHero({ d, live }: { d: FmMatchData; live?: FmLiveMatch | null }) {
  const leagueHref = `${BASE}/leagues/${encodeURIComponent(d.competition)}`;
  const homeHref = `${BASE}/team/${encodeURIComponent(d.home.nameCn)}`;
  const awayHref = `${BASE}/team/${encodeURIComponent(d.away.nameCn)}`;
  const [fav, setFav] = useState(false);
  const homeDisplay = d.home.nameCn || d.home.name;
  const awayDisplay = d.away.nameCn || d.away.name;
  const scoreText = live?.score ? live.score.replace(/\s*-\s*/g, ' - ') : d.scoreText;
  const statusText = fmLiveStatusText(live?.status, live?.minute, d.statusText);
  const rawScorers = live?.goals && live.goals.length ? {
    home: live.goals.filter((g) => g.side === 'home').map((g) => ({ name: g.name, minute: g.minute, own: !!g.own })),
    away: live.goals.filter((g) => g.side === 'away').map((g) => ({ name: g.name, minute: g.minute, own: !!g.own })),
  } : d.scorers;
  const scorers = {
    home: groupPersonEvents(rawScorers.home),
    away: groupPersonEvents(rawScorers.away),
  };
  const rawRedEvents = live?.red_events && live.red_events.length ? {
    home: live.red_events.filter((e) => e.side === 'home').map((e) => ({ name: e.name, minute: e.minute })),
    away: live.red_events.filter((e) => e.side === 'away').map((e) => ({ name: e.name, minute: e.minute })),
  } : d.redCards;
  const redHome = live?.red_cards ? Number(live.red_cards.home) || 0 : rawRedEvents.home.length;
  const redAway = live?.red_cards ? Number(live.red_cards.away) || 0 : rawRedEvents.away.length;
  const redCardEvents = {
    home: groupPersonEvents(rawRedEvents.home),
    away: groupPersonEvents(rawRedEvents.away),
  };

  useEffect(() => {
    const sync = () => setFav(readStars().some((x) => x.id === d.id));
    sync();
    window.addEventListener('matlas-star', sync);
    window.addEventListener('storage', sync);
    return () => {
      window.removeEventListener('matlas-star', sync);
      window.removeEventListener('storage', sync);
    };
  }, [d.id]);

  const toggleFav = () => {
    const list = readStars();
    const has = list.some((x) => x.id === d.id);
    const next = has
      ? list.filter((x) => x.id !== d.id)
      : [
          {
            id: d.id,
            home: d.home.nameCn || d.home.name,
            away: d.away.nameCn || d.away.name,
            comp: d.competition,
            code: d.code,
            time: '',
            ts: Date.now(),
          },
          ...list,
        ];
    writeStars(next);
    setFav(!has);
    window.dispatchEvent(new Event('matlas-star'));
  };
  return (
    <div className="fmx-hero" data-live-match={d.id}>
      <div className="fmx-hero-top">
        <div className="fmx-hero-left">
          <a className="fmx-back" href={`${BASE}/`} aria-label="返回赛事首页">
            <span className="fmx-back-circle"><IconBack /></span>
            <span className="fmx-back-text">比赛</span>
          </a>
        </div>
        <div className="fmx-hero-league">
          <a href={leagueHref} className="fmx-league-link">
            {d.leagueIcon && <img src={d.leagueIcon} alt="" width={20} height={20} />}
            <span>{d.leagueName}{d.roundText ? ` ${d.roundText}` : ''}</span>
          </a>
        </div>
        <div className="fmx-hero-right">
          <button type="button" className={`fmx-follow${fav ? ' on' : ''}`} data-fav-id={d.id} aria-pressed={fav} onClick={toggleFav}>{fav ? '已关注' : '关注'}</button>
        </div>
      </div>

      <div className="fmx-hero-info">
        <ul className="fmx-info-list">
          <li className="fmx-info-item">
            <span className="fmx-info-icon"><IconCalendar /></span>
            <span className="fmx-info-text">{d.dateText}</span>
          </li>
          {d.venue && (
            <li className="fmx-info-item">
              <span className="fmx-info-icon"><IconPin /></span>
              <span className="fmx-info-text">{d.venue}</span>
            </li>
          )}
        </ul>
      </div>

      <div className="fmx-hero-scorebox">
        <header className="fmx-hero-scoregrid">
          <div className="fmx-team-side home">
            <TeamMarkup side="home" name={homeDisplay} crest={d.home.crest} href={homeHref} />
          </div>
          <div className="fmx-score-wrap">
            <span className="fmx-score-line">
              {Array.from({ length: Math.min(5, redHome) }).map((_, i) => <span className="fmx-header-redcard" key={`h${i}`} title="主队红牌"><IconRedCard /></span>)}
              <span className="fmx-score-num fm-mh-score-num" data-live="score" suppressHydrationWarning>{scoreText}</span>
              {Array.from({ length: Math.min(5, redAway) }).map((_, i) => <span className="fmx-header-redcard" key={`a${i}`} title="客队红牌"><IconRedCard /></span>)}
            </span>
            <span className="fmx-score-status" suppressHydrationWarning>{statusText}</span>
          </div>
          <div className="fmx-team-side away">
            <TeamMarkup side="away" name={awayDisplay} crest={d.away.crest} href={awayHref} />
          </div>
        </header>
      </div>

      {(scorers.home.length > 0 || scorers.away.length > 0 || redCardEvents.home.length > 0 || redCardEvents.away.length > 0) && (
        <div className="fmx-hero-events">
          {(scorers.home.length > 0 || scorers.away.length > 0) && (<>
          <span className="sr-only">进球</span>
          <div className="fmx-hero-events-inner">
            <ul className="fmx-scorers home">
              {scorers.home.map((s, i) => (
                <li key={i}>
                  <a href={`${BASE}/match/${encodeURIComponent(d.id)}#event-${s.minute.replace(/\D/g, '')}`} className="fm-goal-link" data-goal-min={s.minute.replace(/\D/g, '')}>
                    <span className="fmx-scorer-name">{s.name}</span>
                    <span className="fmx-scorer-time">{s.minute}</span>
                    {s.own && <span className="fmx-scorer-suffix">&nbsp;(乌龙球)</span>}
                  </a>
                </li>
              ))}
            </ul>
            <span className="fmx-events-mid" aria-hidden="true">
              <IconHeroGoal color="#222" />
            </span>
            <ul className="fmx-scorers away">
              {scorers.away.map((s, i) => (
                <li key={i}>
                  <a href={`${BASE}/match/${encodeURIComponent(d.id)}#event-${s.minute.replace(/\D/g, '')}`} className="fm-goal-link" data-goal-min={s.minute.replace(/\D/g, '')}>
                    <span className="fmx-scorer-name">{s.name}</span>
                    <span className="fmx-scorer-time">{s.minute}</span>
                    {s.own && <span className="fmx-scorer-suffix">&nbsp;(乌龙球)</span>}
                  </a>
                </li>
              ))}
            </ul>
          </div>
          </>)}
          {(redCardEvents.home.length > 0 || redCardEvents.away.length > 0) && (<>
          <span className="sr-only">红牌</span>
          <div className="fmx-hero-events-inner fmx-red-events">
            <ul className="fmx-scorers home">
              {redCardEvents.home.map((e, i) => (
                <li key={i}><span className="fmx-red-scorer"><span className="fmx-scorer-name">{e.name}</span><span className="fmx-scorer-time">{e.minute}</span></span></li>
              ))}
            </ul>
            <span className="fmx-events-mid" aria-hidden="true"><IconRedCard /></span>
            <ul className="fmx-scorers away">
              {redCardEvents.away.map((e, i) => (
                <li key={i}><span className="fmx-red-scorer"><span className="fmx-scorer-name">{e.name}</span><span className="fmx-scorer-time">{e.minute}</span></span></li>
              ))}
            </ul>
          </div>
          </>)}
        </div>
      )}
    </div>
  );
}
