import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { getNews } from '../../../lib/data';

export const dynamic = 'force-static';

export default function NewsIndexPage() {
  const news = getNews();
  // 按比赛倒序（match_id 含日期），组内保持原序
  const byMatch: Record<string, typeof news> = {};
  news.forEach((n) => { (byMatch[n.match_id] || (byMatch[n.match_id] = [])).push(n); });
  const matchIds = Object.keys(byMatch).sort().reverse();
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">新闻动态</h1>
      {matchIds.length === 0 ? <div className="nsp-empty">暂无资讯</div> : matchIds.map((mid) => (
        <section className="nw-day" key={mid}>
          <h2 className="nw-day-h"><Link href={`/match/${mid}`}>{byMatch[mid][0].home} vs {byMatch[mid][0].away} · {byMatch[mid][0].competition} {byMatch[mid][0].code}</Link></h2>
          <div className="nw-list">
            {byMatch[mid].map((n, i) => (
              <Link className="nw-item" href={`/news/${n.slug}`} key={i}>
                <span className="nw-item-t">{n.title}</span>
                <span className="nw-item-m">{n.source}{n.area ? ' · ' + n.area : ''}{n.time ? ' · ' + n.time : ''}</span>
              </Link>
            ))}
          </div>
        </section>
      ))}
    </LegacyShell>
  );
}
