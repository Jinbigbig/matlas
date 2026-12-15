'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';

type Item = { n: string; u: string; ic?: string; d?: string; lg?: string; h?: string; a?: string };
type Index = { teams: Item[]; leagues: Item[]; matches: Item[] };

export default function SearchPage() {
  const [index, setIndex] = useState<Index>({ teams: [], leagues: [], matches: [] });
  const [q, setQ] = useState('');

  useEffect(() => {
    fetch('/search_index.json').then((r) => (r.ok ? r.json() : null)).then((d) => d && setIndex(d)).catch(() => {});
  }, []);

  // 搜索索引里的图标是相对 _site 根目录的路径；静态发布后路由层级不同，统一改成站点绝对路径
  const iconUrl = (u?: string) => {
    if (!u) return '';
    if (/^(https?:)?\/\//.test(u) || u.startsWith('/')) return u;
    return '/' + u.replace(/^\.\//, '').replace(/^(\.\.\/)+/, '');
  };
  const term = q.trim().toLowerCase();
  const hit = (x: Item) => !term || JSON.stringify(x).toLowerCase().includes(term);
  const teams = index.teams.filter(hit).slice(0, 30);
  const leagues = index.leagues.filter(hit).slice(0, 30);
  const matches = index.matches.filter(hit).slice(0, 30);

  return (
    <>
      <header className="site"><div className="wrap">
        <Link className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></Link>
        <nav className="site"><Link href="/">赛事</Link><Link href="/data">数据</Link><Link className="active" href="/search">搜索</Link></nav>
      </div></header>
      <main className="match-page" style={{ paddingTop: 16 }}>
        <input
          value={q} onChange={(e) => setQ(e.target.value)} autoFocus
          placeholder="搜索球队 / 联赛 / 比赛"
          style={{ width: '100%', padding: '14px 16px', fontSize: 15, border: '1px solid #e8e8e8', borderRadius: 10, marginBottom: 16 }}
        />
        {[['球队', teams], ['联赛', leagues], ['比赛', matches]].map(([label, list]: any) => (
          <div className="md-card" key={label} style={{ marginBottom: 12 }}>
            <h4>{label} ({list.length})</h4>
            {list.length ? list.map((x: Item, i: number) => (
              <Link className="md-kv" href={`/${String(x.u).replace(/\.html$/, '').replace(/^teams\//, 'team/').replace(/^leagues\//, 'league/').replace(/^matches\//, 'match/')}`} key={i}
                style={{ textDecoration: 'none', color: 'inherit' }}>
                <span>{x.ic && <img src={iconUrl(x.ic)} alt="" style={{ width: 18, height: 18, marginRight: 8, verticalAlign: 'middle' }} />}
                  {x.n || `${x.h} vs ${x.a}`}</span>
                <span style={{ color: '#9f9f9f', fontSize: 11 }}>{x.d || x.lg || ''}</span>
              </Link>
            )) : <div className="md-empty">—</div>}
          </div>
        ))}
      </main>
    </>
  );
}
