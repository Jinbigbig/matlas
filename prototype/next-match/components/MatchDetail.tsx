'use client';

import { useState } from 'react';
import Momentum from './Momentum';
import Events from './Events';
import './detail.css';

/**
 * 比赛详情页：tab 化面板，全部数据来自 props（由服务端从 data/*.json 读出）。
 * 前端不做任何预测/结算重算，只呈现。无数据显示 —。
 */
const TABS = ['实况', '阵容', '技术统计', '分析', '情报'];

type Props = {
  match: any;
  fm: any; // FotMob 详情，可能为 null
  date: string;
};

const DASH = '—';
const val = (v: any) => (v === null || v === undefined || v === '' ? DASH : v);

function TeamBadge({ name, crest }: { name: string; crest?: string }) {
  if (!crest) return <span className="md-badge-ph">{(name || '?').slice(0, 1)}</span>;
  return <img src={`/assets/logo/teams/${crest}`} alt="" />;
}

function Header({ match, fm }: Props) {
  const home = match.home?.name || DASH;
  const away = match.away?.name || DASH;
  const result = match.result || {};
  const score = result.full_score || '';
  const half = result.half_score || '';
  const colors = { home: '#bd0510', away: '#6bb5ea' }; // 目标站本次抓取值；无数据回退
  return (
    <div className="md-hero">
      <div className="md-hero-top">
        <span>{match.competition} · {match.code}</span>
        <span>{match.kickoff}</span>
      </div>
      <div className="md-hero-score">
        <div className="md-side h">
          <TeamBadge name={home} crest={match.home?.crest} />
          <span>{home}</span>
        </div>
        <div className="md-score">
          <div className="md-score-main">{score ? score.replace('-', ' - ') : 'VS'}</div>
          <div className="md-score-half">半场 {val(half)}</div>
        </div>
        <div className="md-side a">
          <TeamBadge name={away} crest={match.away?.crest} />
          <span>{away}</span>
        </div>
      </div>
    </div>
  );
}

function LineupPanel({ fm }: { fm: any }) {
  const lu = fm?.lineup;
  if (!lu || (!lu.home && !lu.away)) return <div className="md-empty">—</div>;
  const side = (data: any, label: string) => {
    const players = data?.players || data?.starters || [];
    return (
      <div className="md-lu-side">
        <h4>{data?.name || label}</h4>
        {players.length ? players.map((p: any, i: number) => (
          <div className="md-lu-row" key={i}>
            <span className="md-lu-no">{val(p.number ?? p.shirtNumber)}</span>
            <span>{p.name || p.nameStr || val(p.shortName)}</span>
            <span className="md-lu-pos">{val(p.position?.name || p.position)}</span>
          </div>
        )) : <div className="md-empty">—</div>}
      </div>
    );
  };
  return (
    <div className="md-two-col">
      {side(lu.home, '主队')}
      {side(lu.away, '客队')}
    </div>
  );
}

function StatsPanel({ fm }: { fm: any }) {
  const ts = fm?.top_stats || {};
  const LABELS: Record<string, string> = {
    BallPossesion: '控球率', expected_goals: '预期进球 xG', total_shots: '射门',
    ShotsOnTarget: '射正', touches_opp_box: '禁区触球', big_chance: '绝佳机会',
    corners: '角球', fouls: '犯规', yellow_card: '黄牌', red_card: '红牌',
  };
  const entries = Object.entries(ts).filter(([k, v]) => Array.isArray(v) && v.length === 2);
  if (!entries.length) return <div className="md-empty">—</div>;
  return (
    <div className="md-stats">
      {entries.map(([k, v]: any) => {
        const [hv, av] = v;
        const hn = parseFloat(hv), an = parseFloat(av);
        const total = (isNaN(hn) ? 0 : hn) + (isNaN(an) ? 0 : an);
        const hpct = total > 0 ? ((isNaN(hn) ? 0 : hn) / total * 100) : 50;
        return (
          <div className="md-stat-row" key={k}>
            <span className="md-stat-v">{val(hv)}</span>
            <div className="md-stat-bar">
              <div className="md-stat-fill" style={{ width: `${hpct}%` }} />
              <span className="md-stat-label">{LABELS[k] || k}</span>
            </div>
            <span className="md-stat-v a">{val(av)}</span>
          </div>
        );
      })}
    </div>
  );
}

