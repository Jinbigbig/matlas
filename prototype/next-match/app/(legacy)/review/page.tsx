import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { listArticles, getArticleTitle } from '../../../lib/article';
import { getNextData } from '../../../lib/data';

export const dynamic = 'force-static';

export default function ReviewIndexPage() {
  const ids = listArticles('review').sort().reverse();
  const rows = getNextData<any[]>('export_rows', []);
  const byId: Record<string, any> = {};
  rows.forEach((r) => { if (r['比赛ID'] || r.match_id) byId[r['比赛ID'] || r.match_id] = r; });
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">赛后复盘</h1>
      <p className="page-sub">每场一张：赛况背景、人员情报、盘口模型、赛果与命中核对。</p>
      <div className="rw-list">
        {ids.map((id) => {
          const r = byId[id] || {};
          return <Link className="rw-item" href={`/review/${id}`} key={id}>
            <span className="rw-date">{id.slice(0, 10)}</span>
            <span className="rw-title">{r['主队'] && r['客队'] ? `${r['主队']} vs ${r['客队']}` : getArticleTitle(`review/${id}.html`)}</span>
            <span className="rw-id">{id.slice(11)}</span>
          </Link>;
        })}
      </div>
    </LegacyShell>
  );
}
