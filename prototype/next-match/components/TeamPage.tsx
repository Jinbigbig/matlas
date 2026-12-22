import SiteHeader from './SiteHeader';
import { BASE, leagueCrestUrl } from '../lib/data';
import {
  getLeagueFixtures, teamZhName, countryNameZh, beijingTime,
  type Fixture,
} from '../lib/leagueOverview';
import './team.css';

type Props = { name: string; leagueName: string; league: any; row: any; detail?: any };

function crest(id: any) {
  return id ? `${BASE}/assets/logo/fmteams/${id}.png` : '';
}

function shortDate(utc?: string) {
  if (!utc) return '';
  const d = new Date(utc);
  if (Number.isNaN(d.getTime())) return '';
  const b = new Date(d.getTime() + 8 * 3600 * 1000);
  return `${b.getUTCMonth() + 1}月${b.getUTCDate()}日`;
}

function parseScore(score: any): [number, number] | null {
  const m = String(score || '').match(/(\d+)\s*[-:]\s*(\d+)/);
  return m ? [Number(m[1]), Number(m[2])] : null;
}

function resultOf(m: Fixture, tid: string): { mine: number; other: number; r: 'w' | 'd' | 'l' } | null {
  const g = parseScore(m.score);
  if (!g) return null;
  const home = String(m.home?.id || '') === tid;
  const mine = home ? g[0] : g[1];
  const other = home ? g[1] : g[0];
  return { mine, other, r: mine > other ? 'w' : mine < other ? 'l' : 'd' };
}

const TABS: [string, string][] = [
  ['总览', '#tm-top'], ['积分榜', '#tm-table'], ['赛程', '#tm-fixtures'], ['阵容', '#tm-squad'],
  ['球员数据', '#tm-playerstats'], ['球队数据', '#tm-teamstats'], ['转会', '#tm-transfers'],
  ['历史', '#tm-history'], ['新闻', '#tm-news'],
];

const STAT_ZH: Record<string, string> = {
  'Top scorer': '最佳射手', 'Assists': '助攻', 'Goals + Assists': '进球 + 助攻', 'FotMob rating': '球队评分',
  'Minutes played': '出场分钟', 'Top speed': '最高速度', 'Total distance': '总跑动距离', 'Total sprints': '冲刺次数',
  'Distance per 90': '每90分钟跑动', 'Sprints per 90': '每90分钟冲刺', 'Goals per 90': '每90分钟进球',
  'Expected goals (xG)': '预期进球', 'Goals per match': '场均进球', 'Goals conceded per match': '场均失球',
  'Average possession': '平均控球率', 'Distance per match': '场均跑动', 'Clean sheets': '零封场次',
  'Attendance': '场均观众', 'Expected goals': '预期进球', 'xG difference': '预期进球差',
  'Shots on target per match': '场均射正', 'Big chances': '绝佳机会', 'Big chances missed': '错失绝佳机会',
};

