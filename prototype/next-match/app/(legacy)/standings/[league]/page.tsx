import LegacyShell from '../../../../components/LegacyShell';
import Link from 'next/link';
import { getNextData, leagueCrestUrl } from '../../../../lib/data';
import { merge, StandingTable } from '../../../../lib/standings';

export const dynamic = 'force-static';

export function generateStaticParams() {
  const boards = getNextData<Record<string, any>>('standings', {});
  return Object.keys(boards).map((league) => ({ league }));
}

export default function StandingLeaguePage({ params }: { params: { league: string } }) {
  let league = params.league;
  try { league = decodeURIComponent(league); } catch { /* 原样 */ }
  const boards = getNextData<Record<string, any>>('standings', {});
  const groups: Record<string, any[]> = boards[league] || {};
  const all = merge(groups);
  const crest = leagueCrestUrl(league);
  const realGroups = Object.entries(groups).filter(([g]) => g);
  return (
    <LegacyShell active="features">
      <div className="lg-page">
        <div className="lg-hero"><div className="lg-hero-top">
          {crest ? <img className="lg-hero-crest" src={crest} alt={`${league}徽标`} loading="lazy" /> : <div className="lg-hero-ph">{league.slice(0, 1)}</div>}
          <div><div className="lg-hero-title">{league} 积分榜</div><div className="lg-hero-sub">赛事积分 · {all.length} 支球队</div></div>
          <div className="lg-hero-actions">
            <Link className="lg-pill" href="/standings">全部积分榜</Link>
            <Link className="lg-pill lg-follow" href={`/league/${league}`}>赛事专题</Link>
          </div>
        </div></div>
        {all.length === 0 ? <div className="lg-card"><div className="lg-empty">该联赛暂无积分榜数据。</div></div>
          : realGroups.length >= 2
            ? realGroups.sort((a, b) => a[0].localeCompare(b[0])).map(([g, rs]) => <StandingTable key={g} group={g} rows={rs} />)
            : <StandingTable group="" rows={all} />}
      </div>
    </LegacyShell>
  );
}
