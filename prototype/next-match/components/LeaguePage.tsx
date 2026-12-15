'use client';

import { useState } from 'react';
import './league.css';

const TABS = ['概览', '积分榜', '赛程', '数据', '转会', '赛季'];
const DASH = '—';
const val = (v: any) => (v === null || v === undefined || v === '' ? DASH : v);

type Props = { league: any; name: string };

function TablePane({ tables }: { tables: any }) {
  const [dim, setDim] = useState('all');
  const all = tables?.tables || {};
  const rows: any[] = all[dim] || [];
  return (
    <div>
      <div className="lg6-dims">
        {[['all', '总榜'], ['home', '主场'], ['away', '客场'], ['form', '状态'], ['xg', 'xG']].map(([k, label]) => (
          <button key={k} className={dim === k ? 'active' : ''} onClick={() => setDim(k)}>{label}</button>
        ))}
      </div>
      <div className="lg6-table-wrap">
        <table className="lg6-table">
          <thead><tr><th>#</th><th>球队</th><th>场</th><th>胜</th><th>平</th><th>负</th><th>进/失</th><th>净</th><th>分</th></tr></thead>
          <tbody>
            {rows.length ? rows.map((r: any, i: number) => (
              <tr key={i}>
                <td>{val(r.pos ?? i + 1)}</td>
                <td>{val(r.name || r.short)}</td>
                <td>{val(r.played)}</td><td>{val(r.wins)}</td><td>{val(r.draws)}</td><td>{val(r.losses)}</td>
                <td>{val(r.gf)}</td><td>{val(r.gd)}</td>
                <td className="pts">{val(r.pts)}</td>
              </tr>
            )) : <tr><td colSpan={9} className="lg6-empty">—</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function TopList({ items, label }: { items: any[]; label: string }) {
  return (
    <div className="lg6-top-card">
      <h4>{label}</h4>
      {items?.length ? items.slice(0, 5).map((p: any, i: number) => (
        <div className="lg6-top-row" key={i}>
          <span className="lg6-rank">{i + 1}</span>
          <span className="lg6-dot" style={{ background: p.colors?.lightMode || '#ccc' }} />
          <span className="lg6-pname">{val(p.name)}</span>
          <span className="lg6-team">{val(p.team)}</span>
          <b>{val(p.value)}</b>
        </div>
      )) : <div className="lg6-empty">—</div>}
    </div>
  );
}

function StatsList({ items }: { items: any[] }) {
  if (!items?.length) return <div className="lg6-empty">—</div>;
  const groups: Record<string, any[]> = {};
  items.forEach((s: any) => {
    const g = s.category || s.type || '其他';
    (groups[g] ||= []).push(s);
  });
  return (
    <div>
      {Object.entries(groups).map(([g, list]: any) => (
        <div className="lg6-stat-card" key={g}>
          <h4>{g}</h4>
          {list.slice(0, 10).map((s: any, i: number) => (
            <div className="lg6-top-row" key={i}>
              <span className="lg6-rank">{i + 1}</span>
              <span className="lg6-pname">{val(s.name)}</span>
              <span className="lg6-team">{val(s.team)}</span>
              <b>{val(s.value)}</b>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

export default function LeaguePage({ league, name }: Props) {
  const [tab, setTab] = useState('概览');
  const top = league?.top || {};
  const stats = league?.stats || {};
  const recent = league?.recent || [];
  const transfers = league?.transfers || [];
  const seasons = league?.seasons || [];

  return (
    <>
      <header className="site">
        <div className="wrap">
          <a className="brand" href="/"><span className="brand-mark">M</span>Matlas<span>足球赛事量化图谱</span></a>
          <nav className="site">
            <a className="active" href="/">赛事</a><a href="/data">数据</a><a href="/features">功能</a>
          </nav>
        </div>
      </header>
      <main className="lg6-page">
        <div className="lg6-hero">
          <h1>{league?.name || name}</h1>
          <div className="lg6-hero-meta">{val(league?.country)} · {val(league?.season)}</div>
        </div>
        <div className="lg6-tabs">
          {TABS.map((t) => <button key={t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>{t}</button>)}
        </div>
        <div className="lg6-content">
          {tab === '概览' && (
            <div className="lg6-overview">
              <div className="lg6-top-grid">
                <TopList items={top.rating} label="评分榜" />
                <TopList items={top.goals} label="射手榜" />
                <TopList items={top.assists} label="助攻榜" />
              </div>
              <div className="lg6-panel">
                <h3>最新积分榜（总榜）</h3>
                <TablePane tables={league?.table} />
              </div>
            </div>
          )}
          {tab === '积分榜' && <div className="lg6-panel"><TablePane tables={league?.table} /></div>}
          {tab === '赛程' && (
            <div className="lg6-panel">
              <h3>近期赛程</h3>
              {recent.length ? recent.map((m: any, i: number) => (
                <div className="lg6-fixture" key={i}>
                  <span>{val(m.date || m.time)}</span>
                  <span>{val(m.home)}</span>
                  <b>{val(m.score ?? `${val(m.homeScore)}-${val(m.awayScore)}`)}</b>
                  <span>{val(m.away)}</span>
                </div>
              )) : <div className="lg6-empty">—</div>}
            </div>
          )}
          {tab === '数据' && (
            <div className="lg6-panel">
              <h3>球员 / 球队数据榜</h3>
              <StatsList items={stats.players} />
              <StatsList items={stats.teams} />
            </div>
          )}
          {tab === '转会' && (
            <div className="lg6-panel">
              <h3>转会</h3>
              {transfers.length ? transfers.map((t: any, i: number) => (
                <div className="lg6-top-row" key={i}>
                  <span className="lg6-pname">{val(t.playerName || t.name)}</span>
                  <span className="lg6-team">{val(t.fromTeam)} → {val(t.toTeam)}</span>
                  <b>{val(typeof t.fee === 'object' ? t.fee?.feeText : t.fee)}</b>
                </div>
              )) : <div className="lg6-empty">—</div>}
            </div>
          )}
          {tab === '赛季' && (
            <div className="lg6-panel">
              <h3>历届赛季</h3>
              {seasons.length ? seasons.map((s: any, i: number) => (
                <div className="lg6-season" key={i}>
                  <span>{val(s.seasonName || s.name)}</span>
                  <span>{val(s.championName || s.champion || '')}</span>
                </div>
              )) : <div className="lg6-empty">—</div>}
            </div>
          )}
        </div>
      </main>
    </>
  );
}
