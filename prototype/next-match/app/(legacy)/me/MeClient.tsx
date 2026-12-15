'use client';

import Link from 'next/link';
import { useEffect, useMemo, useState } from 'react';

type State = { stars: string[]; history: string[]; teams: string[]; leagues: string[] };
const KEY = 'matlas_follow_v1';
const EMPTY: State = { stars: [], history: [], teams: [], leagues: [] };

export default function MeClient({ teams, leagues, matches }: { teams: string[]; leagues: string[]; matches: string[][] }) {
  const [state, setState] = useState<State>(EMPTY);
  const [input, setInput] = useState('');
  const [ready, setReady] = useState(false);

  useEffect(() => {
    try {
      const s = JSON.parse(localStorage.getItem(KEY) || '{}');
      setState({ stars: s.stars || s.starred || [], history: s.history || [], teams: s.teams || [], leagues: s.leagues || [] });
    } catch { /* 空 */ }
    setReady(true);
  }, []);
  const save = (s: State) => { setState(s); try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* 忽略 */ } };

  // 浏览历史：任何页面进入时把当前 match 记入（这里在挂载时读 history，由详情页写入）
  const byId = useMemo(() => {
    const m: Record<string, string[]> = {};
    matches.forEach((r) => { if (r[1]) m[r[1]] = r; });
    return m;
  }, [matches]);

  const suggestions = input.trim()
    ? [...teams.filter((t) => t.includes(input.trim())).slice(0, 5).map((t) => ({ v: t, k: 'teams' as const })),
       ...leagues.filter((l) => l.includes(input.trim())).slice(0, 3).map((l) => ({ v: l, k: 'leagues' as const }))]
    : [];

  const addFollow = (v: string, k: 'teams' | 'leagues') => {
    if (state[k].includes(v)) return;
    save({ ...state, [k]: [...state[k], v] });
    setInput('');
  };
  const toggleStar = (code: string) => {
    const stars = state.stars.includes(code) ? state.stars.filter((x) => x !== code) : [...state.stars, code];
    save({ ...state, stars });
  };

  const starRows = state.stars.map((c) => byId[c]).filter(Boolean);
  const histRows = state.history.map((c) => byId[c]).filter(Boolean);
  const mineMatches = matches.filter((r) => state.teams.includes(r[3]) || state.teams.includes(r[4]) || state.leagues.includes(r[2]));

  if (!ready) return <h1 className="page-h1">我的</h1>;

  return (
    <>
      <h1 className="page-h1">我的</h1>
      <div className="me-sum">收藏 {state.stars.length} 场 · 关注 {state.teams.length} 队 / {state.leagues.length} 联赛</div>
      <h2 className="me-h2 me-h2-row">⭐ 收藏的比赛
        {state.stars.length > 0 && <button className="me-clear" onClick={() => save({ ...state, stars: [] })}>清空</button>}</h2>
      <p className="me-hint">在任意比赛卡片右上角点 ★ 收藏；完赛后显示模型方向是否命中。</p>
      <div id="me-stars">
        {starRows.length === 0 ? <div className="nsp-empty">还没有收藏的比赛</div> : starRows.map((r, i) => (
          <div className="me-match" key={i}>
            <Link href={`/match/${r[1]}`}>{r[0]} {r[1]} {r[2]} · {r[3]} vs {r[4]}</Link>
            <button onClick={() => toggleStar(r[1])}>★</button>
          </div>
        ))}
      </div>
      <h2 className="me-h2 me-h2-row">🕘 最近浏览
        {state.history.length > 0 && <button className="me-clear" onClick={() => save({ ...state, history: [] })}>清空</button>}</h2>
      <div id="me-hist">
        {histRows.length === 0 ? <div className="nsp-empty">暂无浏览记录</div> : histRows.slice(0, 20).map((r, i) => (
          <div className="me-match" key={i}><Link href={`/match/${r[1]}`}>{r[0]} {r[1]} · {r[3]} vs {r[4]}</Link></div>
        ))}
      </div>
      <h2 className="me-h2">🔍 我的关注</h2>
      <p className="me-hint">关注的球队/联赛出现在比赛列表时会高亮提示。</p>
      <div className="me-add-box">
        <input className="me-add-input" type="text" placeholder="搜索球队 / 联赛并添加关注" value={input}
          onChange={(e) => setInput(e.target.value)} autoComplete="off" />
        {suggestions.length > 0 && <div className="me-add-list">
          {suggestions.map((s, i) => <button key={i} onClick={() => addFollow(s.v, s.k)}>{s.v} <small>({s.k === 'teams' ? '球队' : '联赛'})</small></button>)}
        </div>}
      </div>
      <div className="me-my">
        {state.teams.map((t) => <span className="me-chip" key={'t' + t} onClick={() => save({ ...state, teams: state.teams.filter((x) => x !== t) })}>{t} ×</span>)}
        {state.leagues.map((l) => <span className="me-chip" key={'l' + l} onClick={() => save({ ...state, leagues: state.leagues.filter((x) => x !== l) })}>{l} ×</span>)}
      </div>
      <h2 className="me-h2">📅 关注的赛事</h2>
      <div id="me-mine">
        {mineMatches.length === 0 ? <div className="nsp-empty">还没有关注的赛事</div> : mineMatches.slice(0, 40).map((r, i) => (
          <div className="me-match" key={i}><Link href={`/match/${r[1]}`}>{r[0]} {r[1]} {r[2]} · {r[3]} vs {r[4]}</Link>
            <button onClick={() => toggleStar(r[1])}>{state.stars.includes(r[1]) ? '★' : '☆'}</button></div>
        ))}
      </div>
    </>
  );
}
