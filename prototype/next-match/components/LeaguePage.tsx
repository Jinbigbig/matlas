import Link from 'next/link';
import SiteHeader from './SiteHeader';
import { BASE, leagueCrestUrl } from '../lib/data';
import {
  getLeagueFixtures, getLeagueXi, getLeagueNews, teamFormAndNext, countryNameZh, beijingTime, statLabel, getTeamIdForName, teamZhName,
  getWorldCupInfo, type Fixture, type TeamForm, type WorldCupInfo,
} from '../lib/leagueOverview';
import './league.css';

const TABS = ['总览', '积分榜', '赛程', '球员数据', '球队数据', '转会', '赛季', '新闻'];
const DIMS: [string, string][] = [['all', '全部'], ['home', '主场'], ['away', '客场'], ['form', '近5场'], ['xg', 'xG']];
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

function LeagueLegend({ legend }: { legend: any[] }) {
  if (!legend?.length) return null;
  const names: Record<string, string> = {
    championsleague: '欧冠', europaleague: '欧联', relegation: '降级',
    europa_conference_league: '欧协联', tr_afcchampionsleague: '亚冠',
    promotion: '升级', playoff: '升级附加赛', championshipplayoff: '升级附加赛',
  };
  return (
    <div className="lg-zones">
      {legend.slice(0, 4).map((g: any, i: number) => {
        const txt = names[g.tKey] || (g.title ? String(g.title) : g.tKey || '');
        const target = g.targetLeague?.name ? ` → ${g.targetLeague.name}` : '';
        return <span key={i}><i style={{ background: g.color || '#9f9f9f' }} />{txt}{target}</span>;
      })}
    </div>
  );
}

function zoneColorFor(index: number, pos: number, legend: any[]): string {
  const hit = (legend || []).find((g: any) => (g.indices || []).includes(index) || (g.indices || []).includes(pos - 1));
  return hit?.color || '';
}

function OverviewTable({ rows, forms, legend }: { rows: any[]; forms: Record<string, TeamForm>; legend?: any[] }) {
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
          const zcolor = zoneColorFor(i, pos, legend || []);
          return (
            <tr key={r.id || i}>
              <td className="c-rk">{pos}{zone ? <i className={`lg-zone ${zone}`} style={zcolor ? { background: zcolor } : undefined} /> : null}</td>
              <td className="c-team">
                {r.id ? <img className="lg-crest" src={teamCrest(r.id)} alt="" loading="lazy" /> : null}
                <span>{val(teamZhName(String(r.name || r.short || ''), r.id))}</span>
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

function FullTable({ rows, forms, legend }: { rows: any[]; forms: Record<string, TeamForm>; legend?: any[] }) {
  return (
    <table className="lg-tbl lg-tbl-full">
      <thead><tr>
        <th className="c-rk">#</th><th className="c-team">球队</th>
        <th>场</th><th>胜</th><th>平</th><th>负</th><th>+/-</th><th>净</th><th>分</th>
        <th className="c-form">近5场</th><th className="c-next">之后</th>
      </tr></thead>
      <tbody>
        {rows.length ? rows.map((r: any, i: number) => {
          const gd = typeof r.gd === 'number' ? (r.gd > 0 ? `+${r.gd}` : String(r.gd)) : val(r.gd);
          const pos = Number(r.pos ?? i + 1);
          const f = forms[String(r.id)] || { form: [], next: null };
          const zcolor = zoneColorFor(i, pos, legend || []);
          return (
            <tr key={r.id || i}>
              <td className="c-rk">{val(r.pos ?? i + 1)}{zcolor ? <i className="lg-zone" style={{ background: zcolor }} /> : null}</td>
              <td className="c-team">
                {r.id ? <img className="lg-crest" src={teamCrest(r.id)} alt="" loading="lazy" /> : null}
                <span>{val(teamZhName(String(r.name || r.short || ''), r.id))}</span>
              </td>
              <td>{val(r.played)}</td><td>{val(r.wins)}</td><td>{val(r.draws)}</td><td>{val(r.losses)}</td>
              <td className="c-gf">{val(r.gf)}</td><td className="c-gd">{gd}</td><td className="c-pts">{val(r.pts)}</td>
              <td className="c-form"><FormBadges form={f.form} /></td>
              <td className="c-next">{f.next?.id ? (
                <img className="lg-crest lg-next-c" src={teamCrest(f.next.id)} alt={f.next.name} title={f.next.name} loading="lazy" />
              ) : <span className="lg-none">—</span>}</td>
            </tr>
          );
        }) : <tr><td colSpan={11} className="lg-empty">暂无数据</td></tr>}
      </tbody>
    </table>
  );
}

function DimensionTables({ tables, forms, legend }: { tables: any; forms: Record<string, TeamForm>; legend?: any[] }) {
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
        <div className={`lg-dimpane d${i + 1}`} key={key}><FullTable rows={all[key] || []} forms={forms} legend={legend} /></div>
      ))}
      <LeagueLegend legend={legend || []} />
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

