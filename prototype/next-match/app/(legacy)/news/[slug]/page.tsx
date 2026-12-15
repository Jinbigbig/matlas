import LegacyShell from '../../../../components/LegacyShell';
import Link from 'next/link';
import { getNews, findMatch, crestUrl } from '../../../../lib/data';

export const dynamic = 'force-static';

export function generateStaticParams() {
  return getNews().map((n) => ({ slug: n.slug }));
}

/** 正文分段：与旧站 news_pages._body 一致（短行作小标题，长行作段落，百分比包 pct） */
function Body({ content }: { content: string }) {
  const paras = (content || '').trim().split(/\n+/).map((p) => p.trim()).filter(Boolean);
  return <div className="nw-body">{paras.map((p, i) => {
    const html = p.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' } as any)[c])
      .replace(/(\d+(?:\.\d+)?)%/g, '<span class="pct">$1%</span>');
    const isHeading = p.length <= 18 && !/[。！？.!?：:，,；;]$/.test(p);
    return isHeading ? <h2 className="nw-h2" key={i} dangerouslySetInnerHTML={{ __html: html }} />
      : <p className="nw-p" key={i} dangerouslySetInnerHTML={{ __html: html }} />;
  })}</div>;
}

export default function NewsDetailPage({ params }: { params: { slug: string } }) {
  const item = getNews().find((n) => n.slug === params.slug);
  if (!item) return <LegacyShell><h1 className="page-h1">新闻动态</h1><div className="nsp-empty">该资讯不存在</div></LegacyShell>;
  const found = findMatch(item.match_id);
  const m = found?.match;
  const injuries = m?.injuries || [];
  const homeInj = injuries.filter((x: any) => x.team === 'home').map((x: any) => x.player);
  const awayInj = injuries.filter((x: any) => x.team === 'away').map((x: any) => x.player);
  const meta = ['网易红彩 · ' + (item.source || item.competition || '资讯'), item.area, item.time,
    typeof item.comments === 'number' ? item.comments + '评论' : ''].filter(Boolean).join(' · ');

  return (
    <LegacyShell>
      <div className="nw-page">
        <div className="nw-top"><Link href={`/match/${item.match_id}`}>← 返回赛事</Link><span>新闻动态</span></div>
        <article className="nw-art">
          <h1 className="nw-h1">{item.title}</h1>
          <p className="nw-meta">{meta}</p>
          {item.img && <div className="nw-cover"><img src={`${item.img}?imageView&thumbnail=640y360&quality=85`} alt="" loading="lazy" /></div>}
          {item.content ? <><Body content={item.content} /><p className="nw-src">正文来源：网易红彩资讯流（与红彩 App 资讯详情页同源）</p></>
            : <p className="nw-note">本条资讯红彩暂未提供正文，可查看本场可核对的数据。</p>}
          <div className="nw-actions">
            <Link className="nw-btn" href={`/match/${item.match_id}`}>赛事数据 →</Link>
            <a className="nw-btn ghost" href={`https://www.baidu.com/s?wd=${encodeURIComponent(item.title)}`} target="_blank" rel="noopener">搜索相关报道 ↗</a>
          </div>
        </article>
        <section className="panel"><h3>关联赛事</h3>
          <Link className="nw-match" href={`/match/${item.match_id}`}>
            <span className="nw-match-l">{item.competition}<b>{item.code}</b><i>{(item.kickoff || '').slice(0, 16)}</i></span>
            <span className="nw-match-r">{crestUrl(item.home) && <img className="crest" src={crestUrl(item.home)} alt="" />}{item.home}<em>VS</em>{crestUrl(item.away) && <img className="crest" src={crestUrl(item.away)} alt="" />}{item.away}</span>
            <span className="nw-match-go">查看赛事 →</span>
          </Link>
        </section>
        {(homeInj.length > 0 || awayInj.length > 0) && <section className="panel"><h3>本场伤停</h3>
          {homeInj.length > 0 && <p className="nw-inj"><b>{item.home}：</b>{homeInj.join('、')}</p>}
          {awayInj.length > 0 && <p className="nw-inj"><b>{item.away}：</b>{awayInj.join('、')}</p>}
        </section>}
        {item.related.length > 0 && <section className="panel"><h3>同场资讯</h3>
          <div className="nw-rels">{item.related.map((r, i) => <Link className="nw-rel" href={`/news/${r.slug}`} key={i}>
            <span className="nw-rel-t">{r.title}</span><span className="nw-rel-m">{r.time}</span>
          </Link>)}</div>
        </section>}
      </div>
    </LegacyShell>
  );
}
