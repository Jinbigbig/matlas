'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';

function Pill({ lab, val, hit, cls }: { lab: string; val: any; hit?: boolean; cls?: string }) {
  if (val === undefined || val === null || val === '') return null;
  return <span className={'odds-pill' + (hit ? ' hit' : '')}><b className={cls || ''}>{lab}</b><i>{val}</i></span>;
}
function Sec({ title, inner }: { title: string; inner: React.ReactNode }) {
  if (!inner) return null;
  return <div className="odds-sec"><div className="odds-sec-t">{title}</div><div className="odds-pills">{inner}</div></div>;
}
function scoreGroup(k: string): 'h' | 'd' | 'a' {
  const mm = k.match(/^(\d+):(\d+)$/);
  if (mm) return Number(mm[1]) > Number(mm[2]) ? 'h' : Number(mm[1]) < Number(mm[2]) ? 'a' : 'd';
  return k.includes('胜') ? 'h' : k.includes('平') ? 'd' : k.includes('负') ? 'a' : 'd';
}

export default function OddsClient({ dates }: { dates: string[] }) {
  const [day, setDay] = useState(dates[0] || '');
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!day) { setLoading(false); return; }
    setLoading(true);
    fetch(`/data/odds/${day}.json`).then((r) => r.json()).then((list) => {
      setRows(Array.isArray(list) ? list : []);
      setLoading(false);
    }).catch(() => { setRows([]); setLoading(false); });
  }, [day]);

  return (
    <>
      <input type="date" className="date-cal" id="odds-dates" data-mode="odds"
        value={day} min={dates[dates.length - 1]} max={dates[0]}
        onChange={(e) => setDay(e.target.value)} />
      <div id="odds-out">
        {loading ? <p className="sub">加载中…</p> : rows.length === 0 ? <p className="sub">当日无盘口数据。</p> : (
          <>
            {rows.length > 1 && <nav className="odds-nav">{rows.map((r, i) => <a key={i} href={`#odds-m${i}`}>{r.c || i + 1}</a>)}</nav>}
            {rows.map((r, i) => {
              const of = r.of || {};
              const done = r.gh !== null && r.gh !== undefined;
              const w = done ? (r.gh > r.ga ? '胜' : r.gh < r.ga ? '负' : '平') : null;
              const spf = <><Pill lab="胜" val={of.spf?.['胜']} hit={w === '胜'} cls="s-h" /><Pill lab="平" val={of.spf?.['平']} hit={w === '平'} cls="s-d" /><Pill lab="负" val={of.spf?.['负']} hit={w === '负'} cls="s-a" /></>;
              const rq = (of.rq || []).map((row: any, j: number) => {
                const line = parseFloat(row.handicap);
                let rw: string | null = null;
                if (done && line === line) { const adj = r.gh + line; rw = adj > r.ga ? '胜' : adj < r.ga ? '负' : '平'; }
                return <span key={j}><span className="rq-tag">让球{row.handicap}</span><Pill lab="胜" val={row['胜']} hit={rw === '胜'} cls="s-h" /><Pill lab="平" val={row['平']} hit={rw === '平'} cls="s-d" /><Pill lab="负" val={row['负']} hit={rw === '负'} cls="s-a" /></span>;
              });
              const scG: Record<string, string[]> = { h: [], d: [], a: [] };
              Object.keys(of.score || {}).forEach((k) => { if (of.score[k]) scG[scoreGroup(k)].push(k); });
              const scT: Record<string, string> = { h: '胜比分', d: '平比分', a: '负比分' };
              const tg = done ? r.gh + r.ga : null;
              const gl = Object.keys(of.goals || {}).map((k) => <Pill key={k} lab={k} val={of.goals[k]} hit={tg !== null && (k === '7+' ? tg >= 7 : Number(k) === tg)} />);
              const hh = done ? (r.hh > r.ha ? '胜' : r.hh < r.ha ? '负' : '平') : null;
              const fr = done ? w : null;
              const ht = Object.keys(of.htft || {}).map((k) => <Pill key={k} lab={k} val={of.htft[k]} hit={done && k === hh + fr} />);
              return (
                <section className="odds-match" id={`odds-m${i}`} key={i}>
                  <div className="odds-m-head">
                    {r.c && <span className="odds-code">{r.c}</span>}
                    {r.tm && <span className="odds-time">{r.tm}</span>}
                    {r.lg && <span className="odds-lg">{r.lg}</span>}
                    <span className="odds-vs"><Link href={`/match/${r.id}`}><b>{r.h}</b><i>VS</i><b>{r.a}</b></Link></span>
                    {done && <span className="odds-res">赛果 {r.gh}-{r.ga}{(r.hh !== null && r.hh !== undefined) ? ` (半 ${r.hh}-${r.ha})` : ''}</span>}
                  </div>
                  <Sec title="胜平负" inner={spf} />
                  <Sec title="让球" inner={rq} />
                  {(['h', 'd', 'a'] as const).map((gk) => <Sec key={gk} title={scT[gk]} inner={scG[gk].map((k) => <Pill key={k} lab={k} val={of.score[k]} hit={!!(done && (k.match(/^(\d+):(\d+)$/)) && r.gh === Number(k.split(':')[0]) && r.ga === Number(k.split(':')[1]))} cls={gk === 'h' ? 's-h' : gk === 'a' ? 's-a' : 's-d'} />)} />)}
                  <Sec title="总进球" inner={gl} />
                  <Sec title="半全场" inner={ht} />
                </section>
              );
            })}
          </>
        )}
      </div>
    </>
  );
}
