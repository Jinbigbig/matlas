import Link from 'next/link';
const LINKS = [
  ['/', '赛事首页', '每日比赛卡、积分榜、联赛导航'],
  ['/data', '数据中心', '全站预测与命中率（真实结算）'],
  ['/search', '搜索', '球队 / 联赛 / 比赛'],
  ['/league/英超', '联赛专题', '39 联赛六板块'],
];
export default function FeaturesPage() {
  return (
    <>
      <header className="site"><div className="wrap">
        <Link className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></Link>
        <nav className="site"><Link href="/">赛事</Link><Link href="/data">数据</Link><Link className="active" href="/features">功能</Link></nav>
      </div></header>
      <main className="match-page" style={{ paddingTop: 16 }}>
        <div className="md-card"><h4>功能</h4>
          {LINKS.map(([href, title, desc]) => (
            <Link className="md-kv" href={href} key={href} style={{ textDecoration: 'none', color: 'inherit' }}>
              <span>{title}<div style={{ color: '#9f9f9f', fontSize: 11 }}>{desc}</div></span><b>→</b>
            </Link>
          ))}
        </div>
      </main>
    </>
  );
}