function TopPlayersStrip({ top }: { top: any }) {
  const cols: [string, string][] = [['rating', '评分最高'], ['goals', '射手榜'], ['assists', '助攻榜']];
  return (
    <div className="lg-topstrip">
      {cols.map(([key, label]) => {
        const items = top?.[key] || [];
        return (
          <div className="lg-topcol" key={key}>
            <div className="lg-topcol-h">{label}</div>
            {items.length ? items.slice(0, 3).map((p: any, i: number) => {
              const img = /^\d+$/.test(String(p.id || '')) ? `https://images.fotmob.com/image_resources/playerimages/${p.id}.png` : '';
              const bg = p.colors?.lightMode || '#334155';
              const fg = p.colors?.fontLightMode || '#fff';
              const text = key === 'rating' ? Number(p.value).toFixed(2) : val(p.value);
              return (
                <div className="lg-topplayer" key={i}>
                  <span className="lg-topplayer-av">{img ? <img src={img} alt="" loading="lazy" referrerPolicy="no-referrer" /> : <i>{String(p.name || '?').slice(0, 1)}</i>}</span>
                  <span className="lg-topplayer-txt"><b>{val(p.name)}</b><small>{p.team_id ? <img className="lg-top-crest" src={teamCrest(p.team_id)} alt="" loading="lazy" /> : null}{val(teamZhName(String(p.team || ''), p.team_id))}</small></span>
                  <span className="lg-topplayer-val" style={{ background: bg, color: fg }}>{text}</span>
                </div>
              );
            }) : <div className="lg-empty">暂无数据</div>}
            <label htmlFor="lg-t-3" className="lg-topall">全部</label>
          </div>
        );
      })}
    </div>
  );
}

function LeagueNewsGrid({ items, limit = 6, title = '新闻' }: { items: any[]; limit?: number; title?: string }) {
  const rows = (items || []).slice(0, limit);
  return (
    <section className="lg-newsblock">
      <div className="lg-newsblock-h">{title}</div>
      {rows.length ? (
        <div className="lg-newsgrid">
          {rows.map((n: any, i: number) => (
            <Link className="lg-news-card" href={`/news/${n.slug}`} key={n.slug || i}>
              <span className="lg-news-card-txt"><b>{val(n.title)}</b><small>{val(n.time || n.source || '')}</small></span>
              {n.img ? <img src={n.img} alt="" loading="lazy" /> : null}
            </Link>
          ))}
        </div>
      ) : <div className="lg-empty">暂无新闻</div>}
      {items.length > limit ? <label htmlFor="lg-t-7" className="lg-news-more">更多新闻</label> : null}
    </section>
  );
}

function dateHeading(utc?: string): string {
  if (!utc) return '';
  const d = new Date(utc);
  if (Number.isNaN(d.getTime())) return '';
  const t = new Date(d.getTime() + 8 * 3600 * 1000);
  const wd = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'][t.getUTCDay()];
  return `${t.getUTCFullYear() === new Date().getFullYear() ? '' : `${t.getUTCFullYear()}年`}${t.getUTCMonth() + 1}月${t.getUTCDate()}日 ${wd}`;
}

