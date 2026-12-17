import Link from 'next/link';
import { getAllMatches, leagueCrestUrl, BASE } from '../lib/data';
import './league.css';

const TABS = ['概览', '积分榜', '赛程', '数据', '转会', '赛季'];
const DIMS: [string, string][] = [['all', '总榜'], ['home', '主场'], ['away', '客场'], ['form', '近况'], ['xg', 'xG']];
const DASH = '—';
const val = (v: any) => (v === null || v === undefined || v === '' ? DASH : v);

type Props = { league: any; name: string };

function checkedCss(): string {
  let css = '';
  for (let i = 1; i <= 6; i++) {
    css += `.lg6-root > input:nth-of-type(${i}):checked ~ .lg6-tabbar label:nth-of-type(${i}){color:#111;font-weight:700;border-bottom-color:#111;}`
      + `.lg6-root > input:nth-of-type(${i}):checked ~ .lg6-panes .lg6-pane-wrap.p${i}{display:block;}`;
  }
  for (let i = 0; i < 5; i++) {
    css += `#lg6-d${i}:checked ~ .lg6-dimlabel label:nth-of-type(${i + 1}){color:#111;font-weight:700;border-bottom-color:#111;}`
      + `#lg6-d${i}:checked ~ .lg6-pane.p${i + 1}{display:block;}`;
  }
  return css;
}

function StandingTable({ rows, overview = false }: { rows: any[]; overview?: boolean }) {
  return (
    <table className="lg6-tbl">
      <thead><tr>
        <th>#</th><th>球队</th><th>场</th><th>胜</th><th>平</th><th>负</th><th>进/失</th><th>净</th>
        {overview ? <th>近况</th> : null}<th>分</th>
      </tr></thead>
      <tbody>
        {rows.length ? rows.map((r: any, i: number) => (
          <tr key={i}>
            <td className="lg6-rk">{val(r.pos ?? i + 1)}</td>
            <td className="lg6-team">
              {r.id ? <img className="lg6-crest" src={`${BASE}/assets/logo/fmteams/${r.id}.png`} alt="" loading="lazy" /> : null}
              <span>{val(r.name || r.short)}</span>
            </td>
            <td>{val(r.played)}</td><td>{val(r.wins)}</td><td>{val(r.draws)}</td><td>{val(r.losses)}</td>
            <td>{val(r.gf)}</td><td className="lg6-gd">{typeof r.gd === 'number' && r.gd >= 0 ? `+${r.gd}` : val(r.gd)}</td>
            {overview ? <td><span className="lg6-none">—</span></td> : null}
            <td className="lg6-pts">{val(r.pts)}</td>
          </tr>
        )) : <tr><td colSpan={overview ? 10 : 9} className="lg6-empty">—</td></tr>}
      </tbody>
    </table>
  );
}

function DimensionTables({ tables }: { tables: any }) {
  const all = tables || {};
  return (
    <div className="lg6-tabs">
      {DIMS.map((_, i) => (
        <input key={i} type="radio" name="lg6-d" className="lg6-focus" id={`lg6-d${i}`} defaultChecked={i === 0} />
      ))}
      <div className="lg6-dimlabel">
        {DIMS.map(([key, label], i) => <label htmlFor={`lg6-d${i}`} key={key}>{label}</label>)}
      </div>
      {DIMS.map(([key], i) => (
        <div className={`lg6-pane p${i + 1}`} key={key}>
          <div className="lg6-card"><StandingTable rows={all[key] || []} /></div>
        </div>
      ))}
    </div>
  );
}

function TopList({ items, label }: { items: any[]; label: string }) {
  return (
    <div className="lg6-mini">
      <div className="lg6-mini-h">{label}</div>
      {items?.length ? items.slice(0, 5).map((p: any, i: number) => (
        <div className="lg6-toprow" key={i}>
          <span className="lg6-rank">{i + 1}</span>
          {p.imageUrl || p.photo ? <img className="lg6-head" src={p.imageUrl || p.photo} alt="" /> : null}
          <span className="lg6-tn"><b>{val(p.name)}</b><small>{val(p.team)}</small></span>
          <span className="lg6-tv">{val(p.value)}</span>
        </div>
      )) : <div className="lg6-empty">—</div>}
    </div>
  );
}

