import LegacyShell from '../../../components/LegacyShell';
import { getAllMatches, crestUrl, leagueCrestUrl, Match } from '../../../lib/data';

export const dynamic = 'force-static';

type Dim = 'direction' | 'score' | 'goals' | 'htft';
const DIMS: [Dim, string][] = [['direction', '方向'], ['score', '比分'], ['goals', '进球'], ['htft', '半全场']];
const CONF_ZH: Record<string, string> = { high: '高', medium: '中', low: '低', none: '冷门' };
const CONF_ORDER: Record<string, number> = { high: 0, medium: 1, low: 2, none: 3 };
const DIR_KEY: Record<string, string> = { '主胜': 'H', '平': 'D', '客胜': 'A' };

const rate = (h: number, n: number, digits = 1) => (n ? (h / n * 100).toFixed(digits) : '—');
const val = (v: any) => (v === null || v === undefined || v === '' ? '—' : String(v));

function icon() {
  return (
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M5 20v-6M12 20V7M19 20v-9"></path><path d="M3 20h18"></path>
    </svg>
  );
}

function monthsBefore(date: string, months: number): string {
  const [y, m, d] = date.split('-').map(Number);
  const total = y * 12 + m - 1 - months;
  const ny = Math.floor(total / 12);
  const nm = total % 12 + 1;
  const last = new Date(Date.UTC(ny, nm, 0)).getUTCDate();
  return `${String(ny).padStart(4, '0')}-${String(nm).padStart(2, '0')}-${String(Math.min(d, last)).padStart(2, '0')}`;
}

/** 与 components.py::line_svg 的计算值对齐（宽屏版）。 */
function lineSvg(labels: string[], values: number[], counts: number[], average: number): React.ReactElement {
  const w = Math.max(1120, labels.length * 30), h = 240;
  const padL = 38, padR = 12, padT = 30, padB = 34, fs = 10.5;
  const x = (i: number) => padL + (w - padL - padR) * i / Math.max(1, labels.length - 1);
  const y = (v: number) => padT + (h - padT - padB) * (1 - Math.max(0, Math.min(100, v)) / 100);
  const cmax = Math.max(...counts, 1);
  const span = (w - padL - padR) / Math.max(1, labels.length - 1);
  const bw = Math.max(2, span * 0.56), barH = 30, base = h - padB;
  const pts = values.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ');
  const area = `${x(0).toFixed(1)},${y(0).toFixed(1)} ${pts} ${x(values.length - 1).toFixed(1)},${y(0).toFixed(1)}`;
  return (
    <svg className="itrend " viewBox={`0 0 ${w} ${h}`} width={w} height={h} role="img">
      {counts.map((c, i) => {
        const bh = barH * c / cmax;
        return <rect key={`b${i}`} x={Math.max(padL, x(i) - bw / 2).toFixed(1)} y={(base - bh).toFixed(1)} width={bw.toFixed(1)} height={bh.toFixed(1)} rx="1.5" fill="rgba(148,163,184,.32)" />;
      })}
      {[0, 50, 100].map((gv) => (
        <g key={gv}>
          <line x1={padL} y1={y(gv).toFixed(1)} x2={w - padR} y2={y(gv).toFixed(1)} stroke="#e5e7eb" strokeWidth="1" />
          <text x={padL - 6} y={(y(gv) + 3.5).toFixed(1)} textAnchor="end" fontSize={fs} fill="#9ca3af">{gv}</text>
        </g>
      ))}
      <line x1={padL} y1={y(33.3).toFixed(1)} x2={w - padR} y2={y(33.3).toFixed(1)} stroke="#f59e0b" strokeWidth="1" strokeDasharray="4 4" />
      <line x1={padL} y1={y(average).toFixed(1)} x2={w - padR} y2={y(average).toFixed(1)} stroke="#2563eb" strokeWidth="1.2" strokeDasharray="2 3" />
      <polygon points={area} fill="rgba(37,99,235,.10)" />
      <polyline points={pts} fill="none" stroke="#2563eb" strokeWidth="2" />
      {values.map((v, i) => (
        <g key={`p${i}`}>
          <circle className="itrend-dot" cx={x(i).toFixed(1)} cy={y(v).toFixed(1)} r="3" fill="#2563eb" />
          <text className="itrend-x" x={x(i).toFixed(1)} y={h - 10} textAnchor="middle" fontSize={fs} fill="#9ca3af">{labels[i]}</text>
        </g>
      ))}
      {values.map((v, i) => (
        <rect key={`h${i}`} className="itrend-hit" data-iv-kind="line" data-iv-label={labels[i]} data-iv-val={v.toFixed(1)}
          data-iv-n={counts[i]} data-iv-i={i} x={(x(i) - span / 2).toFixed(1)} y={padT} width={span.toFixed(1)} height={h - padT - padB} fill="transparent" />
      ))}
    </svg>
  );
}

