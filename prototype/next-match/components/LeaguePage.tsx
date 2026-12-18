import Link from 'next/link';
import { BASE, leagueCrestUrl } from '../lib/data';
import {
  getLeagueFixtures, getLeagueXi, getLeagueNews, teamFormAndNext, countryName, beijingTime, statLabel,
  getWorldCupInfo, type Fixture, type TeamForm, type WorldCupInfo,
} from '../lib/leagueOverview';
import './league.css';

const TABS = ['总览', '积分榜', '赛程', '球员数据', '球队数据', '转会', '赛季', '新闻'];
const DIMS: [string, string][] = [['all', '总榜'], ['home', '主场'], ['away', '客场'], ['form', '近况'], ['xg', 'xG']];
const DASH = '—';
const val = (v: any) => (v === null || v === undefined || v === '' ? DASH : v);
const teamCrest = (id: any) => (id ? `${BASE}/assets/logo/fmteams/${id}.png` : '');

function checkedCss(nTabs: number, nXi: number): string {
  let css = '';
  for (let i = 1; i <= nTabs; i++) {
    css += `.lg-root > input:nth-of-type(${i}):checked ~ .lg-tabbar label:nth-of-type(${i}){color:#111;font-weight:700;border-bottom-color:#111;}`
      + `.lg-root > input:nth-of-type(${i}):checked ~ .lg-panes .lg-pane.t${i}{display:block;}`;
  }
  for (let i = 1; i <= 5; i++) {
    css += `.lg-dim > input:nth-of-type(${i}):checked ~ .lg-dimbar label:nth-of-type(${i}){color:#111;font-weight:700;border-bottom-color:#111;}`
      + `.lg-dim > input:nth-of-type(${i}):checked ~ .lg-dimpane.d${i}{display:block;}`;
  }
  for (let i = 1; i <= nXi; i++) {
    css += `.lg-xi-car > input:nth-of-type(${i}):checked ~ .lg-xi-pane.x${i - 1}{display:block;}`;
  }
  return css;
}