function LeagueScheduleAside({ fixtures, recent }: { fixtures: Fixture[]; recent?: any[] }) {
  const upcoming = [...fixtures].filter((f) => !f.finished).sort((a, b) => String(a.utc || '').localeCompare(String(b.utc || ''))).slice(0, 16);
  const past: Fixture[] = [...(recent || [])].sort((a: any, b: any) => String(b.time || '').localeCompare(String(a.time || ''))).slice(0, 12).map((r: any) => ({
    id: String(r.id || ''), utc: String(r.time || ''), finished: true, score: String(r.score || ''),
    home: r.home, away: r.away,
  }));
  const isRecent = !upcoming.length;
  const rows = isRecent ? past : upcoming;
  if (!rows.length) return null;
  const groups: [string, Fixture[]][] = [];
  for (const f of rows) {
    const h = dateHeading(f.utc);
    const g = groups.find((x) => x[0] === h);
    if (g) g[1].push(f); else groups.push([h, [f]]);
  }
  return (
    <section className="lg-card lg-sched">
      <div className="lg-sched-h">{isRecent ? '近期赛果' : '赛程'}</div>
      {groups.map(([head, arr]) => (
        <div className="lg-sched-group" key={head}>
          <div className="lg-sched-day">{head}</div>
          {arr.map((m, i) => (
            <div className="lg-sched-row" key={m.id || i}>
              <span className="lg-sched-home">{val(teamZhName(String(m.home?.name || ''), m.home?.id))}</span>
              {m.home?.id ? <img className="lg-crest" src={teamCrest(m.home.id)} alt="" loading="lazy" /> : null}
              <span className={`lg-sched-time${isRecent ? ' score' : ''}`}>{isRecent ? val(m.score) : beijingTime(m.utc).slice(-5)}</span>
              {m.away?.id ? <img className="lg-crest" src={teamCrest(m.away.id)} alt="" loading="lazy" /> : null}
              <span className="lg-sched-away">{val(teamZhName(String(m.away?.name || ''), m.away?.id))}</span>
            </div>
          ))}
        </div>
      ))}
    </section>
  );
}

const statFmt = (s: any, v: any) => {
  if (typeof v !== 'number') return val(v);
  if (s?.fractions) return v.toFixed(s.fractions);
  if (Number.isInteger(v)) return v.toLocaleString('en-US');
  return v.toLocaleString('en-US', { maximumFractionDigits: 1 });
};

function StatCards({ items, kind, playerMeta, teamIdByName }: {
  items: any[]; kind: 'players' | 'teams'; playerMeta: Record<string, any>; teamIdByName: Record<string, string>;
}) {
  if (!items?.length) return <div className="lg-empty">暂无数据</div>;
  return (
    <div className="lg-statgrid lg-statgrid2">
      {items.map((s: any, i: number) => (
        <div className="lg-statcard lg-statcard2" key={i}>
          <div className="lg-sc-h"><span>{statLabel(s.header || s.category || s.stat)}</span><span className="lg-sc-chev">›</span></div>
          {(s.top3?.length ? s.top3.slice(0, 3) : [{ name: s.leader || s.name, value: s.leader_value ?? s.value, rank: 1, team: s.sub }]).map((t: any, j: number) => {
            const meta = kind === 'players' ? playerMeta[String(t.name || '')] : null;
            const img = kind === 'players' && meta?.id ? `https://images.fotmob.com/image_resources/playerimages/${meta.id}.png` : '';
            const tid = kind === 'teams' ? teamIdByName[String(t.name || '')] : (meta?.team_id || teamIdByName[String(t.team || '')]);
            const bg = meta?.colors?.lightMode || (j === 0 ? '#334155' : 'transparent');
            const fg = meta?.colors?.fontLightMode || (j === 0 ? '#fff' : '#111');
            return (
              <div className="lg-sc2-row" key={j}>
                <span className="lg-sc2-rank">{val(t.rank ?? j + 1)}</span>
                <span className="lg-sc2-av">
                  {img ? <img src={img} alt="" loading="lazy" referrerPolicy="no-referrer" /> : tid ? <img src={teamCrest(tid)} alt="" loading="lazy" /> : <i>{String(t.name || '?').slice(0, 1)}</i>}
                </span>
                <span className="lg-sc2-name"><b>{val(kind === 'teams' ? teamZhName(String(t.name || ''), tid) : t.name)}</b>{kind === 'players' && (t.team || meta?.team) ? <small>{val(teamZhName(String(t.team || meta?.team || ''), tid))}</small> : null}</span>
                <span className="lg-sc2-val" style={{ background: bg, color: fg }}>{statFmt(s, t.value)}</span>
              </div>
            );
          })}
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
                <span className="lg-fixname">{val(teamZhName(String(m.home?.name || ''), m.home?.id))}</span>
                {m.home?.id ? <img className="lg-crest" src={teamCrest(m.home.id)} alt="" loading="lazy" /> : null}
              </span>
              <span className={`lg-fixscore${m.finished ? '' : ' up'}`}>{m.finished ? val(m.score) : 'VS'}</span>
              <span className="lg-fixa">
                {m.away?.id ? <img className="lg-crest" src={teamCrest(m.away.id)} alt="" loading="lazy" /> : null}
                <span className="lg-fixname">{val(teamZhName(String(m.away?.name || ''), m.away?.id))}</span>
              </span>
            </div>
          ))}
        </div>
      )) : <div className="lg-empty">暂无数据</div>}
    </div>
  );
}

