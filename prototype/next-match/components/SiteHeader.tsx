'use client';

import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';

const ICONS = {
  match: <><circle cx="12" cy="12" r="9" /><path d="M12 7.2l4.6 3.3-1.8 5.4H9.2L7.4 10.5z" /><path d="M12 3v4.2M3.6 9.4l3.8 1.1M20.4 9.4l-3.8 1.1M8 20l1.2-4.1M16 20l-1.2-4.1" /></>,
  data: <><path d="M5 20v-6M12 20V7M19 20v-9" /><path d="M3 20h18" /></>,
  features: <><rect x="3" y="3" width="7.5" height="7.5" rx="1.5" /><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.5" /><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.5" /><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.5" /></>,
  me: <><circle cx="12" cy="8" r="4" /><path d="M4.5 21c0-3.9 3.4-6.2 7.5-6.2s7.5 2.3 7.5 6.2" /></>,
  search: <><circle cx="11" cy="11" r="7" /><line x1="21" y1="21" x2="16.2" y2="16.2" /></>,
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
};

function Svg({ children }: { children: React.ReactNode }) {
  return <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{children}</svg>;
}

type SearchItem = { n?: string; u?: string; ic?: string; d?: string; lg?: string; h?: string; a?: string };

export default function SiteHeader({ active }: { active?: string }) {
  const [q, setQ] = useState('');
  const [open, setOpen] = useState(false);
  const [cat, setCat] = useState('all');
  const [menuOpen, setMenuOpen] = useState(false);
  const [index, setIndex] = useState<{ teams: SearchItem[]; leagues: SearchItem[]; matches: SearchItem[] }>({ teams: [], leagues: [], matches: [] });
  const boxRef = useRef<HTMLDivElement>(null);
  const base = process.env.NEXT_BASE ? '/' + process.env.NEXT_BASE.replace(/^\/+|\/+$/g, '') : '';

  useEffect(() => {
    fetch(`${base}/search_index.json`).then((r) => r.json()).then(setIndex).catch(() => {});
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setOpen(true); }
      if (e.key === 'Escape') { setOpen(false); setMenuOpen(false); }
    };
    const onClick = (e: MouseEvent) => { if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false); };
    window.addEventListener('keydown', onKey);
    document.addEventListener('mousedown', onClick);
    return () => { window.removeEventListener('keydown', onKey); document.removeEventListener('mousedown', onClick); };
  }, [base]);

  const iconUrl = (u?: string) => {
    if (!u) return '';
    if (/^(https?:)?\/\//.test(u) || u.startsWith('/')) return u;
    return `${base}/` + u.replace(/^\.\//, '').replace(/^(\.\.\/)+/, '');
  };
  const term = q.trim().toLowerCase();
  const match = (s?: string) => !!s && s.toLowerCase().includes(term);
  const teams = (index.teams || []).filter((x) => !term || match(x.n));
  const leagues = (index.leagues || []).filter((x) => !term || match(x.n));
  const matches = (index.matches || []).filter((x) => !term || match(x.h) || match(x.a) || match(x.lg));
  const showTeams = cat === 'all' || cat === 'teams';
  const showLeagues = cat === 'all' || cat === 'leagues';
  const showMatches = cat === 'all' || cat === 'matches';

  return (
    <header className="site"><div className="wrap">
      <Link className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></Link>
      <div className="nav-tools">
        <div className="nav-search-form" role="search" ref={boxRef}>
          <Svg>{ICONS.search}</Svg>
          <input className="nav-search-input" id="nav-q" type="text" placeholder="Search" aria-label="搜索" autoComplete="off" spellCheck={false}
            value={q} onChange={(e) => { setQ(e.target.value); setOpen(true); }} onFocus={() => setOpen(true)} />
          <span className="nav-kbd" aria-hidden="true">Ctrl K</span>
          <div className="nav-search-panel" id="nav-search-panel" hidden={!open}>
            <div className="nsp-tabs">
              {[['all', '全部'], ['teams', '球队'], ['leagues', '联赛'], ['matches', '比赛']].map(([k, label]) => (
                <button type="button" key={k} className={'nsp-tab' + (cat === k ? ' active' : '')} data-cat={k} onClick={() => setCat(k)}>{label}</button>
              ))}
            </div>
            <div className="nsp-body" id="nsp-body">
              {showTeams && teams.slice(0, 6).map((x, i) => <a key={'t' + i} className="nsp-item" href={`${base}/${x.u || ''}`}>{x.ic && <img src={iconUrl(x.ic)} alt="" />}{x.n}</a>)}
              {showLeagues && leagues.slice(0, 6).map((x, i) => <a key={'l' + i} className="nsp-item" href={`${base}/${x.u || ''}`}>{x.ic && <img src={iconUrl(x.ic)} alt="" />}{x.n}</a>)}
              {showMatches && matches.slice(0, 8).map((x, i) => <a key={'m' + i} className="nsp-item" href={`${base}/${x.u || ''}`}><span className="nsp-meta">{x.d} · {x.lg}</span>{x.h} vs {x.a}</a>)}
              {term && !teams.length && !leagues.length && !matches.length && <div className="nsp-empty">无匹配结果</div>}
            </div>
            <a className="nsp-all" href={`${base}/search`}>查看全部搜索结果 →</a>
          </div>
        </div>
        <input type="checkbox" id="nav-menu-toggle" className="nav-menu-toggle" aria-label="菜单"
          checked={menuOpen} onChange={(e) => setMenuOpen(e.target.checked)} />
        <label htmlFor="nav-menu-toggle" className="nav-menu-btn" aria-label="菜单" title="菜单"><Svg>{ICONS.menu}</Svg></label>
        <label htmlFor="nav-menu-toggle" className="nav-menu-mask" aria-hidden="true"></label>
        <nav className="site">
          <Link href="/" className={active === 'match' ? 'active' : ''}><Svg>{ICONS.match}</Svg>赛事</Link>
          <Link href="/data" className={active === 'data' ? 'active' : ''}><Svg>{ICONS.data}</Svg>数据</Link>
          <Link href="/features" className={active === 'features' ? 'active' : ''}><Svg>{ICONS.features}</Svg>功能</Link>
          <Link href="/me" className={active === 'me' ? 'active' : ''}><Svg>{ICONS.me}</Svg>我的</Link>
        </nav>
      </div>
    </div></header>
  );
}
