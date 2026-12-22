import type { FmMatchData, FmPlayer } from '../../lib/fmMatch';
import { FmTeamFormCard } from './FmCards';

function PlayerList({ players, side }: { players: FmPlayer[]; side: 'home' | 'away' }) {
  return (
    <ul className={`fmx-pv-players ${side}`}>
      {players.map((p, i) => (
        <li key={`${p.id}-${i}`}>
          <span className="fmx-pv-shirt">{p.shirt || '—'}</span>
          <span className="fmx-pv-pname">{p.short || p.name}</span>
        </li>
      ))}
    </ul>
  );
}

/** 未开赛第一个标签：目标式赛前预览（预测首发、赛前看点、双方近况）。 */
export function FmPreviewTab({ d }: { d: FmMatchData }) {
  const lu = d.lineup;
  const when = [d.dateText, d.venue].filter(Boolean).join(' · ');
  return (
    <div className="fmx-pv">
      <section className="fmx-pv-card fmx-pv-intro">
        <div className="fmx-pv-eyebrow">{d.competition}{d.roundText ? ` · ${d.roundText}` : ''}</div>
        <h2>{d.home.nameCn || d.home.name} <i>vs</i> {d.away.nameCn || d.away.name}</h2>
        {when && <p className="fmx-pv-meta">{when}</p>}
        {d.insights.length > 0 && <div className="fmx-pv-insights">
          <h3>赛前看点</h3>
          {d.insights.slice(0, 4).map((x, i) => <p key={i}><span style={{ background: x.color || '#00985f' }} />{x.text}</p>)}
        </div>}
      </section>
      {lu && (
        <section className="fmx-pv-card">
          <div className="fmx-pv-title"><h2>预测首发</h2><span>Predicted Lineup</span></div>
          <div className="fmx-pv-lineups">
            <div className="fmx-pv-side">
              <div className="fmx-pv-team"><img src={d.home.crest} alt="" /><b>{d.home.nameCn || d.home.name}</b><em>{lu.home.formation || d.home.formation || '—'}</em></div>
              <PlayerList players={lu.home.starters} side="home" />
              {lu.home.coach?.name && <div className="fmx-pv-coach"><span>主教练</span><b>{lu.home.coach.name}</b></div>}
            </div>
            <div className="fmx-pv-side away">
              <div className="fmx-pv-team"><img src={d.away.crest} alt="" /><b>{d.away.nameCn || d.away.name}</b><em>{lu.away.formation || d.away.formation || '—'}</em></div>
              <PlayerList players={lu.away.starters} side="away" />
              {lu.away.coach?.name && <div className="fmx-pv-coach"><span>主教练</span><b>{lu.away.coach.name}</b></div>}
            </div>
          </div>
        </section>
      )}
      <FmTeamFormCard d={d} />
      {!lu && d.insights.length === 0 && <section className="fmx-pv-card"><p className="fmx-pv-empty">赛前预览数据尚未采集，请稍后刷新。</p></section>}
    </div>
  );
}

/** 未开赛第二个标签：目标式对决（H2H），统计来自真实历史赛果。 */
export function FmH2HTab({ d }: { d: FmMatchData }) {
  const h = d.h2h;
  if (!h) return <div className="fmx-pv"><section className="fmx-pv-card"><p className="fmx-pv-empty">暂无历史交锋数据。</p></section></div>;
  const total = Math.max(1, h.homeWins + h.draws + h.awayWins);
  return (
    <div className="fmx-pv">
      <section className="fmx-pv-card">
        <div className="fmx-pv-title"><h2>历史交锋</h2><span>Head-to-Head</span></div>
        <div className="fmx-h2h-summary">
          <div><img src={d.home.crest} alt="" /><b>{h.homeWins}</b><span>{d.home.nameCn || d.home.name}胜</span></div>
          <div><b>{h.draws}</b><span>平局</span></div>
          <div><img src={d.away.crest} alt="" /><b>{h.awayWins}</b><span>{d.away.nameCn || d.away.name}胜</span></div>
        </div>
        <div className="fmx-h2h-bar" aria-label={`${d.home.nameCn} ${h.homeWins}胜 ${h.draws}平 ${h.awayWins}负`}>
          <i className="home" style={{ width: `${(h.homeWins / total) * 100}%` }} />
          <i className="draw" style={{ width: `${(h.draws / total) * 100}%` }} />
          <i className="away" style={{ width: `${(h.awayWins / total) * 100}%` }} />
        </div>
      </section>
      <section className="fmx-pv-card">
        <div className="fmx-pv-title"><h2>近期交锋</h2><span>最近 {h.matches.length} 场</span></div>
        <ul className="fmx-h2h-list">
          {h.matches.map((m, i) => (
            <li key={i}>
              <span className="fmx-h2h-date">{m.date}</span>
              <span className="fmx-h2h-lg">{m.league || d.competition}</span>
              <span className="fmx-h2h-teams"><b>{m.home}</b><i>{m.score}</i><b>{m.away}</b></span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
