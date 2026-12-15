import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { getNextData, leagueCrestUrl } from '../../../lib/data';

export const dynamic = 'force-static';

export default function StandingsIndexPage() {
  const boards = getNextData<Record<string, any>>('standings', {});
  const leagues = Object.keys(boards).sort();
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">积分榜</h1>
      <p className="page-sub">各联赛完整积分榜：场次、胜平负、进失球与净胜球。</p>
      <div className="lgx-grid">
        {leagues.map((lg) => {
          const n = new Set(Object.values(boards[lg] || {}).flat().map((t: any) => t.name)).size;
          const crest = leagueCrestUrl(lg);
          return <Link className="lgx-card" href={`/standings/${lg}`} key={lg}>
            <span className="lgx-top">{crest ? <img src={crest} alt="" loading="lazy" /> : <span className="lgx-ph">{lg.slice(0, 1)}</span>}<b>{lg}</b></span>
            <span className="lgx-sub">{n} 支球队</span>
          </Link>;
        })}
      </div>
    </LegacyShell>
  );
}