function moneyShort(v: number): string {
  if (!Number.isFinite(v)) return '—';
  if (Math.abs(v) >= 1e6) return `€${(v / 1e6).toFixed(v % 1e6 ? 2 : 0)}M`;
  if (Math.abs(v) >= 1e3) return `€${Math.round(v / 1e3)}K`;
  return `€${Math.round(v)}`;
}

function feeText(t: any): string {
  if (t?.contractExtension) return '续约';
  const f = t?.fee;
  const key = String(f?.feeText || t?.transferType?.text || '').toLowerCase();
  if (key === 'fee' && typeof f?.value === 'number') return moneyShort(f.value);
  if (key === 'on loan' || t?.onLoan) return '租借';
  if (key === 'free transfer') return '自由转会';
  return '—';
}

function transferDate(iso?: string): string {
  const d = iso ? new Date(iso) : null;
  return d && !Number.isNaN(d.getTime()) ? `${d.getUTCMonth() + 1}月${d.getUTCDate()}日` : '';
}

function TransfersList({ transfers }: { transfers: any[] }) {
  if (!transfers?.length) return <div className="lg-card lg-empty">暂无转会数据</div>;
  return (
    <div className="lg-card lg-trwrap">
      <div className="lg-trhead"><b>已确认</b><span>{transfers.length} 笔</span></div>
      <div className="lg-trcols"><span>转出</span><span>转入</span><span>球员</span><span>费用</span><span>日期</span></div>
      {transfers.map((t: any, i: number) => {
        const pos = typeof t.position === 'object' ? (t.position?.label || '') : (t.position || '');
        const img = t.playerId ? `https://images.fotmob.com/image_resources/playerimages/${t.playerId}.png` : '';
        return (
          <div className="lg-trrow lg-trrow-rich" key={t.playerId || i}>
            <span className="lg-trclub">{t.fromClubId ? <img className="lg-crest" src={teamCrest(t.fromClubId)} alt="" loading="lazy" /> : null}<span>{val(teamZhName(String(t.fromClubFullName || t.fromClub || t.fromTeam || ''), t.fromClubId))}</span></span>
            <span className="lg-trclub"><i className="lg-trarrow">→</i>{t.toClubId ? <img className="lg-crest" src={teamCrest(t.toClubId)} alt="" loading="lazy" /> : null}<span>{val(teamZhName(String(t.toClubFullName || t.toClub || t.toTeam || ''), t.toClubId))}</span></span>
            <span className="lg-trplayer"><span className="lg-trplayer-av">{img ? <img src={img} alt="" loading="lazy" referrerPolicy="no-referrer" /> : <i>{(t.playerName || t.name || '?').slice(0, 1)}</i>}</span><span className="lg-trplayer-txt"><b>{val(t.playerName || t.name)}</b>{pos ? <small>{val(pos)}</small> : null}</span></span>
            <span className="lg-trfee">{feeText(t)}</span>
            <span className="lg-trdate">{transferDate(t.transferDate)}</span>
          </div>
        );
      })}
    </div>
  );
}

function SeasonCards({ seasons, teamIdByName }: { seasons: any[]; teamIdByName: Record<string, string> }) {
  if (!seasons?.length) return <div className="lg-card lg-empty">暂无赛季数据</div>;
  return (
    <div className="lg-seasoncards">
      {seasons.map((s: any, i: number) => {
        const name = s.seasonName || s.name || '';
        const champ = s.championName || s.champion || '';
        const tid = teamIdByName[String(champ)] || '';
        return (
          <div className="lg-seasoncard" key={name || i}>
            <div className="lg-seasoncard-name">{val(name)}</div>
            {champ ? <div className="lg-seasonteam">{tid ? <img className="lg-seasonteam-crest" src={teamCrest(tid)} alt="" loading="lazy" /> : null}<span><b>{val(teamZhName(champ, tid))}</b><small>冠军</small></span></div> : <div className="lg-none">暂无冠军数据</div>}
          </div>
        );
      })}
    </div>
  );
}

type Props = { league: any; name: string };