function RankName({ name, crest }: { name: string; crest: string }) {
  return (
    <span className="rank-name" title={name}>
      {crest ? <img className="rank-crest" src={crest} alt="" loading="lazy" decoding="async" /> : <span className="rank-crest rank-crest-ph" aria-hidden="true">{(name || '·').slice(0, 1)}</span>}
      <span>{name}</span>
    </span>
  );
}

export default function DataPage() {
  const days = getAllMatches();
  const ordered = days.filter((d) => d.matches.length);
  const all = ordered.flatMap((d) => d.matches);
  const settled = all.filter((m) => m.result?.full_score);
  const pickDir = (m: Match) => m.forecasts?.find((f) => f.kind === 'direction' && f.rank === 1);
  const actualDir = (m: Match) => {
    const [a, b] = String(m.result.full_score).split('-').map(Number);
    return a > b ? 'H' : b > a ? 'A' : 'D';
  };
  const dirHit = (m: Match) => {
    const p = pickDir(m);
    return !!p && DIR_KEY[p.label] === actualDir(m);
  };
  const anyHit = (m: Match) => DIMS.some(([name]) => !!m.result[`${name}_hit`]);

  // 四大维度（仅统计有该维结论的已结算场次）
  const dimStats = DIMS.map(([name, zh]) => {
    const s = settled.filter((m) => m.result[`${name}_hit`] != null);
    return { name, zh, h: s.filter((m) => m.result[`${name}_hit`]).length, n: s.length };
  });
  const overallHit = settled.filter(anyHit).length;

  // 信心档（与 insights.track_record 同源：方向首选 vs 实际赛果）
  const confMap: Record<string, [number, number]> = {};
  for (const m of settled) {
    const c = m.confidence || 'none';
    (confMap[c] ||= [0, 0])[0] += 1;
    if (dirHit(m)) confMap[c][1] += 1;
  }
  const confRows = Object.entries(confMap)
    .map(([conf, [n, h]]) => ({ conf, n, h, rate: rate(h, n) }))
    .sort((a, b) => (CONF_ORDER[a.conf] ?? 9) - (CONF_ORDER[b.conf] ?? 9));

  // 联赛四维准确率（与 pages.py::render_stats 同源口径）
  const lgMap: Record<string, { n: number; h: number; dims: Record<Dim, [number, number]> }> = {};
  for (const m of settled) {
    if (!m.competition || m.result.direction_hit == null) continue;
    const a = lgMap[m.competition] ||= { n: 0, h: 0, dims: { direction: [0, 0], score: [0, 0], goals: [0, 0], htft: [0, 0] } };
    for (const [name] of DIMS) {
      const v = m.result[`${name}_hit`];
      if (v != null) { a.dims[name][1] += 1; if (v) a.dims[name][0] += 1; }
    }
    a.n += 1;
    if (dirHit(m)) a.h += 1;
  }
  const lgRows = Object.entries(lgMap)
    .sort((a, b) => (b[1].h / b[1].n) - (a[1].h / a[1].n) || b[1].n - a[1].n || a[0].localeCompare(b[0]));

  // 球队 Top30：近两个月滚动窗口
  const latest = ordered.length ? ordered[ordered.length - 1].date : '';
  const start = latest ? monthsBefore(latest, 2) : '';
  const recent = start ? ordered.filter((d) => d.date >= start) : [];
  const tmMap: Record<string, [number, number]> = {};
  for (const d of recent) for (const m of d.matches) {
    if (m.result?.direction_hit == null) continue;
    for (const t of [m.home.name, m.away.name]) {
      (tmMap[t] ||= [0, 0])[1] += 1;
      if (m.result.direction_hit) tmMap[t][0] += 1;
    }
  }
  const tmRows = Object.entries(tmMap)
    .sort((a, b) => (b[1][0] / b[1][1]) - (a[1][0] / a[1][1]) || b[1][1] - a[1][1] || a[0].localeCompare(b[0]))
    .slice(0, 30);

  // 每日命中率走势（全量）+ 近 10 个交易日柱状/维度
  const dayAcc: [string, number, number][] = [];
  for (const d of ordered) {
    const s = d.matches.filter((m) => m.result?.full_score);
    if (s.length) dayAcc.push([d.date.slice(5), s.filter(dirHit).length / s.length * 100, s.length]);
  }
  const trend10: [string, number, number, number][] = [];
  for (const d of ordered.slice().reverse()) {
    const s = d.matches.filter((m) => m.result?.direction_hit != null);
    if (!s.length) continue;
    const h = s.filter((m) => m.result.direction_hit).length;
    trend10.push([d.date.slice(5), h, s.length, h / s.length * 100]);
    if (trend10.length >= 10) break;
  }
  trend10.reverse();
  const settled10 = ordered.slice(-10).flatMap((d) => d.matches).filter((m) => m.result?.full_score);
  const hit10 = settled10.filter(dirHit).length;
  const dim10 = DIMS.map(([name, zh]) => {
    const s = settled10.filter((m) => m.result[`${name}_hit`] != null);
    return { zh, p: s.length ? s.filter((m) => m.result[`${name}_hit`]).length / s.length * 100 : 0, n: s.length };
  }).filter((x) => x.n >= 5);
  const byLg10: Record<string, [number, number]> = {};
  for (const m of settled10) {
    if (!m.competition) continue;
    (byLg10[m.competition] ||= [0, 0])[0] += dirHit(m) ? 1 : 0;
    byLg10[m.competition][1] += 1;
  }
  const lgOk = Object.entries(byLg10).filter(([, v]) => v[1] >= 5).map(([lg, v]) => ({ lg, p: v[0] / v[1] * 100, n: v[1] }));
  const bestLg = lgOk.length ? lgOk.reduce((a, b) => (b.p > a.p ? b : a)) : null;

  // 固定注额回报（真实赔率，未采集到赔率不计入）
  let roiN = 0, profit = 0, betsHit = 0, sRoiN = 0, sProfit = 0;
  for (const m of settled) {
    const of = m.extras?.odds_full || {};
    const spf = of.spf || {};
    const p = pickDir(m);
    const key = DIR_KEY[p?.label || ''];
    if (p && key && spf[{ H: '胜', D: '平', A: '负' }[key] as string]) {
      const price = Number(spf[{ H: '胜', D: '平', A: '负' }[key] as string]);
      if (Number.isFinite(price)) {
        roiN += 1;
        const hit = dirHit(m);
        if (hit) { profit += (price - 1) * 2; betsHit += 1; }
        profit -= 2;
      }
    }
    const sp = m.forecasts?.find((f) => f.kind === 'score' && f.rank === 1);
    const sOdds = of.score || {};
    if (sp && Object.keys(sOdds).length) {
      const sk = String(m.result.full_score).replace(/\s/g, '').replace('-', ':');
      const price = Number(sOdds[sk]);
      if (Number.isFinite(price)) {
        sRoiN += 1;
        sProfit += m.result.score_hit ? (price - 1) * 2 : -2;
      }
    }
  }

  return (
    <LegacyShell active="data">
      <h1 className="page-h1">{icon()} 数据统计</h1>
      <div className="stats-grid stats-main">
        <div className="stat-card"><div className="pct stat-num">{all.length}</div><div className="stat-lbl">📊 总预测场次</div></div>
        <div className="stat-card"><div className="pct stat-num">{rate(overallHit, settled.length)}%</div><div className="stat-lbl">🎯 整体准确率</div></div>
        <div className="stat-card"><div className="pct stat-num">{rate(settled.filter(dirHit).length, settled.length)}%</div><div className="stat-lbl">🧭 方向命中率</div></div>
        <div className="stat-card"><div className="pct stat-num">{overallHit}</div><div className="stat-lbl">✅ 整体命中场次</div></div>
      </div>

      <div className="stats-box insight-box">
        <h3>🧾 洞察总结</h3>
        <div className="insight-viz">
          <div className="insight-block"><h4>每日命中率走势</h4>
            <div className="itrend-legend"><span><i className="lg-bar"></i>当日场次</span><span><i className="lg-avg"></i>整体均值 <b className="pct">{rate(settled.filter(dirHit).length, settled.length)}%</b></span><span><i className="lg-base"></i>随机基线 33.3%</span></div>
            <div className="trend-scroll">{dayAcc.length >= 2 ? lineSvg(dayAcc.map((d) => d[0]), dayAcc.map((d) => d[1]), dayAcc.map((d) => d[2]), settled.length ? settled.filter(dirHit).length / settled.length * 100 : 0) : <p className="panel-empty">暂无已结算样本。</p>}</div>
          </div>
        </div>
      </div>

      <div className="stats-box">
        <h3>🔍 单项维度准确率</h3>
        <div className="stats-grid">
          {dimStats.map((d) => (
            <div className="stat-card" key={d.name}>
              <div className="stat-num">{d.n ? <span className="pct flat">{rate(d.h, d.n)}%</span> : '—'}</div>
              <div className="stat-lbl">{d.zh} · 命中 {d.h}/{d.n} 场</div>
            </div>
          ))}
        </div>
      </div>

      <div className="stats-box">
        <h3>📈 近10个交易日准确率走势</h3>
        <div className="insight-viz"><div className="trend">
          {trend10.map(([label, h, n, p]) => (
            <div className="t-col" key={label} data-iv-kind="bar" data-iv-label={label} data-iv-val={p.toFixed(1)} data-iv-n={n} data-iv-h={h}>
              <div className="t-val pct">{p.toFixed(0)}%</div>
              <div className="t-area"><div className="t-bar" style={{ height: `${Math.max(p, 4).toFixed(0)}%` }}></div></div>
              <div className="t-lbl">{label}</div><div className="t-sub">{h}/{n}</div>
            </div>
          ))}
        </div><div className="iv-tip" hidden></div></div>
        <div className="insight-chips"><span className="insight-chip">🎯 已结算 <b>{settled10.length}</b> 场 · 命中 <b>{hit10}</b> 场 · 整体 <span className="pct"><b>{rate(hit10, settled10.length)}%</b></span></span></div>
      </div>

      <div className="stats-box insight-box dim10-box">
        <h3>📊 单项维度准确率（近10个交易日）</h3>
        <div className="insight-viz">
          {dim10.length ? <div className="insight-block"><h4>单项维度准确率</h4>{dim10.map((d) => (
            <div className="hbar-row" key={d.zh} data-iv-kind="bar" data-iv-label={d.zh} data-iv-val={d.p.toFixed(1)} data-iv-n={d.n} data-iv-h={Math.round(d.p * d.n / 100)}>
              <span className="hbar-label">{d.zh}</span><span className="hbar-track"><span className="hbar-fill" style={{ width: `${d.p.toFixed(1)}%` }}></span></span>
              <span className="hbar-num"><span className="pct">{d.p.toFixed(1)}%</span></span><span className="hbar-n">{d.n} 场</span>
            </div>
          ))}</div> : null}
          {bestLg ? <div className="insight-chips"><span className="insight-chip">🏆 表现最佳赛事：「{bestLg.lg}」<span className="pct"><b>{bestLg.p.toFixed(1)}%</b></span>（{bestLg.n} 场）</span></div> : null}
          <div className="iv-tip" hidden></div>
        </div>
      </div>

      <div className="stats-box">
        <h3>🎚️ 信心档命中</h3>
        <div className="tbl-wrap"><table className="history-table">
          <thead><tr><th>信心</th><th>场次</th><th>命中</th><th>命中率</th></tr></thead>
          <tbody>{confRows.map((r) => <tr key={r.conf}><td>{CONF_ZH[r.conf] || r.conf}</td><td>{r.n}</td><td>{r.h}</td><td><span className="pct">{r.rate}%</span></td></tr>)}</tbody>
        </table></div>
      </div>

      <div className="stats-box">
        <h3>💰 固定注额回报</h3>
        <div className="stats-grid">
          <div className="stat-card"><div className="stat-num"><span className="pct">{roiN ? (profit / (roiN * 2) * 100).toFixed(1) : '—'}%</span></div><div className="stat-lbl">胜负回报率 · {roiN} 场</div></div>
          <div className="stat-card"><div className="stat-num"><span className="pct">{profit.toFixed(1)}</span></div><div className="stat-lbl">胜负净盈亏 · 单注</div></div>
          <div className="stat-card"><div className="stat-num"><span className="pct">{sRoiN ? (sProfit / (sRoiN * 2) * 100).toFixed(1) : '—'}%</span></div><div className="stat-lbl">比分回报率 · {sRoiN} 场</div></div>
          <div className="stat-card"><div className="stat-num"><span className="pct">{sProfit.toFixed(1)}</span></div><div className="stat-lbl">比分净盈亏 · 单注</div></div>
        </div>
      </div>

      <div className="stats-box">
        <h3>🔍 球队表现查询</h3>
        <input className="search-input" id="team-q" type="text" placeholder="输入球队名，如：皇马、拜仁、利物浦" style={{ width: '100%' }} />
        <div id="team-out" className="team-out"><p className="sub">暂无数据</p></div>
      </div>

      <div className="stats-box">
        <h3>🏆 各联赛、杯赛准确率排名</h3>
        <div className="tbl-wrap"><table className="history-table lg-rank-table">
          <thead><tr><th>赛事</th><th>场次</th><th>准确率</th><th>方向</th><th>比分</th><th>进球</th><th>半全场</th></tr></thead>
          <tbody>{lgRows.map(([lg, a]) => (
            <tr key={lg}>
              <td><RankName name={lg} crest={leagueCrestUrl(lg)} /></td><td>{a.n}</td>
              <td><span className="pct">{rate(a.h, a.n)}%</span></td>
              {DIMS.map(([name]) => {
                const [h, n] = a.dims[name];
                return <td key={name}>{n ? <span className="pct">{rate(h, n, 0)}%</span> : '—'}</td>;
              })}
            </tr>
          ))}</tbody>
        </table></div>
      </div>

      <div className="stats-box">
        <h3>🛡️ 球队准确率排名 (Top 30 · 近两个月){start && latest ? <span className="stats-range">{start.slice(5)} ~ {latest.slice(5)}</span> : null}</h3>
        <div className="tbl-wrap"><table className="history-table rank-team-table">
          <thead><tr><th>#</th><th>球队</th><th>场次</th><th>准确率</th></tr></thead>
          <tbody>{tmRows.map(([name, [h, n]], i) => (
            <tr key={name}><td>{i + 1}</td><td><RankName name={name} crest={crestUrl(name)} /></td><td>{n}</td><td><span className="pct">{rate(h, n)}%</span></td></tr>
          ))}</tbody>
        </table></div>
      </div>
    </LegacyShell>
  );
}