const IconCal = () => (<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M8 3v4M16 3v4M3 10h18" /></svg>);
const IconTv = () => (<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="3" y="7" width="18" height="12" rx="2" /><path d="M8 3l4 4 4-4" /></svg>);
const IconChev = () => (<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg>);
const IconShare = () => (<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 15V4M8 8l4-4 4 4M5 14v5h14v-5" /></svg>);

function FormBadges({ form }: { form: ('W' | 'D' | 'L')[] }) {
  if (!form || !form.length) return <span className="lg-none">—</span>;
  return (
    <span className="lg-form">
      {form.map((r, i) => (
        <i key={i} className={`f ${r.toLowerCase()}`}>{r === 'W' ? '胜' : r === 'D' ? '平' : '负'}</i>
      ))}
    </span>
  );
}

function OverviewTable({ rows, forms }: { rows: any[]; forms: Record<string, TeamForm> }) {
  const n = rows.length;
  return (
    <table className="lg-tbl lg-tbl-ov">
      <thead><tr>
        <th className="c-rk">#</th><th className="c-team" />
        <th>场</th><th>胜</th><th>平</th><th>负</th><th>+/-</th><th>净</th><th>分</th>
        <th className="c-form">最近5场战绩</th><th className="c-next">之后</th>
      </tr></thead>
      <tbody>
        {rows.length ? rows.map((r: any, i: number) => {
          const pos = Number(r.pos ?? i + 1);
          const f = forms[String(r.id)] || { form: [], next: null };
          const gd = typeof r.gd === 'number' ? (r.gd > 0 ? `+${r.gd}` : String(r.gd)) : val(r.gd);
          const zone = pos <= 4 ? 'z-top' : pos === 5 ? 'z-eu' : pos >= n - 2 ? 'z-rel' : '';
          return (
            <tr key={r.id || i}>
              <td className="c-rk">{pos}{zone ? <i className={`lg-zone ${zone}`} /> : null}</td>
              <td className="c-team">
                {r.id ? <img className="lg-crest" src={teamCrest(r.id)} alt="" loading="lazy" /> : null}
                <span>{val(r.name || r.short)}</span>
              </td>
              <td>{val(r.played)}</td><td>{val(r.wins)}</td><td>{val(r.draws)}</td><td>{val(r.losses)}</td>
              <td className="c-gf">{val(r.gf)}</td><td className="c-gd">{gd}</td><td className="c-pts">{val(r.pts)}</td>
              <td className="c-form"><FormBadges form={f.form} /></td>
              <td className="c-next">
                {f.next?.id ? (
                  <img className="lg-crest lg-next-c" src={teamCrest(f.next.id)} alt={f.next.name} title={f.next.name} loading="lazy" />
                ) : <span className="lg-none">—</span>}
              </td>
            </tr>
          );
        }) : <tr><td colSpan={11} className="lg-empty">暂无数据</td></tr>}
      </tbody>
    </table>
  );
}

function FullTable({ rows }: { rows: any[] }) {
  return (
    <table className="lg-tbl">
      <thead><tr>
        <th className="c-rk">#</th><th className="c-team">球队</th>
        <th>场</th><th>胜</th><th>平</th><th>负</th><th>+/-</th><th>净</th><th>分</th>
      </tr></thead>
      <tbody>
        {rows.length ? rows.map((r: any, i: number) => {
          const gd = typeof r.gd === 'number' ? (r.gd > 0 ? `+${r.gd}` : String(r.gd)) : val(r.gd);
          return (
            <tr key={r.id || i}>
              <td className="c-rk">{val(r.pos ?? i + 1)}</td>
              <td className="c-team">
                {r.id ? <img className="lg-crest" src={teamCrest(r.id)} alt="" loading="lazy" /> : null}
                <span>{val(r.name || r.short)}</span>
              </td>
              <td>{val(r.played)}</td><td>{val(r.wins)}</td><td>{val(r.draws)}</td><td>{val(r.losses)}</td>
              <td className="c-gf">{val(r.gf)}</td><td className="c-gd">{gd}</td><td className="c-pts">{val(r.pts)}</td>
            </tr>
          );
        }) : <tr><td colSpan={9} className="lg-empty">暂无数据</td></tr>}
      </tbody>
    </table>
  );
}

function DimensionTables({ tables }: { tables: any }) {
  const all = tables || {};
  return (
    <div className="lg-dim">
      {DIMS.map((_, i) => (
        <input key={i} type="radio" name="lg-dim" id={`lg-dim-${i}`} className="lg-radio" defaultChecked={i === 0} />
      ))}
      <div className="lg-dimbar">
        {DIMS.map(([key, label], i) => <label htmlFor={`lg-dim-${i}`} key={key}>{label}</label>)}
      </div>
      {DIMS.map(([key], i) => (
        <div className={`lg-dimpane d${i + 1}`} key={key}><FullTable rows={all[key] || []} /></div>
      ))}
    </div>
  );
}

function WorldCupGroups({ info }: { info: WorldCupInfo }) {
  if (!info.groups.length) return <div className="lg-empty">暂无数据</div>;
  return (
    <div className="lg-wcwrap">
      {info.champion ? (
        <div className="lg-wcchamp">
          <span className="lg-wcchamp-t">冠军</span>
          <b>{info.champion}</b>
          {info.runnerUp ? <span className="lg-wcchamp-r">亚军 {info.runnerUp}</span> : null}
        </div>
      ) : null}
      <div className="lg-groups">
        {info.groups.map((g) => (
          <div className="lg-gcard" key={g.key}>
            <div className="lg-gcard-h">{g.label}</div>
            <table className="lg-tbl lg-gtbl">
              <thead><tr>
                <th className="c-rk">#</th><th className="c-team" />
                <th>场</th><th>胜</th><th>平</th><th>负</th><th>+/-</th><th>分</th>
              </tr></thead>
              <tbody>
                {g.rows.map((r) => (
                  <tr key={r.name}>
                    <td className="c-rk">{r.rank}</td>
                    <td className="c-team">
                      {r.flag ? <img className="lg-flag" src={`${BASE}/assets/logo/flags/${r.flag}.png`} alt="" loading="lazy" /> : null}
                      <span>{r.name}</span>
                    </td>
                    <td>{r.p}</td><td>{r.w}</td><td>{r.d}</td><td>{r.l}</td>
                    <td className="c-gf">{r.gd > 0 ? `+${r.gd}` : r.gd}</td>
                    <td className="c-pts">{r.pts}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </div>
    </div>
  );
}

function PlayerChip({ p }: { p: any }) {
  const img = /^\d+$/.test(String(p.id || ''))
    ? `https://images.fotmob.com/image_resources/playerimages/${p.id}.png` : '';
  return (
    <div className="lg-pl">
      <span className="lg-pl-rate">{Number(p.rating).toFixed(1)}</span>
      <span className="lg-pl-av">{img ? <img src={img} alt="" loading="lazy" referrerPolicy="no-referrer" /> : <i />}</span>
      <span className="lg-pl-nm">{p.name}</span>
    </div>
  );
}

function TeamOfWeek({ rounds }: { rounds: { round: string; label: string; players: any[] }[] }) {
  if (!rounds?.length) return null;
  const n = rounds.length;
  return (
    <section className="lg-card lg-xi">
      <div className="lg-xi-head"><h3>本周最佳阵容</h3><span className="lg-xi-share" aria-hidden="true"><IconShare /></span></div>
      <div className="lg-xi-car">
        {rounds.map((_, i) => (
          <input key={i} type="radio" name="lg-xi" id={`lg-xi-${i}`} className="lg-xi-radio" defaultChecked={i === 0} />
        ))}
        {rounds.map((rd, i) => {
          const byLine = (ln: string) => (rd.players || []).filter((p: any) => p.line === ln);
          const lines = [byLine('F'), byLine('M'), byLine('D'), byLine('GK')].filter((x) => x.length);
          return (
            <div className={`lg-xi-pane x${i}`} key={i}>
              <div className="lg-xi-nav">
                <label htmlFor={`lg-xi-${(i - 1 + n) % n}`} className="lg-xi-arrow" aria-label="上一轮">‹</label>
                <span className="lg-xi-round">{rd.label}<IconChev /></span>
                <label htmlFor={`lg-xi-${(i + 1) % n}`} className="lg-xi-arrow" aria-label="下一轮">›</label>
              </div>
              <div className="lg-pitch">
                <i className="lg-pk mk-half" /><i className="lg-pk mk-circle" />
                <i className="lg-pk mk-box top" /><i className="lg-pk mk-box bot" />
                <i className="lg-pk mk-six top" /><i className="lg-pk mk-six bot" />
                {lines.map((line, ri) => (
                  <div className="lg-pitch-row" key={ri}>
                    {line.map((p: any, pi: number) => <PlayerChip key={pi} p={p} />)}
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}

function TopList({ items, label }: { items: any[]; label: string }) {
  return (
    <div className="lg-card lg-mini">
      <div className="lg-mini-h">{label}</div>
      {items?.length ? items.slice(0, 6).map((p: any, i: number) => (
        <div className="lg-toprow" key={i}>
          <span className="lg-rank">{i + 1}</span>
          <span className="lg-tn"><b>{val(p.name)}</b><small>{val(p.team)}</small></span>
          <span className="lg-tv">{val(p.value)}</span>
        </div>
      )) : <div className="lg-empty">暂无数据</div>}
    </div>
  );
}

const statFmt = (s: any, v: any) => {
  if (typeof v !== 'number') return val(v);
  if (s?.fractions) return v.toFixed(s.fractions);
  return Number.isInteger(v) && Math.abs(v) >= 100000 ? v.toLocaleString('en-US') : v;
};

function StatCards({ items }: { items: any[] }) {
  if (!items?.length) return <div className="lg-empty">暂无数据</div>;
  return (
    <div className="lg-statgrid">
      {items.map((s: any, i: number) => (
        <div className="lg-statcard" key={i}>
          <div className="lg-sc-h">{statLabel(s.header || s.category || s.stat)}</div>
          <div className="lg-sc-top"><b>{val(s.leader || s.name)}</b><span className="lg-sc-v">{statFmt(s, s.leader_value ?? s.value)}</span></div>
          {s.top3?.length ? (
            <div className="lg-sc-sub">{s.top3.map((t: any) => `${val(t.name)} ${statFmt(s, t.value)}`).join(' · ')}</div>
          ) : s.sub ? <div className="lg-sc-sub">{val(s.sub)}</div> : null}
        </div>
      ))}
    </div>
  );
}

function roundLabel(r: string): string {
  return /^\d+$/.test(r) ? `第${r}轮` : r;
}

function FixturesPane({ fixtures }: { fixtures: Fixture[] }) {
  const map = new Map<string, Fixture[]>();
  for (const f of fixtures) {
    const r = String(f.round || '');
    if (!map.has(r)) map.set(r, []);
    map.get(r)!.push(f);
  }
  for (const arr of map.values()) arr.sort((a, b) => String(a.utc || '').localeCompare(String(b.utc || '')));
  const keys = [...map.keys()].sort((a, b) => String(map.get(a)?.[0]?.utc || '').localeCompare(String(map.get(b)?.[0]?.utc || '')));
  const doneKeys = keys.filter((k) => (map.get(k) || []).length > 0 && (map.get(k) || []).every((f) => f.finished));
  const pendKeys = keys.filter((k) => !doneKeys.includes(k));
  const show = [...doneKeys.slice(-3), ...pendKeys.slice(0, 4)];
  return (
    <div className="lg-fixwrap">
      {show.length ? show.map((k) => (
        <div className="lg-fixround" key={k}>
          <div className="lg-fixrh">{roundLabel(k)}</div>
          {(map.get(k) || []).map((m, i) => (
            <div className="lg-fixrow" key={m.id || i}>
              <span className="lg-fixt">{m.finished ? '全场' : beijingTime(m.utc)}</span>
              <span className="lg-fixh">
                <span className="lg-fixname">{val(m.home?.name)}</span>
                {m.home?.id ? <img className="lg-crest" src={teamCrest(m.home.id)} alt="" loading="lazy" /> : null}
              </span>
              <span className={`lg-fixscore${m.finished ? '' : ' up'}`}>{m.finished ? val(m.score) : 'VS'}</span>
              <span className="lg-fixa">
                {m.away?.id ? <img className="lg-crest" src={teamCrest(m.away.id)} alt="" loading="lazy" /> : null}
                <span className="lg-fixname">{val(m.away?.name)}</span>
              </span>
            </div>
          ))}
        </div>
      )) : <div className="lg-empty">暂无数据</div>}
    </div>
  );
}

type Props = { league: any; name: string };

export default function LeaguePage({ league, name }: Props) {
  const crest = leagueCrestUrl(name);
  const fixtures = getLeagueFixtures(name);
  const forms = teamFormAndNext(fixtures);
  const xi = getLeagueXi(name);
  const news = getLeagueNews(name);
  const top = league?.top || {};
  const stats = league?.stats || {};
  const transfers = league?.transfers || [];
  const seasons = league?.seasons || [];
  const rows = league?.table?.tables?.all || [];
  const wc = name === '世界杯' ? getWorldCupInfo() : null;
  return (
    <>
      <header className="site"><div className="wrap">
        <Link className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></Link>
        <nav className="site">
          <Link className="active" href="/">赛事</Link><Link href="/data">数据</Link><Link href="/features">功能</Link>
        </nav>
      </div></header>
      <main className="wrap">
        <div className="lg-page">
          <div className="lg-hero">
            <div className="lg-hero-top">
              <div className="lg-hero-id">
                {crest ? <img className="lg-hero-logo" src={crest} alt="" /> : <span className="lg-hero-ph">◉</span>}
                <div className="lg-hero-txt">
                  <h1 className="lg-hero-name">{val(league?.name || name)}</h1>
                  <div className="lg-hero-country">{countryName(league?.country)}</div>
                </div>
              </div>
              <div className="lg-hero-acts">
                <span className="lg-chip"><IconCal />同步至日历</span>
                <span className="lg-chip"><IconTv />电视节目表</span>
                <span className="lg-chip">{val(league?.season)}<IconChev /></span>
                <span className="lg-follow">关注</span>
              </div>
            </div>
          </div>
          <div className="lg-root">
            {TABS.map((_, i) => (
              <input key={i} type="radio" name="lg-tab" id={`lg-t-${i}`} className="lg-radio" defaultChecked={i === 0} />
            ))}
            <style dangerouslySetInnerHTML={{ __html: checkedCss(TABS.length, Math.max(0, xi.length)) }} />
            <div className="lg-tabbar">
              {TABS.map((t, i) => <label htmlFor={`lg-t-${i}`} key={t}>{t}</label>)}
            </div>
            <div className="lg-panes">
              <div className="lg-pane t1">
                {wc ? (
                  <div className="lg-grid">
                    <div className="lg-maincol">
                      <div className="lg-card lg-card-tbl"><WorldCupGroups info={wc} /></div>
                    </div>
                    <aside className="lg-sidecol">
                      <TeamOfWeek rounds={xi} />
                    </aside>
                  </div>
                ) : (
                  <div className="lg-grid">
                    <div className="lg-maincol">
                      <div className="lg-card lg-card-tbl"><OverviewTable rows={rows} forms={forms} /></div>
                    </div>
                    <aside className="lg-sidecol">
                      <TeamOfWeek rounds={xi} />
                    </aside>
                  </div>
                )}
              </div>
              <div className="lg-pane t2">
                <div className="lg-card">{wc ? <WorldCupGroups info={wc} /> : <DimensionTables tables={league?.table?.tables} />}</div>
              </div>
              <div className="lg-pane t3">
                <div className="lg-card"><FixturesPane fixtures={fixtures} /></div>
              </div>
              <div className="lg-pane t4">
                <div className="lg-grid2">
                  <TopList items={top.rating} label="评分榜" />
                  <TopList items={top.goals} label="射手榜" />
                  <TopList items={top.assists} label="助攻榜" />
                </div>
                <StatCards items={stats.players || []} />
              </div>
              <div className="lg-pane t5">
                <StatCards items={stats.teams || []} />
              </div>
              <div className="lg-pane t6">
                <div className="lg-card lg-listcard">
                  {transfers.length ? transfers.map((t: any, i: number) => (
                    <div className="lg-trrow" key={i}>
                      <span className="lg-trname">{val(t.playerName || t.name)}</span>
                      <span className="lg-trfrom">{val(t.fromClub || t.fromTeam)}</span>
                      <span className="lg-trarrow">→</span>
                      <span className="lg-trto">{val(t.toClub || t.toTeam)}</span>
                      <span className="lg-trfee">{val(typeof t.fee === 'object' ? t.fee?.feeText : t.fee ?? t.feeText)}</span>
                    </div>
                  )) : <div className="lg-empty">暂无数据</div>}
                </div>
              </div>
              <div className="lg-pane t7">
                <div className="lg-card lg-listcard">
                  {seasons.length ? seasons.map((s: any, i: number) => (
                    <div className="lg-season" key={i}>
                      <span>{val(s.seasonName || s.name)}</span><small>{val(s.championName || s.champion || '')}</small>
                    </div>
                  )) : <div className="lg-empty">暂无数据</div>}
                </div>
              </div>
              <div className="lg-pane t8">
                <div className="lg-card lg-listcard">
                  {news.length ? news.map((n: any, i: number) => (
                    <Link className="lg-newsrow" href={`/news/${n.slug}`} key={i}>
                      <span className="lg-newstitle">{val(n.title)}</span>
                      <small>{val(n.time)}</small>
                    </Link>
                  )) : <div className="lg-empty">暂无数据</div>}
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </>
  );
}