export default function LeaguePage({ league, name }: Props) {
  // 首页「世界杯」的数据键是历史别名「国际赛」；展示和专属世界杯视图统一按正式名处理。
  const canonicalName = name === '国际赛' ? '世界杯' : name;
  const crest = leagueCrestUrl(name);
  const fixtures = getLeagueFixtures(canonicalName);
  const forms = teamFormAndNext(fixtures);
  const xi = getLeagueXi(canonicalName);
  const news = getLeagueNews(canonicalName, true);
  const top = league?.top || {};
  const stats = league?.stats || {};
  const transfers = league?.transfers || [];
  const seasons = league?.seasons || [];
  const rows = league?.table?.tables?.all || [];
  const legend = league?.table?.legend || [];
  const teamIdByName: Record<string, string> = {};
  for (const r of rows) {
    if (r?.name) teamIdByName[String(r.name)] = String(r.id || '');
    if (r?.short) teamIdByName[String(r.short)] = String(r.id || '');
  }
  const playerMeta: Record<string, any> = {};
  for (const arr of Object.values<any[]>(top || {})) {
    for (const p of arr || []) if (p?.name) playerMeta[String(p.name)] = p;
  }
  for (const s of seasons) {
    const champ = String(s?.championName || s?.champion || '');
    if (champ && !teamIdByName[champ]) {
      const id = getTeamIdForName(champ);
      if (id) teamIdByName[champ] = id;
    }
  }
  const hasTop = Object.values<any[]>(top || {}).some((arr) => Array.isArray(arr) && arr.length > 0);
  for (const arr of [stats?.players || [], stats?.teams || []]) {
    for (const st of arr) for (const t of st?.top3 || []) {
      if (t?.name && !teamIdByName[t.name]) {
        const id = getTeamIdForName(t.name);
        if (id) teamIdByName[t.name] = id;
      }
    }
  }
  const wc = canonicalName === '世界杯' ? getWorldCupInfo() : null;
  return (
    <>
      <SiteHeader active="match" />
      <main className="wrap">
        <div className="lg-page">
          <div className="lg-hero">
            <div className="lg-hero-top">
              <div className="lg-hero-id">
                {crest ? <img className="lg-hero-logo" src={crest} alt="" /> : <span className="lg-hero-ph">◉</span>}
                <div className="lg-hero-txt">
                  <h1 className="lg-hero-name">{val(canonicalName || league?.name)}</h1>
                  <div className="lg-hero-country">{countryNameZh(league?.country)}{league?.season ? ` · ${league.season}` : ''}</div>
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
                      <div className={rows.length ? 'lg-card lg-card-tbl' : 'lg-card'}>
                        {rows.length ? <OverviewTable rows={rows} forms={forms} legend={legend} /> : <FixturesPane fixtures={fixtures} />}
                      </div>
                      {hasTop ? <TopPlayersStrip top={top} /> : null}
                      <LeagueNewsGrid items={news} limit={6} title={news[0]?.competition === canonicalName ? '新闻' : '足球新闻'} />
                    </div>
                    <aside className="lg-sidecol">
                      <TeamOfWeek rounds={xi} />
                      <LeagueScheduleAside fixtures={fixtures} recent={league?.recent || []} />
                    </aside>
                  </div>
                )}
              </div>
              <div className="lg-pane t2">
                {wc ? <div className="lg-card"><WorldCupGroups info={wc} /></div> : rows.length ? (
                  <div className="lg-card"><DimensionTables tables={league?.table?.tables} forms={forms} legend={legend} /></div>
                ) : (
                  <div className="lg-card"><FixturesPane fixtures={fixtures} /></div>
                )}
              </div>
              <div className="lg-pane t3">
                <div className="lg-card"><FixturesPane fixtures={fixtures} /></div>
              </div>
              <div className="lg-pane t4">
                <div className="lg-stats-heading">热门数据</div>
                <StatCards items={stats.players || []} kind="players" playerMeta={playerMeta} teamIdByName={teamIdByName} />
              </div>
              <div className="lg-pane t5">
                <div className="lg-stats-heading">热门数据</div>
                <StatCards items={stats.teams || []} kind="teams" playerMeta={playerMeta} teamIdByName={teamIdByName} />
              </div>
              <div className="lg-pane t6">
                <TransfersList transfers={transfers} />
              </div>
              <div className="lg-pane t7">
                <SeasonCards seasons={seasons} teamIdByName={teamIdByName} />
              </div>
              <div className="lg-pane t8">
                <LeagueNewsGrid items={news} limit={100} title="联赛新闻" />
              </div>
            </div>
          </div>
        </div>
      </main>
    </>
  );
}
