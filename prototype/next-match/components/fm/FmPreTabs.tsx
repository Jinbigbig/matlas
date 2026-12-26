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

function surfaceZh(raw: string): string {
  const s = String(raw || '').toLowerCase();
  if (!s) return '';
  if (s.includes('grass')) return '天然草皮';
  if (s.includes('artificial') || s.includes('turf')) return '人工草皮';
  return raw;
}

/**
 * 「详情」标签的赛前兜底。
 * 旧站详情由历史统计二级面板拼成；新生成的当日场次尚无可拆分的统计明细时旧DOM会省略详情，
 * 此时用已采集的 FotMob 官方场馆/裁判/阵容/缺阵信息，保证详情不是空白。
 */
export function FmMatchDetailTab({ d }: { d: FmMatchData }) {
  const lu = d.lineup;
  const infoAll: [string, string][] = [
    ['赛事', `${d.competition || d.leagueName || ''}${d.roundText ? ` · ${d.roundText}` : ''}`],
    ['日期', d.dateText || d.day || ''],
    ['球场', d.venue || ''],
    ['城市', d.city || ''],
    ['容纳人数', d.capacity ? d.capacity.toLocaleString('en-US') : ''],
    ['场地表面', surfaceZh(d.surface)],
    ['裁判', d.referee ? `${d.referee.name}${d.referee.country ? ` · ${d.referee.country}` : ''}` : ''],
    ['天气', d.weatherTemp || ''],
  ];
  const info = infoAll.filter((x) => Boolean(x[1]));
  const sides = lu ? [
    { key: 'home', label: d.home.nameCn || d.home.name, crest: d.home.crest, side: lu.home, form: d.home.formation },
    { key: 'away', label: d.away.nameCn || d.away.name, crest: d.away.crest, side: lu.away, form: d.away.formation },
  ] : [];
  return (
    <div className="fmx-dt">
      <section className="fmx-pv-card">
        <div className="fmx-pv-title"><h2>比赛详情</h2><span>Match details</span></div>
        {info.length > 0 ? <div className="fmx-dt-grid">
          {info.map(([label, value]) => (
            <div className="fmx-dt-item" key={label}><span>{label}</span><b>{value}</b></div>
          ))}
        </div> : <p className="fmx-pv-empty">官方比赛信息尚未采集，请稍后刷新。</p>}
      </section>
      {sides.length > 0 && (
        <section className="fmx-pv-card">
          <div className="fmx-pv-title"><h2>球队阵容</h2><span>Predicted lineups</span></div>
          <div className="fmx-dt-teams">
            {sides.map(({ key, label, crest, side, form }) => (
              <div className="fmx-dt-team" key={key}>
                <div className="fmx-pv-team"><img src={crest} alt="" /><b>{label}</b><em>{side.formation || form || '—'}</em></div>
                {side.coach?.name && <div className="fmx-dt-coach"><span>主教练</span><b>{side.coach.name}</b></div>}
                <div className="fmx-dt-sub">首发 <b>{side.starters.length}</b> 人{side.subs.length > 0 ? <> · 替补 <b>{side.subs.length}</b> 人</> : null}</div>
                {side.unavailable.length > 0 && (
                  <div className="fmx-dt-miss">
                    <h4>伤停缺阵</h4>
                    {side.unavailable.map((p, i) => (
                      <div className="fmx-dt-missrow" key={`${p.id}-${i}`}><b>{p.name}</b><span>{p.sub || p.type || '无法出场'}</span></div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>
      )}
      {d.about && <section className="fmx-pv-card"><div className="fmx-pv-title"><h2>比赛简介</h2></div><p className="fmx-dt-about">{d.about}</p></section>}
    </div>
  );
}