export default function TeamPage({ name, leagueName, league, row, detail }: Props) {
  const tid = String(row.id || '');
  const all = getLeagueFixtures(leagueName)
    .filter((m) => String(m.home?.id || '') === tid || String(m.away?.id || '') === tid)
    .sort((a, b) => String(a.utc || '').localeCompare(String(b.utc || '')));
  const finished = all.filter((m) => m.finished && parseScore(m.score));
  const last5 = finished.slice(-5);
  const next = all.find((m) => !m.finished && !m.started);

  const rows: any[] = league?.table?.tables?.all || [];
  const forms: Record<string, string[]> = {};
  for (const r of rows) {
    const id = String(r.id || '');
    const fm = finished.filter((m) => m.finished && (String(m.home?.id || '') === id || String(m.away?.id || '') === id));
    const score = fm.slice(-5).map((m) => resultOf(m, id)?.r).filter(Boolean) as string[];
    forms[id] = score;
  }
  const played = Number(row.played || 0);
  const pts = Number(row.pts || 0);
  const wins = Number(row.wins || 0);
  const draws = Number(row.draws || 0);
  const losses = Number(row.losses || 0);
  const gfga = String(row.gf || '').split('-');
  const gf = Number(gfga[0] || 0);
  const ga = Number(gfga[1] || 0);
  const ppg = played ? (pts / played).toFixed(2) : '—';
  const winPct = played ? `${Math.round((wins / played) * 100)}%` : '—';
  const country = countryNameZh(league?.country || '');
  const nextOpp = next ? (String(next.home?.id || '') === tid ? next.away : next.home) : null;
  const lc = leagueCrestUrl(leagueName);
  const ov = detail?.overview || {};
  const lineup = ov.lastLineupStats || null;
  const squadGroups: any[] = detail?.squad?.squad || [];
  const playerStats: any[] = (detail?.stats?.players || []).filter((x: any) => String(x?.participant?.teamId || '') === tid);
  const teamStats: any[] = (detail?.stats?.teams || []).filter((x: any) => String(x?.participant?.teamId || '') === tid);
  const transfersIn: any[] = detail?.transfers?.data?.['Players in'] || [];
  const transfersOut: any[] = detail?.transfers?.data?.['Players out'] || [];
  const trophies: any[] = detail?.history?.trophyList || [];
  const newsItems: any[] = ov.newsSummary?.items || [];
  const groupZh: Record<string, string> = { coach: '教练', keepers: '门将', defenders: '后卫', midfielders: '中场', attackers: '前锋' };

  return (
    <>
      <SiteHeader active="match" />
      <main className="wrap tm-main" id="tm-top">
        <section className="tm-hero">
          <div className="tm-hero-row">
            <div className="tm-ident">
              <span className="tm-crest"><img src={crest(tid)} alt={`${name}队徽`} /></span>
              <div>
                <h1>{name}</h1>
                <p>{country || leagueName}</p>
              </div>
            </div>
            <div className="tm-actions">
              <a className="tm-sync" href="#tm-fixtures">同步赛程 <span aria-hidden="true">▦</span></a>
              <span className="tm-follow">关注</span>
            </div>
          </div>
          <nav className="tm-tabs" aria-label="球队页面导航">
            {TABS.map(([label, href], i) => (
              <a key={label} className={`tm-tab${i === 0 ? ' active' : ''}`} href={href || undefined}>{label}</a>
            ))}
          </nav>
        </section>

        <div className="tm-grid">
          <div className="tm-col-main">
            <div className="tm-toprow">
              <section className="tm-card tm-form-card">
                <h2>球队近况</h2>
                {last5.length ? (
                  <div className="tm-formlist">
                    {last5.map((m, i) => {
                      const res = resultOf(m, tid);
                      if (!res) return null;
                      const opp = String(m.home?.id || '') === tid ? m.away : m.home;
                      return (
                        <div className="tm-formitem" key={String(m.id || i)}>
                          <span className={`tm-score ${res.r}`}>{res.mine}-{res.other}</span>
                          <img src={crest(opp?.id)} alt={teamZhName(opp?.name || '', opp?.id)} loading="lazy" />
                        </div>
                      );
                    })}
                  </div>
                ) : <p className="tm-empty">暂无已完赛记录</p>}
              </section>

              <section className="tm-card tm-next-card">
                <div className="tm-card-title">
                  <h2>下一场比赛</h2>
                  <span className="tm-league-tag">{leagueName}{lc ? <img src={lc} alt="" /> : null}</span>
                </div>
                {next && nextOpp ? (
                  <div className="tm-nextrow">
                    <div className="tm-nextteam"><img src={crest(nextOpp.id)} alt="" /><span>{teamZhName(nextOpp.name || '', nextOpp.id)}</span></div>
                    <div className="tm-nextwhen"><b>{beijingTime(next.utc).slice(-5)}</b><span>{shortDate(next.utc)}</span></div>
                    <div className="tm-nextteam"><span>{name}</span><img src={crest(tid)} alt="" /></div>
                  </div>
                ) : <p className="tm-empty">暂无后续赛程</p>}
              </section>
            </div>

            <section className="tm-card tm-recent" id="tm-fixtures">
              <div className="tm-card-title"><h2>近期比赛</h2><span className="tm-muted">近 6 场</span></div>
              <div className="tm-matches">
                {finished.slice(-6).reverse().map((m, i) => {
                  const homeTeam = String(m.home?.id || '') === tid;
                  const opp = homeTeam ? m.away : m.home;
                  const res = resultOf(m, tid);
                  return (
                    <div className="tm-matchrow" key={String(m.id || i)}>
                      <span className="tm-mdate">{beijingTime(m.utc).slice(0, 5)}</span>
                      <span className="tm-mopp"><img src={crest(opp?.id)} alt="" /><span>{teamZhName(opp?.name || '', opp?.id)}</span></span>
                      <span className="tm-mvenue">{homeTeam ? '主' : '客'}</span>
                      <span className="tm-mscore">{m.score}</span>
                      {res && <span className={`tm-mres ${res.r}`}>{res.r === 'w' ? '胜' : res.r === 'd' ? '平' : '负'}</span>}
                    </div>
                  );
                })}
                {!finished.length && <p className="tm-empty">暂无比赛记录</p>}
              </div>
            </section>

            <section className="tm-card tm-detail" id="tm-squad">
              <div className="tm-card-title"><h2>阵容</h2><span className="tm-muted">{squadGroups.reduce((n, g) => n + (g.members?.length || 0), 0) || '—'} 人</span></div>
              {squadGroups.length ? <div className="tm-squadgrid">{squadGroups.map((g) => (
                <div className="tm-squadgroup" key={g.title}><h3>{groupZh[g.title] || g.title}</h3>
                  <ul>{(g.members || []).map((p: any) => <li key={p.id}><span className="tm-shirt">{p.shirtNumber || '—'}</span><span>{p.name}</span><small>{p.age}岁</small></li>)}</ul>
                </div>
              ))}</div> : <p className="tm-empty">暂无该队阵容缓存。</p>}
            </section>

            <div className="tm-stat-duo">
              <section className="tm-card tm-detail" id="tm-playerstats">
                <h2>球员数据</h2>
                {playerStats.length ? <dl className="tm-statlist">{playerStats.slice(0, 16).map((s: any) => (
                  <div key={s.header}><dt>{STAT_ZH[s.header] || s.header}<small>{s.participant?.name}</small></dt><dd>{s.participant?.value}</dd></div>
                ))}</dl> : <p className="tm-empty">暂无该队球员统计缓存。</p>}
              </section>
              <section className="tm-card tm-detail" id="tm-teamstats">
                <h2>球队数据</h2>
                {teamStats.length ? <dl className="tm-statlist">{teamStats.slice(0, 16).map((s: any) => (
                  <div key={s.header}><dt>{STAT_ZH[s.header] || s.header}</dt><dd>{s.participant?.value}</dd></div>
                ))}</dl> : <p className="tm-empty">暂无该队团队统计缓存。</p>}
              </section>
            </div>

            <section className="tm-card tm-detail" id="tm-transfers">
              <div className="tm-card-title"><h2>转会</h2><span className="tm-muted">转入 {transfersIn.length} · 转出 {transfersOut.length}</span></div>
              {transfersIn.length + transfersOut.length > 0 ? <div className="tm-transferlist">
                {[...transfersIn.slice(0, 6).map((t: any) => ({ ...t, dir: '转入' })), ...transfersOut.slice(0, 6).map((t: any) => ({ ...t, dir: '转出' }))].map((t: any, i: number) => (
                  <div className="tm-transferrow" key={`${t.playerId}-${i}`}><span className={t.dir === '转入' ? 'in' : 'out'}>{t.dir}</span><b>{t.name}</b><span className="tm-position">{t.position?.label || '—'}</span><span className="tm-clubs">{t.fromClub} → {t.toClub}</span><span className="tm-tsource">{t.dir === '转入' ? '球队' : '离队'}</span></div>
                ))}
              </div> : <p className="tm-empty">暂无该队转会缓存。</p>}
            </section>

            <section className="tm-card tm-detail" id="tm-history">
              <div className="tm-card-title"><h2>历史荣誉</h2><span className="tm-muted">主要赛事</span></div>
              {trophies.length ? <div className="tm-trophies">{trophies.filter((t) => Number(t.won || 0) > 0).slice(0, 8).map((t: any) => (
                <div key={t.name}><b>{t.won}</b><span>{t.name}冠军</span><small>{String(t.seasonsWon || '').split(',').filter(Boolean).slice(0, 3).join(' · ')}</small></div>
              ))}</div> : <p className="tm-empty">暂无该队历史荣誉缓存。</p>}
            </section>

            <section className="tm-card tm-league" id="tm-table">
              <div className="tm-league-head"><img src={lc || crest(tid)} alt="" /><h2>{leagueName}</h2><span>{league?.season || ''}</span></div>
              <div className="tm-table-scroll">
                <table className="tm-table">
                  <thead><tr><th>#</th><th>球队</th><th>场</th><th>胜</th><th>平</th><th>负</th><th>净</th><th>分</th><th>近5场</th></tr></thead>
                  <tbody>
                    {rows.map((r: any) => {
                      const id = String(r.id || '');
                      const gd = Number(r.gd || 0);
                      return (
                        <tr key={id} className={id === tid ? 'is-team' : ''}>
                          <td className="tm-pos">{r.pos ?? r.rank ?? ''}</td>
                          <td className="tm-teamcell"><img src={crest(id)} alt="" /><span>{teamZhName(r.name || '', id)}</span></td>
                          <td>{r.played ?? '—'}</td><td>{r.wins ?? '—'}</td><td>{r.draws ?? '—'}</td><td>{r.losses ?? '—'}</td>
                          <td>{gd > 0 ? `+${gd}` : gd}</td><td className="tm-pt">{r.pts ?? '—'}</td>
                          <td><span className="tm-miniform">{(forms[id] || []).map((f, i) => <i key={i} className={f}>{f === 'w' ? '胜' : f === 'd' ? '平' : '负'}</i>)}</span></td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
            <section className="tm-card tm-detail tm-news-block" id="tm-news">
              <div className="tm-card-title"><h2>球队动态</h2><span className="tm-muted">FotMob 官方摘要</span></div>
              {newsItems.length ? newsItems.slice(0, 3).map((n: any, i: number) => (
                <article className="tm-newssummary" key={i}><p>{n.summary}</p><small>{n.source?.title || n.source?.sourceName || ''}</small></article>
              )) : <p className="tm-empty">当前没有该队新的摘要。</p>}
            </section>
          </div>

          <aside className="tm-col-side">
            <section className="tm-season" id="tm-season">
              <div className="tm-season-head"><span className="tm-season-ico"><img src={lc || crest(tid)} alt="" /></span><h2>赛季数据</h2><span>{lineup ? `最近首发 · ${lineup.formation || ''}` : '球队概览'}</span></div>
              {lineup ? (
              <div className="tm-season-body tm-pitch-body">
                <div className="tm-pitch-lines" aria-hidden="true"><i /><i /><i /></div>
                <div className="tm-lineup-pitch">
                  {(lineup.starters || []).map((p: any) => {
                    const pos = p.verticalLayout || {};
                    const rating = p.performance?.rating ?? p.performance?.seasonRating;
                    const surname = String(p.name || '').split(' ').slice(-1)[0];
                    return (
                      <div className="tm-lineup-player" key={p.id} style={{ left: `${Number(pos.x ?? 0.5) * 100}%`, bottom: `${Number(pos.y ?? 0.5) * 100}%` }}>
                        {rating != null && <span className={`tm-player-rating${Number(rating) < 6.5 ? ' low' : ''}`}>{rating}</span>}
                        <span className="tm-player-avatar" title={p.name}>{p.shirtNumber || '•'}</span>
                        <span className="tm-player-name"><b>{p.shirtNumber}</b> {surname}</span>
                      </div>
                    );
                  })}
                </div>
              </div>
              ) : (
              <div className="tm-season-body">
                <div className="tm-rankbox"><b>#{row.pos ?? row.rank ?? '—'}</b><span>{leagueName}排名</span></div>
                <div className="tm-statgrid">
                  <div><b>{played}</b><span>比赛</span></div>
                  <div><b>{wins}-{draws}-{losses}</b><span>胜-平-负</span></div>
                  <div><b>{gf}:{ga}</b><span>进:失</span></div>
                  <div><b>{pts}</b><span>积分</span></div>
                  <div><b>{ppg}</b><span>场均积分</span></div>
                  <div><b>{winPct}</b><span>胜率</span></div>
                </div>
                <div className="tm-pitch-lines" aria-hidden="true"><i /><i /><i /></div>
              </div>
              )}
            </section>
            <section className="tm-card tm-info-card" id="tm-league">
              <h2>球队资料</h2>
              <dl><div><dt>所属联赛</dt><dd>{leagueName}</dd></div><div><dt>国家 / 地区</dt><dd>{country || '—'}</dd></div><div><dt>赛季</dt><dd>{league?.season || '—'}</dd></div><div><dt>当前排名</dt><dd>第 {row.pos ?? row.rank ?? '—'} 名</dd></div></dl>
            </section>
            <section className="tm-card tm-news" id="tm-info-note">
              <h2>数据说明</h2>
              <p>近况、下一场、赛程及积分均取自本站最新 FotMob 数据构建快照。</p>
            </section>
          </aside>
        </div>
      </main>
    </>
  );
}
