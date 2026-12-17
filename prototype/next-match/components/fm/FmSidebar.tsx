import type { FmMatchData } from '../../lib/fmMatch';
import { IconPin, IconStadium, IconPeople, IconSurface, IconTemp } from './FmCards';

export default function FmSidebar({ d }: { d: FmMatchData }) {
  return (
    <>
      {/* 场馆 / 上座 / 天气 */}
      {d.venue && (
        <section className="fmx-card fmx-side-card fmx-venue">
          <div className="fmx-venue-inner">
            <a className="fmx-venue-head" href="#">
              <span className="fmx-venue-pin"><IconPin /></span>
              <div className="fmx-venue-title">
                <span className="fmx-venue-name">{d.venue}</span>
                {d.city && <span className="fmx-venue-loc">{d.city}</span>}
              </div>
            </a>
            <div className="fmx-venue-stats">
              <span className="fmx-venue-icon"><IconPeople /></span>
              <div className="fmx-venue-rows">
                {d.capacity > 0 && (
                  <div className="fmx-venue-line"><span>Capacity</span><b>{d.capacity.toLocaleString('en-US')}</b></div>
                )}
                {d.attendance > 0 && (
                  <div className="fmx-venue-line"><span>Attendance</span><b>{d.attendance.toLocaleString('en-US')}</b></div>
                )}
                {d.attendancePct > 0 && (
                  <div className="fmx-att-track">
                    <div className="fmx-att-fill" style={{ width: `${Math.min(100, d.attendancePct)}%` }}>
                      <span className="fmx-att-badge">{d.attendancePct}%</span>
                    </div>
                  </div>
                )}
                {d.surface && (
                  <div className="fmx-venue-line surface">
                    <span className="fmx-venue-icon"><IconSurface /></span>
                    <span className="fmx-venue-label">Surface</span>
                    <b>{d.surface}</b>
                  </div>
                )}
              </div>
            </div>
            {d.weatherTemp && (
              <div className="fmx-weather">
                <div className="fmx-weather-label">
                  <span className="fmx-venue-icon"><IconTemp /></span>
                  <span>Weather conditions</span>
                </div>
                <div className="fmx-weather-val">
                  <b>{d.weatherTemp}</b>
                  <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
                    <path d="M20 14.5A8.5 8.5 0 019.5 4a8.5 8.5 0 1010.5 10.5z" fill="#e5e5e5" />
                  </svg>
                </div>
              </div>
            )}
          </div>
        </section>
      )}

      {/* 裁判 */}
      {d.referee && (
        <section className="fmx-card fmx-side-card fmx-referee">
          <div className="fmx-ref-inner">
            <h2>Referee</h2>
            <div className="fmx-ref-row">
              <span className="fmx-ref-avatar">
                {d.referee.img ? <img src={d.referee.img} alt="" width={36} height={36} /> : d.referee.name.slice(0, 1)}
              </span>
              <div className="fmx-ref-text">
                <span className="fmx-ref-name">{d.referee.name}</span>
                {d.referee.country && (
                  <span className="fmx-ref-country">
                    {d.referee.img && <img src={d.referee.img} alt="" width={14} height={10} />}
                    {d.referee.country}
                  </span>
                )}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* 同轮赛程 */}
      {d.fixtures.length > 0 && (
        <section className="fmx-card fmx-side-card fmx-fixtures-card">
          <header className="fmx-fixtures-head">
            <div className="fmx-fixtures-title">
              <span className="fmx-fixtures-league">{d.leagueName}</span>
              <span className="fmx-fixtures-round">{d.roundText || d.dateText}</span>
            </div>
            {d.leagueIcon && (
              <span className="fmx-fixtures-crest"><img src={d.leagueIcon} alt="" width={22} height={22} /></span>
            )}
          </header>
          <ul className="fmx-fixtures-list">
            {d.fixtures.map((f, i) => {
              const isCurrent = f.home === d.home.name && f.away === d.away.name;
              const parts = f.score.split(' - ');
              return (
                <li key={i} className={`fmx-fixture-row${isCurrent ? ' current' : ''}`}>
                  <div className="fmx-fixture-teams">
                    <span className="fmx-fixture-team"><span className="fmx-fixture-name">{f.home}</span></span>
                    <span className="fmx-fixture-team"><span className="fmx-fixture-name">{f.away}</span></span>
                  </div>
                  <div className="fmx-fixture-scores">
                    <span>{parts[0] ?? ''}</span>
                    <span>{parts[1] ?? ''}</span>
                  </div>
                  <div className="fmx-fixture-state">{f.finished ? 'FT' : ''}</div>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      {/* 数据洞察 Insights */}
      {d.insights.length > 0 && (
        <section className="fmx-card fmx-side-card fmx-insights">
          <div className="fmx-title-row"><h2 className="fmx-title">Insights</h2></div>
          <ul className="fmx-insights-list">
            {d.insights.map((ins, i) => (
              <li className="fmx-insight-row" key={i}>
                {ins.iconCrest ? (
                  <span className="fmx-insight-icon">
                    <img src={ins.iconCrest} alt="" width={22} height={22} />
                  </span>
                ) : (
                  <span className="fmx-insight-icon">
                    <span className="fmx-insight-dot" style={{ background: ins.color }} />
                  </span>
                )}
                <div className="fmx-insight-box" style={{ borderLeftColor: ins.color }}>{ins.text}</div>
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* 谁会赢 Poll */}
      {d.poll && (
        <section className="fmx-card fmx-side-card fmx-poll">
          <div className="fmx-title-row"><h2 className="fmx-title">Who will win?</h2></div>
          <div className="fmx-poll-grid">
            <div className="fmx-poll-col home">
              <span className="fmx-poll-circle">
                {d.home.crest ? <img src={d.home.crest} alt="" width={36} height={36} /> : <span className="fmx-poll-x">{d.home.name.slice(0, 2)}</span>}
              </span>
              <span className="fmx-poll-pct home" style={{ color: d.home.color }}>{d.poll.home}%</span>
            </div>
            <div className="fmx-poll-col draw">
              <span className="fmx-poll-circle"><span className="fmx-poll-x">X</span></span>
              <span className="fmx-poll-pct draw">{d.poll.draw}%</span>
            </div>
            <div className="fmx-poll-col away">
              <span className="fmx-poll-circle">
                {d.away.crest ? <img src={d.away.crest} alt="" width={36} height={36} /> : <span className="fmx-poll-x">{d.away.name.slice(0, 2)}</span>}
              </span>
              <span className="fmx-poll-pct away" style={{ color: d.away.color }}>{d.poll.away}%</span>
            </div>
          </div>
          <div className="fmx-poll-votes">模型概率</div>
          <a className="fmx-poll-btn" href={`${d.id ? '' : ''}#model`}>
            <span className="fmx-poll-btn-icon">M</span>
            <span>Matlas Predict</span>
          </a>
        </section>
      )}
      <span className="sr-only"><IconStadium /></span>
    </>
  );
}
