import LegacyShell from '../../../components/LegacyShell';
import { getNextData } from '../../../lib/data';
import { Pct, fnum } from '../../../lib/format';

export const dynamic = 'force-static';

function Spark({ points }: { points: number[] }) {
  if (!points || points.length < 2) return null;
  const w = 260, h = 56;
  const lo = Math.min(0, ...points), hi = Math.max(0, ...points);
  const span = (hi - lo) || 1;
  const step = w / (points.length - 1);
  const coords = points.map((v, i) => `${(i * step).toFixed(1)},${(h - (v - lo) / span * h).toFixed(1)}`).join(' ');
  const zeroY = h - (0 - lo) / span * h;
  const color = points[points.length - 1] >= 0 ? '#dc2626' : '#059669';
  return <svg className="spark" viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" aria-hidden="true">
    <line x1="0" y1={zeroY.toFixed(1)} x2={w} y2={zeroY.toFixed(1)} stroke="#e5e7eb" strokeWidth="1" />
    <polyline points={coords} fill="none" stroke={color} strokeWidth="1.6" vectorEffect="non-scaling-stroke" />
  </svg>;
}

function Signed({ v, suffix = '' }: { v: any; suffix?: string }) {
  const n = Number(v);
  if (Number.isNaN(n)) return <>—</>;
  const cls = n > 0 ? 'pct up' : n < 0 ? 'pct down' : 'pct';
  const sign = n > 0 ? '+' : '';
  return <span className={cls}>{sign}{n.toFixed(1)}{suffix}</span>;
}

export default function StrategyPage() {
  const data = getNextData<any>('strategy', { tracks: [], total: 0 });
  const tracks = data.tracks || [];
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">策略回测</h1>
      <div className="trk-wrap">
        {tracks.map((t: any, i: number) => {
          const hitRate = t.n ? t.hit / t.n * 100 : 0;
          const roi = t.stake ? (t.ret - t.stake) / t.stake * 100 : 0;
          const profit = t.ret - t.stake;
          return (
            <div className="trk-card" key={i}>
              <div className="trk-h"><span className="trk-n">{t.name}</span><span className="trk-r">{t.rule}</span></div>
              <div className="trk-grid">
                <div><b>{t.n}</b><span>注单</span></div>
                <div><b>{t.hit}</b><span>命中</span></div>
                <div><b><Pct v={hitRate} /></b><span>命中率</span></div>
                <div><b><Signed v={roi} suffix="%" /></b><span>回报率</span></div>
                <div><b><Signed v={profit} /></b><span>净利</span></div>
              </div>
              <Spark points={t.curve} />
            </div>
          );
        })}
      </div>
      <p className="an-empty">归集 {data.total} 场已结算赛事，单注 1 单位</p>
    </LegacyShell>
  );
}
