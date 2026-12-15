import Link from 'next/link';
import {
  getDates, getDay, getStandings, getLeagueNames, getLeagueMap,
  getSearchIndex, crestUrl, leagueCrestUrl, dash, Match,
} from '../lib/data';
import './home.css';

export const dynamic = 'force-static';

const TOP_LEAGUES = ['英超', '欧冠', '西甲', '德甲', '意甲', '国际赛', '欧罗巴', '法甲', '荷甲', '欧协联'];

function fmtDate(d: string) {
  const [, m, day] = d.split('-');
  return `${Number(m)}月${Number(day)}日`;
}

function TeamCrest({ name }: { name: string }) {
  const url = crestUrl(name);
  return url ? (
    <img className="mc-crest" src={url} alt="" loading="lazy" />
  ) : (
    <span className="mc-crest-ph">{name.slice(0, 1)}</span>
  );
}

function MatchCard({ m }: { m: Match }) {
  const r = m.result || {};
  const hasScore = r.full_score != null && r.full_score !== '';
  const [fh, fa] = String(r.full_score || '').split('-');
  const [hh, ha] = String(r.half_score || '').split('-');
  const conf = m.confidence;
  const confLabel = conf === 'high' ? '主推' : conf === 'mid' ? '次选' : '';

  return (
    <article className="match-card" data-lg={m.competition}>
      <div className="mc-head">
        <img className="mc-lg-crest" src={leagueCrestUrl(m.competition)} alt="" loading="lazy" />
        <span className="mc-lg-name">{m.competition}</span>
        <span className="mc-num">{m.code}</span>
        <span className="mc-time">{m.kickoff?.slice(11, 16) || dash(null)}</span>
        <button className="mc-star" aria-label="关注">☆</button>
      </div>
      <div className="mc-body">
        <Link className="mc-team h" href={`/team/${encodeURIComponent(m.home.name)}`}>
          <span className="mc-team-name">{m.home.name}</span>
          <TeamCrest name={m.home.name} />
        </Link>
        <div className="mc-score-wrap">
          {hasScore ? (
            <>
              <div className="mc-score">{dash(fh)} - {dash(fa)}</div>
              <div className="mc-ht">半场 {dash(hh)}-{dash(ha)}</div>
            </>
          ) : (
            <div className="mc-vs">VS</div>
          )}
        </div>
        <Link className="mc-team a" href={`/team/${encodeURIComponent(m.away.name)}`}>
          <TeamCrest name={m.away.name} />
          <span className="mc-team-name">{m.away.name}</span>
        </Link>
      </div>
      <div className="mc-tags">
        {confLabel && <span className="mc-tag conf">{confLabel}</span>}
        {m.main_pick && <span className="mc-tag">{m.main_pick}</span>}
        {m.odds?.home != null && (
          <span className="mc-tag odds">主 {dash(m.odds.home)}</span>
        )}
      </div>
      <Link className="mc-detail" href={`/match/${m.match_id}`}>详情 →</Link>
    </article>
  );
}

function StandingsPanel({ standings }: { standings: any }) {
  // 真实结构：standings[league].groups[0].teams
  const leagueName = standings?.['英超'] ? '英超' : Object.keys(standings || {})[0];
  const league = standings?.[leagueName];
  const rows: any[] = league?.groups?.[0]?.teams || [];
  return (
    <aside className="fm-side">
      <div className="fm-side-nav"><span>‹</span><span>‹</span></div>
      <div className="fm-side-title">{leagueName || '积分榜'}</div>
      <div className="fm-side-sub">{league?.type === 'league' ? 'League' : ''}</div>
      <table className="fm-st-tbl">
        <thead><tr><th>#</th><th>球队</th><th>场</th><th>净</th><th>分</th></tr></thead>
        <tbody>
          {rows.length ? rows.slice(0, 13).map((r: any, i: number) => (
            <tr key={i}>
              <td>{dash(r.rank ?? r.pos ?? i + 1)}</td>
              <td className="fm-st-tm">
                {crestUrl(r.name || r.team) ? (
                  <img src={crestUrl(r.name || r.team)} alt="" />
                ) : null}
                {dash(r.name || r.team)}
              </td>
              <td>{dash(r.p ?? r.played)}</td>
              <td className="fm-st-gd">
                {dash(r.gd ?? (r.gf != null && r.ga != null ? r.gf - r.ga : null))}
              </td>
              <td className="fm-st-pts">{dash(r.pts ?? r.points)}</td>
            </tr>
          )) : (
            <tr><td colSpan={5} className="fm-all-empty">—</td></tr>
          )}
        </tbody>
      </table>
      <Link className="fm-st-more" href="/standings">完整积分榜 →</Link>
    </aside>
  );
}

export default function HomePage() {
  const dates = getDates();
  const latest = dates.length ? dates[dates.length - 1] : '';
  // 取最近一个真正有比赛的日期做主展示
  const displayDate = dates.slice().reverse().find((d) => (getDay(d)?.matches || []).length > 0) || latest;
  const day = displayDate ? getDay(displayDate) : null;
  const matches = day?.matches || [];
  const standings = getStandings();
  const idx = dates.indexOf(displayDate);
  const prev = idx >= 0 && idx < dates.length - 1 ? dates[idx + 1] : null;
  const next = idx > 0 ? dates[idx - 1] : null;

  return (
    <>
      <header className="site">
        <div className="wrap">
          <Link className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></Link>
          <nav className="site">
            <Link className="active" href="/">赛事</Link>
            <Link href="/data">数据</Link>
            <Link href="/features">功能</Link>
            <Link href="/me">我的</Link>
          </nav>
          <Link className="searchbox" href="/search">Search <kbd>Ctrl K</kbd></Link>
        </div>
      </header>

      <div className="fm-home">
        <nav className="fm-col fm-col-nav">
          <div className="fm-nav-group">
            <div className="fm-sec-title">顶级联赛</div>
            {TOP_LEAGUES.map((lg) => (
              <Link className="fm-nav-item" href={`/league/${encodeURIComponent(lg)}`} key={lg}>
                <img src={leagueCrestUrl(lg)} alt="" loading="lazy" />{lg === '国际赛' ? '世界杯' : lg}
              </Link>
            ))}
          </div>
          <div className="fm-nav-group fm-nav-all">
            <div className="fm-sec-title">所有联赛</div>
            <div className="fm-all-list">
              {getLeagueNames().slice(0, 40).map((lg) => (
                <Link className="fm-all-lg-item" href={`/league/${encodeURIComponent(lg)}`} key={lg}>
                  {lg} <span>›</span>
                </Link>
              ))}
            </div>
          </div>
        </nav>

        <main className="fm-col fm-col-main">
          <div className="v4-filter-bar">
            <div className="v4-date-nav">
              {prev ? <Link className="v4-day-arrow" href={`/?date=${prev}`}>‹</Link> : <span className="v4-day-arrow off">‹</span>}
              <div className="v4-date">{fmtDate(displayDate)} ({matches.length}场)</div>
              {next ? <Link className="v4-day-arrow" href={`/?date=${next}`}>›</Link> : <span className="v4-day-arrow off">›</span>}
            </div>
          </div>
          <div className="cards">
            {matches.length ? matches.map((m) => <MatchCard m={m} key={m.match_id} />) : (
              <div className="fm-all-empty">—</div>
            )}
          </div>
        </main>

        <StandingsPanel standings={standings} />
      </div>
    </>
  );
}
