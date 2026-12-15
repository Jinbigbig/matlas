import LegacyShell from '../../../../components/LegacyShell';
import Link from 'next/link';
import { getAllMatches, crestUrl, getNextData } from '../../../../lib/data';

export const dynamic = 'force-static';

const val = (v: any) => (v === null || v === undefined || v === '' ? '—' : String(v));
const RES: Record<string, string> = { w: '胜', d: '平', l: '负' };
const RES_COLOR: Record<string, string> = { w: '#ef4444', d: '#9ca3af', l: '#2563eb' };

export function generateStaticParams() {
  return Object.keys(getNextData<Record<string, any>>('board', {})).map((name) => ({ name }));
}

function Radar({ vals, axes, name }: { vals: number[]; axes: string[]; name: string }) {
  const size = 440, cx = size / 2, cy = size / 2, r = size / 2 - 56;
  const pt = (i: number, ratio: number): [number, number] => {
    const a = -Math.PI / 2 + 2 * Math.PI * i / axes.length;
    return [cx + r * ratio * Math.cos(a), cy + r * ratio * Math.sin(a)];
  };
  const poly = (ratio: (i: number) => number) => vals.map((_, i) => pt(i, ratio(i)).map((x) => x.toFixed(1)).join(',')).join(' ');
  const dataRatio = (i: number) => Math.max(0.12, Math.min(1, Number(vals[i]) / 100));
  return (
    <svg className="radar" viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${name} 六维战力`}>
      {[0.25, 0.5, 0.75, 1].map((ring) => <polygon key={ring} points={poly(() => ring)} fill="none" stroke="#e5e7eb" strokeWidth="1" />)}
      {axes.map((_, i) => {
        const [x, y] = pt(i, 1);
        return <line key={i} x1={cx} y1={cy} x2={x.toFixed(1)} y2={y.toFixed(1)} stroke="#e5e7eb" strokeWidth="1" />;
      })}
      <polygon points={poly(dataRatio)} fill="#2563eb" fillOpacity="0.16" stroke="#2563eb" strokeWidth="1.8" />
      {vals.map((v, i) => {
        const [x, y] = pt(i, Math.max(0, Math.min(1, Number(v) / 100)));
        return <circle key={i} cx={x.toFixed(1)} cy={y.toFixed(1)} r="2.6" fill="#2563eb" />;
      })}
      {axes.map((ax, i) => {
        const [x, y] = pt(i, 1.16);
        const anchor = x > cx + 6 ? 'start' : x < cx - 6 ? 'end' : 'middle';
        return (
          <g key={ax}>
            <text x={x.toFixed(1)} y={y.toFixed(1)} textAnchor={anchor} dominantBaseline="central" fontSize="12" fill="#6b7280">{ax}</text>
            <text x={x.toFixed(1)} y={(y + 14).toFixed(1)} textAnchor={anchor} dominantBaseline="central" fontSize="11" fill="#111111" fontWeight="600">{Number(vals[i]).toFixed(0)}</text>
          </g>
        );
      })}
    </svg>
  );
}

function OddsTrend({ series }: { series: any[] }) {
  const pts = series.map((s) => ({ label: String(s.date || '').slice(5), price: s.price, hcp: s.hcp, res: s.res }));
  const n = pts.length;
  const prices = pts.map((p) => p.price).filter((v): v is number => typeof v === 'number');
  const hcps = pts.map((p) => p.hcp).filter((v): v is number => typeof v === 'number');
  if (n < 2 || prices.length < 2) return null;
  const w = 660, h = 240, padL = 46, padR = 46, padT = 16, padB = 30;
  const iw = w - padL - padR, ih = h - padT - padB;
  let pmin = Math.min(...prices), pmax = Math.max(...prices);
  if (pmax - pmin < 0.2) { pmin -= 0.1; pmax += 0.1; }
  const span = (pmax - pmin) * 0.14;
  pmin -= span; pmax += span;
  let hmin = hcps.length ? Math.min(...hcps) - 0.25 : -1;
  let hmax = hcps.length ? Math.max(...hcps) + 0.25 : 1;
  if (hmax - hmin < 1) { const mid = (hmax + hmin) / 2; hmin = mid - 0.5; hmax = mid + 0.5; }
  const x = (i: number) => padL + iw * i / (n - 1);
  const yp = (v: number) => padT + ih * (1 - (v - pmin) / (pmax - pmin));
  const yh = (v: number) => padT + ih * (1 - (v - hmin) / (hmax - hmin));
  const seq = pts.map((p, i) => ({ p, i })).filter((o) => typeof o.p.price === 'number');
  return (
    <svg className="trend" viewBox={`0 0 ${w} ${h}`} role="img" aria-label="赔率与让球走势">
      {[0, 0.5, 1].map((frac) => {
        const y = padT + ih * frac;
        return (
          <g key={frac}>
            <line x1={padL} y1={y.toFixed(1)} x2={w - padR} y2={y.toFixed(1)} stroke="#e5e7eb" strokeWidth="1" />
            <text x={padL - 6} y={y.toFixed(1)} textAnchor="end" dominantBaseline="central" fontSize="10" fill="#6b7280">{(pmax - (pmax - pmin) * frac).toFixed(2)}</text>
            {hcps.length ? <text x={w - padR + 6} y={y.toFixed(1)} textAnchor="start" dominantBaseline="central" fontSize="10" fill="#6b7280">{(hmax - (hmax - hmin) * frac >= 0 ? '+' : '') + (hmax - (hmax - hmin) * frac).toFixed(1)}</text> : null}
          </g>
        );
      })}
      {hcps.length ? (
        <g>
          <polyline points={pts.map((p, i) => typeof p.hcp === 'number' ? `${x(i).toFixed(1)},${yh(p.hcp).toFixed(1)}` : '').filter(Boolean).join(' ')} fill="none" stroke="#f59e0b" strokeWidth="1.8" strokeDasharray="5 4" />
          {pts.map((p, i) => typeof p.hcp === 'number' ? <rect key={i} x={(x(i) - 3).toFixed(1)} y={(yh(p.hcp) - 3).toFixed(1)} width="6" height="6" fill="#f59e0b" /> : null)}
        </g>
      ) : null}
      <polyline points={seq.map((o) => `${x(o.i).toFixed(1)},${yp(o.p.price as number).toFixed(1)}`).join(' ')} fill="none" stroke="#2563eb" strokeWidth="2" />
      {seq.map((o) => <circle key={o.i} cx={x(o.i).toFixed(1)} cy={yp(o.p.price as number).toFixed(1)} r="3.4" fill="#ffffff" stroke={RES_COLOR[o.p.res || ''] || '#2563eb'} strokeWidth="2" />)}
      {(n <= 9 ? pts.map((_, i) => i) : [0, Math.floor(n / 2), n - 1]).map((i) => (
        <text key={i} x={x(i).toFixed(1)} y={h - 8} textAnchor="middle" fontSize="10" fill="#6b7280">{pts[i].label}</text>
      ))}
    </svg>
  );
}

export default function TeamPage({ params }: { params: { name: string } }) {
  let name = params.name;
  try { name = decodeURIComponent(params.name); } catch {}
  const board = getNextData<Record<string, any>>('board', {});
  const b = board[name] || {};
  const crest = crestUrl(name);
  const rows = getAllMatches().flatMap((d) => d.matches)
    .filter((m) => m.home?.name === name || m.away?.name === name);
  const settled = rows.filter((m) => m.result?.direction_hit != null);
  const hits = settled.filter((m) => m.result.direction_hit).length;
  const acc = settled.length ? (hits / settled.length * 100).toFixed(1) : '—';
  const met = b.metrics || {};
  const axes: string[] = (met.AXES || []).map((a: any) => (Array.isArray(a) ? a[1] : a));
  const vals: number[] = (met.AXES || []).map((a: any) => (Array.isArray(a) ? Number(met[a[0]]) : 0)).filter((v: number) => Number.isFinite(v));
  const series = b.series || [];
  const recent = b.recent || [];
  const line = recent.length
    ? `近 ${recent.length} 场 ${recent.filter((x: any) => x.res === 'w').length}胜 ${recent.filter((x: any) => x.res === 'd').length}平 ${recent.filter((x: any) => x.res === 'l').length}负 · 场均进 ${(recent.reduce((a: number, x: any) => a + Number(x.gf || 0), 0) / recent.length).toFixed(2)} 失 ${(recent.reduce((a: number, x: any) => a + Number(x.ga || 0), 0) / recent.length).toFixed(2)}`
    : '';
  return (
    <LegacyShell active="match">
      <div className="lt-header">
        {crest ? <img className="lt-logo" src={crest} alt={`${name}徽标`} loading="lazy" /> : <div className="lt-logo lt-logo-ph" aria-hidden="true">{name.slice(0, 1)}</div>}
        <div>
          <h1 className="lt-title">{name}</h1>
          <div className="lt-meta">
            {settled.length
              ? <>已收录 <b>{rows.length}</b> 场 · 已结算 <b>{settled.length}</b> 场 · 方向命中 <span className="pct"><b>{acc}%</b></span></>
              : <>已收录 <b>{rows.length}</b> 场 · 赛果回填后自动统计命中率</>}
          </div>
        </div>
      </div>

      {axes.length >= 3 && vals.length === axes.length ? (
        <section className="panel"><h3>六维战力</h3><Radar vals={vals} axes={axes} name={name} />
          {b.power != null ? <p className="sub">综合战力 <b>{b.power}</b></p> : null}
        </section>
      ) : null}

      {series.length >= 2 ? (
        <section className="panel">
          <h3>市场走势</h3>
          <div className="legend">
            <span><i style={{ background: '#2563eb' }}></i>获胜赔率</span>
            <span><i style={{ background: '#f59e0b' }}></i>让球</span>
            <span><i style={{ background: '#ef4444' }}></i>胜</span>
            <span><i style={{ background: '#9ca3af' }}></i>平</span>
            <span><i style={{ background: '#2563eb' }}></i>负</span>
          </div>
          <OddsTrend series={series} />
          <div className="tbl-wrap"><table>
            <thead><tr><th>日期</th><th>对手</th><th>比分</th><th>结果</th><th>获胜赔率</th><th>让球</th></tr></thead>
            <tbody>
              {series.slice().reverse().map((s: any, i: number) => (
                <tr key={i}>
                  <td>{String(s.date || '').slice(5)}</td>
                  <td>{val(s.opp)}（{s.ha === 'home' ? '主' : '客'}）</td>
                  <td>{val(s.gf)}-{val(s.ga)}</td>
                  <td>{RES[s.res] || '—'}</td>
                  <td>{typeof s.price === 'number' ? s.price.toFixed(2).replace(/0$/, '') : '—'}</td>
                  <td>{typeof s.hcp === 'number' ? `${s.hcp >= 0 ? '+' : ''}${s.hcp}` : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table></div>
        </section>
      ) : null}

      {recent.length ? (
        <section className="panel"><h3>近期战绩</h3>
          <div className="form-row">{recent.map((x: any, i: number) => <span className={`form-dot ${x.res}`} key={i}>{RES[x.res] || '—'}</span>)}</div>
          <p className="sub">{line}</p>
        </section>
      ) : null}

      <div className="cards">
        {rows.length ? rows.slice().reverse().slice(0, 60).map((m) => (
          <Link className="card" href={`/match/${m.match_id}`} key={m.match_id}>
            <div className="card-head"><span>{m.competition}</span><span>{m.code}</span><span>{String(m.kickoff || '').slice(11, 16)}</span></div>
            <div className="card-body"><span>{m.home.name}</span><b>{val(m.result?.full_score)}</b><span>{m.away.name}</span></div>
          </Link>
        )) : <p className="sub">该球队暂无已收录场次。</p>}
      </div>
    </LegacyShell>
  );
}
