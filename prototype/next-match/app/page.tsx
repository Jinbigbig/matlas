import Link from 'next/link';
import StandingsCarousel from '../components/StandingsCarousel';
import {
  getDates, getDay, getNextData, getLeagueNames,
  crestUrl, leagueCrestUrl, dash, Match,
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

// 与 pages.py::_fm_standings_carousel 同源：主流联赛顺序、国家英文名。
const FEATURED_STANDINGS: [string, string][] = [
  ['英超', 'England'], ['西甲', 'Spain'], ['意甲', 'Italy'],
  ['德甲', 'Germany'], ['法甲', 'France'],
];

type StandingRow = Record<string, any>;

/**
 * 与 pages.py 的选源/合并/排序逐行对齐：
 * 1) 多源积分只取单一最优组（优先有进失球 -> 场次多 -> 行数多）；
 * 2) 按队名合并字段，避免同名两次上榜；
 * 3) gd 字符串归一为数字，缺失时由 gf-ga 现算，不臆造；
 * 4) 按名次排序，取前 13 行。
 */
function bestStandingRows(groups: Record<string, StandingRow[]>): StandingRow[] {
  let best: StandingRow[] = [];
  let bestScore: [number, number, number] | null = null;
  for (const rows of Object.values(groups || {})) {
    if (!rows || !rows.length) continue;
    const hasGa = rows.some((r) => r.ga != null) ? 1 : 0;
    const maxP = rows.reduce((a, r) => Math.max(a, Number(r.p) || 0), 0);
    const score: [number, number, number] = [hasGa, maxP, rows.length];
    const greater = !bestScore || score[0] > bestScore[0]
      || (score[0] === bestScore[0] && (score[1] > bestScore[1]
        || (score[1] === bestScore[1] && score[2] > bestScore[2])));
    if (greater) { bestScore = score; best = rows; }
  }
  const merged = new Map<string, StandingRow>();
  for (const r of best) {
    const name = String(r.name || '').trim();
    if (!name) continue;
    const cur = merged.get(name) || {};
    for (const k of ['rank', 'p', 'w', 'd', 'l', 'gf', 'ga', 'gd', 'pts']) {
      if (r[k] != null && cur[k] == null) cur[k] = r[k];
    }
    cur.name = name;
    merged.set(name, cur);
  }
  const rows = Array.from(merged.values());
  for (const r of rows) {
    let gd = r.gd;
    if (typeof gd === 'string' && gd.trim()) {
      const n = Number(gd.trim().replace(/^\+/, ''));
      gd = Number.isFinite(n) ? n : gd;
    }
    if (gd == null && r.gf != null && r.ga != null) {
      gd = Number(r.gf) - Number(r.ga);
      if (!Number.isFinite(gd)) gd = null;
    }
    r.gd = gd;
  }
  return rows
    .sort((a, b) => (a.rank == null ? 1 : b.rank == null ? -1 : Number(a.rank) - Number(b.rank)))
    .slice(0, 13);
}

function gdText(v: any): string {
  const n = typeof v === 'number' ? v : Number(v);
  if (v == null || v === '' || !Number.isFinite(n)) return '—';
  return n >= 0 ? `+${n}` : String(n);
}

function StandingsPanel({ boards }: { boards: any }) {
  const cards = FEATURED_STANDINGS
    .map(([lg, country]) => ({ lg, country, rows: bestStandingRows(boards?.[lg] || {}) }))
    .filter((c) => c.rows.length > 0);
  const n = cards.length;
  if (!n) return <aside className="fm-col fm-col-news" />;
  return (
    <aside className="fm-col fm-col-news">
      <StandingsCarousel>
      <div className="fm-st-carousel" style={{ '--fm-st-n': n } as any}>
        {cards.map((_, i) => (
          <input key={i} type="radio" name="fm-st" id={`fm-st-${i + 1}`}
                 defaultChecked={i === 0} className="fm-st-radio" />
        ))}
        <div className="fm-st-nav">
          <label htmlFor={`fm-st-${n}`} className="fm-st-arrow fm-st-prev" aria-label="上一个">‹</label>
          <div className="fm-st-dots">
            {cards.map((c, i) => (
              <label key={c.lg} htmlFor={`fm-st-${i + 1}`} className="fm-st-dot" aria-label={c.lg}></label>
            ))}
          </div>
          <label htmlFor="fm-st-1" className="fm-st-arrow fm-st-next" aria-label="下一个">›</label>
        </div>
        <div className="fm-st-panes">
          {cards.map((c, i) => (
            <div key={c.lg} className={`fm-st-card p${i + 1}`}>
              <div className="fm-st-head">
                <div><b>{c.lg}</b><small>{c.country}</small></div>
                {leagueCrestUrl(c.lg) ? <img src={leagueCrestUrl(c.lg)} alt="" loading="lazy" /> : null}
              </div>
              <table className="fm-st-tbl">
                <thead><tr><th>#</th><th></th><th>场</th><th>净</th><th>分</th></tr></thead>
                <tbody>
                  {c.rows.map((r: StandingRow, j: number) => {
                    const name = String(r.name || '');
                    const crest = crestUrl(name);
                    return (
                      <tr key={j}>
                        <td className="fm-st-rk">{r.rank || ''}</td>
                        <td className="fm-st-tm">
                          <span className="fm-st-wrap">
                            {crest ? <img src={crest} alt="" loading="lazy" /> : <span className="fm-st-ph"></span>}
                            <span>{name}</span>
                          </span>
                        </td>
                        <td className="fm-st-p">{r.p || '—'}</td>
                        <td className="fm-st-gd">{gdText(r.gd)}</td>
                        <td className="fm-st-pts">{r.pts || '—'}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <Link className="fm-st-more" href={`/standings/${encodeURIComponent(c.lg)}`}>完整积分榜 →</Link>
            </div>
          ))}
        </div>
      </div>
      </StandingsCarousel>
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
  // 与旧站首页右栏同源：pages.py 的 boards = standings_pages._load_boards()
  const boards = getNextData('standings', {});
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
          <h1 className="sr-only">{displayDate} 赛事量化分析</h1>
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

        <StandingsPanel boards={boards} />
      </div>
    </>
  );
}
