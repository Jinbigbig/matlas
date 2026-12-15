import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { getDates, getDay, Match } from '../../../lib/data';

export const dynamic = 'force-static';

function CalendarIcon() {
  return (
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M21 8v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8"></path>
      <rect x="1.5" y="3" width="21" height="5" rx="1"></rect>
      <path d="M10 12h4"></path>
    </svg>
  );
}

/** 与 pages.py::_pv_wd 同源：周一…周日 */
function weekday(date: string): string {
  const d = new Date(`${date}T00:00:00Z`);
  return '周' + '日一二三四五六'[d.getUTCDay()];
}

export default function PreviewIndexPage() {
  // 与 pages.py::render_preview_index 同源：倒序、按 年 → 月 折叠、最新年/月展开
  const days = getDates().slice().reverse()
    .map((date) => ({ date, matches: (getDay(date)?.matches || []) as Match[] }))
    .filter((d) => d.matches.length > 0);
  const years: Record<string, Record<string, typeof days>> = {};
  for (const d of days) {
    const y = d.date.slice(0, 4);
    const mo = d.date.slice(5, 7);
    (years[y] ||= {})[mo] ||= [];
    years[y][mo].push(d);
  }
  const topYear = Object.keys(years)[0] || '';
  const topMonth = topYear ? Object.keys(years[topYear])[0] : '';
  return (
    <LegacyShell active="features">
      <h1 className="page-h1"><CalendarIcon /> 每日赛事前瞻</h1>
      <p className="pv-lead">每日 AI 报告列表。</p>
      <div className="pv-tree">
        {Object.entries(years).map(([y, months]) => (
          <details className="pv-year" key={y} open={y === topYear}>
            <summary>{y} 年 <i>{Object.values(months).reduce((a, v) => a + v.length, 0)} 天报告</i></summary>
            {Object.entries(months).map(([mo, mds]) => (
              <details className="pv-month" key={mo} open={y === topYear && mo === topMonth}>
                <summary>{Number(mo)} 月 <i>{mds.length} 天报告</i></summary>
                <div className="pv-grid">
                  {mds.map((d) => {
                    const lgs: string[] = [];
                    for (const m of d.matches) {
                      if (m.competition && !lgs.includes(m.competition)) lgs.push(m.competition);
                    }
                    const lgTxt = lgs.slice(0, 3).join('、') + (lgs.length > 3 ? '等' : '');
                    return (
                      <Link className="pv-day" href={`/preview/${d.date}`} key={d.date}>
                        <span className="pv-d">{d.date}</span>
                        <span className="pv-w">{weekday(d.date)}</span>
                        <span className="pv-n">共 {d.matches.length} 场</span>
                        <span className="pv-lg">{lgTxt}</span>
                        <span className="pv-go">打开 AI 报告</span>
                      </Link>
                    );
                  })}
                </div>
              </details>
            ))}
          </details>
        ))}
      </div>
    </LegacyShell>
  );
}
