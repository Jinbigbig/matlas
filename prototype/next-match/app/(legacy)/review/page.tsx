import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { getDates, getDay, Match } from '../../../lib/data';

export const dynamic = 'force-static';

function DocIcon() {
  return (
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
      <path d="M14 2v6h6M9 13h6M9 17h6"></path>
    </svg>
  );
}

export default function ReviewIndexPage() {
  // 与 insight_pages.py::render_review_index 同源：按日倒序、默认展开最近一天
  const groups = getDates().slice().reverse()
    .map((date) => ({ date, matches: (getDay(date)?.matches || []) as Match[] }))
    .filter((g) => g.matches.length > 0);
  const total = groups.reduce((a, g) => a + g.matches.length, 0);
  return (
    <LegacyShell active="features">
      <h1 className="page-h1"><DocIcon /> 赛事文章</h1>
      <div className="stat-card"><div className="stat-num">{total}</div><div className="stat-lbl">文章总数</div></div>
      {groups.map((g, i) => (
        <details className="rev-day" key={g.date} open={i === 0}>
          <summary>{g.date}<span className="rev-cnt">{g.matches.length} 篇</span></summary>
          <div className="review-grid">
            {g.matches.map((m) => (
              <Link className="review-link" href={`/review/${m.match_id}`} key={m.match_id}>
                {m.code} {m.home.name} vs {m.away.name}{m.result?.full_score ? ' · 复盘' : ''}
              </Link>
            ))}
          </div>
        </details>
      ))}
    </LegacyShell>
  );
}
