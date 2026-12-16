import type { SidebarData } from '../lib/matchSidebar';

/**
 * 阶段 2：比赛详情页右侧常驻栏。
 * 以 React 组件替换迁移桥里的 <aside class="fm-match-side"> 旧 DOM，
 * class / 文案 / 图片 / 链接与 matlas/render/pages.py::_fm_match_side 逐项一致。
 * 纯展示组件，不依赖客户端脚本；构建期用 renderToStaticMarkup 输出，保证 SSR 1:1。
 */

const HOME_ICON = (
  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M3 9.5 12 3l9 6.5V20a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 20z" />
    <path d="M9.5 21.5v-8h5v8" />
  </svg>
);

export default function MatchSidebar({ base, venue, referee, league, insights }: SidebarData) {
  return (
    <>
      {venue && (
        <div className="fm-ms card mvs">
          {venue.name && <div className="mvs-name">{HOME_ICON}<span>{venue.name}</span></div>}
          {venue.place && <div className="mvs-place">{venue.place}</div>}
          {venue.capacity && <div className="mvs-row"><span>容纳人数</span><b>{venue.capacity}</b></div>}
          {venue.attendance && <div className="mvs-row"><span>观众人数</span><b>{venue.attendance}</b></div>}
          {venue.pct !== null && (
            <div className="mvs-occ"><i style={{ width: `${venue.pct}%` }} /><span>{venue.pct}%</span></div>
          )}
          {venue.surface && <div className="mvs-row"><span>场地表面</span><b>{venue.surface}</b></div>}
          {venue.weather && <div className="mvs-row mvs-wx"><span>天气</span><b>{venue.weather}</b></div>}
        </div>
      )}

      {referee && (
        <div className="fm-ms card mref">
          <div className="mref-hd">裁判</div>
          <div className="mref-row">
            <span className="mref-av" dangerouslySetInnerHTML={{ __html: referee.avatarHtml }} />
            <span className="mref-nm">
              <b>{referee.name}</b>
              {referee.sub && <small>{referee.sub}</small>}
              {referee.stats.length > 0 && (
                <span className="mref-stats">
                  {referee.stats.map((s, i) => <span className="mref-stat" key={i}>{s.label} {s.value}</span>)}
                </span>
              )}
            </span>
          </div>
        </div>
      )}

      {league && (
        <div className="fm-ms card mlg">
          <div className="mlg-hd">
            {league.crest && <img src={league.crest} alt="" loading="lazy" />}
            <span>
              <b>{league.name}</b>
              {league.round && <small>{/^\d+$/.test(league.round) ? `轮次${league.round}` : league.round}</small>}
            </span>
          </div>
          {league.matches.map((m) => (
            <a className="mlg-match" key={m.mid} href={`${base}/match/${m.mid}`}>
              <span className="mlg-line">
                <span className="mlg-team">
                  {m.homeCrest && <img src={m.homeCrest} alt="" loading="lazy" />}
                  <span>{m.home}</span>
                </span>
                <span className="mlg-score">{m.homeScore}</span>
              </span>
              <span className="mlg-line">
                <span className="mlg-team">
                  {m.awayCrest && <img src={m.awayCrest} alt="" loading="lazy" />}
                  <span>{m.away}</span>
                </span>
                <span className="mlg-score">{m.awayScore}</span>
              </span>
              <span className="mlg-ft">全场</span>
            </a>
          ))}
          <a className="fm-ms-more" href={`${base}/leagues/${league.name}`}>联赛专题 →</a>
        </div>
      )}

      {insights.length > 0 && (
        <div className="fm-ms card mins">
          <div className="mref-hd">解析</div>
          {insights.map((it, i) => (
            <div className="mins-row mins-en" key={i}>
              <i className="mins-bar" style={{ background: it.color }} />
              <span>{it.text}</span>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
