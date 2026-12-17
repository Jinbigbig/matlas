import type { FmMatchData } from '../../lib/fmMatch';
import { BASE } from '../../lib/fmMatch';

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

export default function FmHero({ d }: { d: FmMatchData }) {
  const leagueHref = `${BASE}/leagues/${encodeURIComponent(d.competition)}`;
  const homeHref = `${BASE}/team/${encodeURIComponent(d.home.nameCn)}`;
  const awayHref = `${BASE}/team/${encodeURIComponent(d.away.nameCn)}`;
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
          <button type="button" className="fmx-follow" data-fav-id={d.id}>关注</button>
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
            <TeamMarkup side="home" name={d.home.name} crest={d.home.crest} href={homeHref} />
          </div>
          <div className="fmx-score-wrap">
            <span className="fmx-score-num fm-mh-score-num" data-live="score">{d.scoreText}</span>
            <span className="fmx-score-status">{d.statusText}</span>
          </div>
          <div className="fmx-team-side away">
            <TeamMarkup side="away" name={d.away.name} crest={d.away.crest} href={awayHref} />
          </div>
        </header>
      </div>

      {(d.scorers.home.length > 0 || d.scorers.away.length > 0) && (
        <div className="fmx-hero-events">
          <span className="sr-only">进球</span>
          <div className="fmx-hero-events-inner">
            <ul className="fmx-scorers home">
              {d.scorers.home.map((s, i) => (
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
              <svg viewBox="0 0 12 12" width="12" height="12" fill="none">
                <circle cx="6" cy="6" r="5.4" fill="#222" />
                <path d="M6 3.3l1.8 1.3-.7 2.1H4.9L4.2 4.6z" fill="#fff" />
                <path d="M6 0.9v2.4M9.6 3.1l-1.8 1.5M8.8 9.6l-.8-2.4M3.2 9.6l.8-2.4M2.4 3.1L4.2 4.6" stroke="#fff" strokeWidth="0.9" />
              </svg>
            </span>
            <ul className="fmx-scorers away">
              {d.scorers.away.map((s, i) => (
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
        </div>
      )}
    </div>
  );
}