function AnalysisPanel({ match, fm }: { match: any; fm: any }) {
  const ex = match.extras || {};
  const picks = match.forecasts || [];
  const upsets = ex.upset_prob;
  return (
    <div className="md-analysis">
      <div className="md-card">
        <h4>模型视角</h4>
        {/* extras.prob_* 数据是百分数(26.3)，直接显示不再乘100；forecasts[].prob 是小数需乘100 */}
        <div className="md-kv"><span>主胜概率</span><b>{val(ex.prob_home != null ? Number(ex.prob_home).toFixed(1) + '%' : null)}</b></div>
        <div className="md-kv"><span>平局概率</span><b>{val(ex.prob_draw != null ? Number(ex.prob_draw).toFixed(1) + '%' : null)}</b></div>
        <div className="md-kv"><span>客胜概率</span><b>{val(ex.prob_away != null ? Number(ex.prob_away).toFixed(1) + '%' : null)}</b></div>
        <div className="md-kv"><span>爆冷概率</span><b>{val(upsets != null ? Number(upsets).toFixed(1) + '%' : null)}</b></div>
        <div className="md-kv"><span>最优价值</span><b>{val(ex.rq_best_ev)}</b></div>
      </div>
      <div className="md-card">
        <h4>形势分析</h4>
        {picks.length ? picks.map((p: any, i: number) => (
          <div className="md-kv" key={i}><span>{val(p.label)}</span><b>{p.prob != null ? (p.prob * 100).toFixed(1) + '%' : DASH}</b></div>
        )) : <div className="md-empty">—</div>}
        <div className="md-kv"><span>首选结论</span><b>{val(match.main_pick)}</b></div>
      </div>
      <div className="md-card">
        <h4>场地 / 裁判</h4>
        <div className="md-kv"><span>场馆</span><b>{val(fm?.venue?.name)}</b></div>
        <div className="md-kv"><span>城市</span><b>{val(fm?.venue?.city)}</b></div>
        <div className="md-kv"><span>容量</span><b>{val(fm?.venue?.capacity)}</b></div>
        <div className="md-kv"><span>裁判</span><b>{val(fm?.referee?.name)}</b></div>
      </div>
    </div>
  );
}

function IntelPanel({ match }: { match: any }) {
  const intel = match.extras || {};
  return (
    <div className="md-card">
      <h4>情报</h4>
      <div className="md-kv"><span>冷门等级</span><b>{val(intel.upset_level)}</b></div>
      <div className="md-kv"><span>主队联赛排名</span><b>{val(match.home?.rank)}</b></div>
      <div className="md-kv"><span>客队联赛排名</span><b>{val(match.away?.rank)}</b></div>
      <div className="md-kv"><span>信心档</span><b>{val(match.confidence)}</b></div>
      <div className="md-kv"><span>伤停</span><b>{val(match.squad?.note || null)}</b></div>
    </div>
  );
}

export default function MatchDetail({ match, fm, date }: Props) {
  const [tab, setTab] = useState('实况');
  const momentum = fm?.momentum || [];
  const events = fm?.events || [];
  const colors = fm?.teamColors || { home: '#bd0510', away: '#6bb5ea' };

  return (
    <>
      <Header match={match} fm={fm} date={date} />
      <div className="md-tabs">
        {TABS.map((t) => (
          <button key={t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>{t}</button>
        ))}
      </div>
      <div className="md-content">
        {tab === '实况' && (
          <>
            {momentum.length > 0 && (
              <Momentum data={momentum} teamColors={colors} homeName={match.home?.name} awayName={match.away?.name} events={events} />
            )}
            {events.length > 0 && (
              <Events events={events} homeName={match.home?.name} awayName={match.away?.name} />
            )}
            {momentum.length === 0 && events.length === 0 && <div className="md-empty">—</div>}
          </>
        )}
        {tab === '阵容' && <LineupPanel fm={fm} />}
        {tab === '技术统计' && <StatsPanel fm={fm} />}
        {tab === '分析' && <AnalysisPanel match={match} fm={fm} />}
        {tab === '情报' && <IntelPanel match={match} />}
      </div>
    </>
  );
}