export default function LeaguePage({ league, name }: Props) {
  const crest = leagueCrestUrl(name);
  const hit = (() => {
    const s = getAllMatches().flatMap((d) => d.matches)
      .filter((m) => m.competition === name && m.result?.direction_hit != null);
    return s.length ? `${(s.filter((m) => m.result.direction_hit).length / s.length * 100).toFixed(1)}%` : '—';
  })();
  const top = league?.top || {};
  const stats = league?.stats || {};
  const recent = league?.recent || [];
  const transfers = league?.transfers || [];
  const seasons = league?.seasons || [];
  return (
    <>
      <header className="site"><div className="wrap">
        <Link className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></Link>
        <nav className="site">
          <Link className="active" href="/">赛事</Link><Link href="/data">数据</Link><Link href="/features">功能</Link>
        </nav>
      </div></header>
      <main className="wrap">
        <div className="lg-page lg6-page">
          <div className="lg6-hero">
            {crest ? <img className="lg6-hero-crest" src={crest} alt={val(league?.name)} /> : <span className="lg6-ph">◉</span>}
            <div className="lg6-hero-txt">
              <div className="lg6-hero-title">{val(league?.name || name)}</div>
              <div className="lg6-hero-sub">{val(league?.country)} · {val(league?.season)}</div>
            </div>
            <span className="lg6-badge">方向命中 <b>{hit}</b></span>
            <Link className="lg6-pill" href="/leagues">全部联赛</Link>
          </div>
          <div className="lg6-root">
            {TABS.map((_, i) => (
              <input key={i} type="radio" name="lg6-tab" className="lg6-focus" id={`lg6-t${i}`} defaultChecked={i === 0} />
            ))}
            <style dangerouslySetInnerHTML={{ __html: checkedCss() }} />
            <div className="lg6-tabbar">
              {TABS.map((t, i) => <label htmlFor={`lg6-t${i}`} key={t}>{t}</label>)}
            </div>
            <div className="lg6-panes">
              <div className="lg6-pane-wrap p1">
                <div className="lg6-grid">
                  <div className="lg6-maincol"><div className="lg6-card"><StandingTable rows={league?.table?.tables?.all || []} overview /></div></div>
                  <div className="lg6-sidecol">
                    <TopList items={top.rating} label="评分榜" />
                    <TopList items={top.goals} label="射手榜" />
                    <TopList items={top.assists} label="助攻榜" />
                  </div>
                </div>
              </div>
              <div className="lg6-pane-wrap p2"><DimensionTables tables={league?.table?.tables} /></div>
              <div className="lg6-pane-wrap p3">
                {recent.length ? recent.map((m: any, i: number) => (
                  <div className="lg6-fixrow" key={i}>
                    <span className="lg6-fixstatus">{val(m.date || m.time)}</span>
                    <span className="lg6-fixteam">{val(m.home?.name || m.home)}</span>
                    <b className="lg6-fixscore">{val(m.score ?? `${val(m.homeScore)}-${val(m.awayScore)}`)}</b>
                    <span className="lg6-fixteam">{val(m.away?.name || m.away)}</span>
                  </div>
                )) : <div className="lg6-empty">—</div>}
              </div>
              <div className="lg6-pane-wrap p4">
                <div className="lg6-sec-h">球员 / 球队数据榜</div>
                <div className="lg6-statgrid">
                  {[...(stats.players || []), ...(stats.teams || [])].map((s: any, i: number) => (
                    <div className="lg6-statcard" key={i}>
                      <div className="lg6-sc-h">{val(s.header || s.category || s.stat)}</div>
                      <div className="lg6-sc-top"><b>{val(s.leader || s.name)}</b><span className="lg6-sc-v">{val(s.leader_value ?? s.value)}</span></div>
                      {s.top3?.length ? <div className="lg6-sc-sub">{s.top3.map((t: any) => `${val(t.name)} ${val(t.value)}`).join(' · ')}</div> : s.sub ? <div className="lg6-sc-sub">{val(s.sub)}</div> : null}
                    </div>
                  ))}
                </div>
              </div>
              <div className="lg6-pane-wrap p5">
                {transfers.length ? transfers.map((t: any, i: number) => (
                  <div className="lg6-trrow" key={i}>
                    <span className="lg6-trname">{val(t.playerName || t.name)}</span>
                    <span className="lg6-trfrom">{val(t.fromClub || t.fromTeam)}</span>
                    <span className="lg6-trarrow">→</span>
                    <span className="lg6-trto">{val(t.toClub || t.toTeam)}</span>
                    <span className="lg6-trfee">{val(typeof t.fee === 'object' ? t.fee?.feeText : t.fee ?? t.feeText)}</span>
                  </div>
                )) : <div className="lg6-empty">—</div>}
              </div>
              <div className="lg6-pane-wrap p6">
                <div className="lg6-seasons">
                  {seasons.length ? seasons.map((s: any, i: number) => (
                    <div className="lg6-season" key={i}>{val(s.seasonName || s.name)}<small>{val(s.championName || s.champion || '')}</small></div>
                  )) : <div className="lg6-empty">—</div>}
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </>
  );
}
