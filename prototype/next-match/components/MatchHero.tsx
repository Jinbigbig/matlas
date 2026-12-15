import type { HeaderData, Scorer } from '../lib/matchHeader';

/**
 * 阶段 2：比赛详情页顶部比赛卡（fm-mh）内容。
 * 由 HeaderSlot 在 hydration 后接管旧站 <div class="fm-mh card"> 的子节点，
 * class / 文案 / SVG / 图片 / 链接与 pages.py::_fm_match_hero 逐项一致。
 * 外层容器（含 data-live-match）保留在 SSR DOM 中，实时脚本不受影响。
 */

const CALENDAR_SVG = (
  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M8 3v4M16 3v4M3 10h18" /></svg>
);
const VENUE_SVG = (
  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M4 20V9a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v11" /><path d="M2 20h20M8 20v-6M16 20v-6M8 11h.01M16 11h.01" /></svg>
);
const BACK_SVG = (
  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M15 18l-6-6 6-6" /></svg>
);

const esc = (s: string): string => s
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;').replace(/'/g, '&#x27;');

function redBars(n: number): string {
  let out = '';
  for (let i = 0; i < n; i++) out += '<i class="fm-rc-bar"></i>';
  return out;
}

export default function MatchHero(props: HeaderData) {
  const {
    backHref, leagueIcon, leagueLine, dateText, venue,
    homeName, awayName, homeCrestHtml, awayCrestHtml,
    finished, scoreTop, ftText, redHome, redAway, homeScorers, awayScorers,
  } = props;

  const redHtml = (redHome || redAway)
    ? `<span class="fm-redcards"><span class="fm-rc-side home">${redBars(redHome)}</span><span class="fm-rc-side away">${redBars(redAway)}</span></span>`
    : '';

  // 进球可点（用户点名改动）：每个进球渲染成 <a>，点击由 HeaderSlot 委托切实况 tab
  // 并滚动到对应分钟事件。文案仍与 pages.py::_fm_goal_scorers 逐字一致。
  const scorerCol = (items: Scorer[], side: 'home' | 'away') =>
    `<div class="fm-mh-sc col ${side}">${items.map((s) =>
      `<a class="fm-goal-link" href="#event-${esc(s.minute)}" data-goal-min="${esc(s.minute)}">${esc(s.label)}</a>`
    ).join('<br>')}</div>`;
  const hasScorers = homeScorers.length > 0 || awayScorers.length > 0;
  // 队徽/红牌直接落在各自容器下（无额外包裹），与 pages.py 输出逐字节一致。
  const homeTeamHtml = `<span class="fm-mh-tname">${esc(homeName)}</span>${homeCrestHtml}`;
  const awayTeamHtml = `${awayCrestHtml}<span class="fm-mh-tname">${esc(awayName)}</span>`;
  const midHtml = `${redHtml}<span class="fm-mh-score-num" data-live="score">${esc(scoreTop)}</span>${ftText ? `<span class="fm-mh-ft">${esc(ftText)}</span>` : ''}`;

  return (
    <>
      <div className="fm-mh-top">
        <a className="fm-mh-back" href={backHref} aria-label="返回赛事首页">
          {BACK_SVG}
          <span>比赛</span>
        </a>
        <span className="fm-mh-lg">
          {leagueIcon && <img className="fm-mh-lg-icon" src={leagueIcon} alt="" />}
          <span>{leagueLine}</span>
        </span>
        <span className="fm-mh-fav">关注</span>
      </div>

      {(dateText || venue) && (
        <div className="fm-mh-info">
          {dateText && <span className="fm-mh-meta-cell">{CALENDAR_SVG}{dateText}</span>}
          {venue && <span className="fm-mh-meta-cell">{VENUE_SVG}{venue}</span>}
        </div>
      )}

      <div className="fm-mh-score">
        <span className="fm-mh-team home" dangerouslySetInnerHTML={{ __html: homeTeamHtml }} />
        <span className="fm-mh-score-mid" dangerouslySetInnerHTML={{ __html: midHtml }} />
        <span className="fm-mh-team away" dangerouslySetInnerHTML={{ __html: awayTeamHtml }} />
      </div>

      {hasScorers && (
        <div
          className="fm-mh-scorers"
          dangerouslySetInnerHTML={{
            __html: scorerCol(homeScorers, 'home')
              + '<span class="fm-mh-sc-ball">⚽</span>'
              + scorerCol(awayScorers, 'away'),
          }}
        />
      )}
    </>
  );
}
