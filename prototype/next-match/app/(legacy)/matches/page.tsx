import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { getAllMatches, crestUrl, getNextData } from '../../../lib/data';
import { Seq } from '../../../lib/format';

export const dynamic = 'force-static';

export default function MatchesPage() {
  const all = getAllMatches();
  const board = getNextData<Record<string, any>>('board', {});
  const fixtures = getNextData<Record<string, any[]>>('fixtures', {});

  // 最近 4 个有数据的日期 + fixtures，倒序，最多 12 天
  const dataDates = all.filter((d) => d.matches.length).map((d) => d.date);
  const dates = [...new Set([...dataDates.slice(-4), ...Object.keys(fixtures)])].sort().reverse().slice(0, 12);
  const byDate = Object.fromEntries(all.map((d) => [d.date, d.matches]));
  const today = Object.keys(fixtures).length ? Object.keys(fixtures).sort()[0] : (dataDates[dataDates.length - 1] || '');

  const form = (name: string) => {
    const b = board[name];
    if (!b) return null;
    const bits = (b.recent || []).slice(-5).map((r: any) => {
      const m = String(r.res || r.outcome || '').toUpperCase();
      return m.startsWith('W') ? 'W' : m.startsWith('L') ? 'L' : 'D';
    });
    return bits.length ? bits : null;
  };

  return (
    <LegacyShell active="match">
      <h1 className="page-h1">比赛列表</h1>
      {dates.length === 0 ? <p className="sub">暂无数据。</p> : dates.map((d) => {
        const ms = byDate[d] || [];
        const used = new Set(ms.map((m: any) => m.code).filter(Boolean));
        const fx = (fixtures[d] || []).filter((r) => !r.code || !used.has(r.code));
        const n = ms.length + fx.length;
        const jn = ms.length + fx.filter((r) => r.jc).length;
        return (
          <section className="ml-sec" id={`d-${d}`} key={d}>
            <h2 className="ml-day">{d.slice(5).replace('-', '/')} · <span className="n-jc">{jn} 场</span><span className="n-all">{n} 场</span>{d > today && <span className="mini">未开赛</span>}{d === today && <span className="mini">今日</span>}</h2>
            <div className="mlines">
              {ms.map((m: any) => {
                const fs = (m.forecasts || []).filter((f: any) => f.kind === 'direction').slice(0, 1);
                const sc = (m.forecasts || []).filter((f: any) => f.kind === 'score').slice(0, 1);
                const done = !!(m.result && m.result.full_score);
                const hit = m.result?.direction_hit;
                return (
                  <Link className="mline" data-jc="1" href={`/match/${m.match_id}`} key={m.match_id}>
                    <span className="ml-t">{(m.kickoff || '').slice(-5) || '—'}{m.code && <em className="ml-code">{m.code}</em>}</span>
                    <span className="ml-lg">{m.competition || ''}</span>
                    <span className="ml-teams">
                      <span className="ml-h">{form(m.home?.name) && <Seq seq={form(m.home.name)!} />}<span className="ml-nm" title={m.home?.name}>{m.home?.name}</span>{crestUrl(m.home?.name) ? <img className="ml-crest" src={crestUrl(m.home.name)} alt="" loading="lazy" width="20" height="20" /> : <span className="ml-crest ml-crest-ph" />}</span>
                      <span className="ml-v">VS</span>
                      <span className="ml-a">{crestUrl(m.away?.name) ? <img className="ml-crest" src={crestUrl(m.away.name)} alt="" loading="lazy" width="20" height="20" /> : <span className="ml-crest ml-crest-ph" />}<span className="ml-nm" title={m.away?.name}>{m.away?.name}</span>{form(m.away?.name) && <Seq seq={form(m.away.name)!} />}</span>
                    </span>
                    <span className="ml-pick">{[fs[0], sc[0]].filter(Boolean).map((f: any, i: number) => <em key={i}>{f.label}</em>)}</span>
                    <span className={'ml-st' + (done ? (hit ? ' win' : hit === false ? ' lose' : '') : '')}>{done ? `${m.result.full_score}${hit ? ' 中' : hit === false ? ' 未中' : ''}` : '待开赛'}</span>
                  </Link>
                );
              })}
              {fx.map((r, i) => (
                <div className="mline ml-pending" key={'fx' + i}>
                  <span className="ml-t">{(r.time || '—').slice(0, 5)}{r.code && <em className="ml-code">{r.code}</em>}</span>
                  <span className="ml-lg">{r.league || ''}</span>
                  <span className="ml-teams"><span className="ml-h"><span className="ml-nm">{r.home}</span></span><span className="ml-v">VS</span><span className="ml-a"><span className="ml-nm">{r.away}</span></span></span>
                  <span className="ml-pick" />
                  <span className="ml-st">仅赛程</span>
                </div>
              ))}
            </div>
          </section>
        );
      })}
    </LegacyShell>
  );
}
