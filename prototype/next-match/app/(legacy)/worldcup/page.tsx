import LegacyShell from '../../../components/LegacyShell';
import { getWorldCup } from '../../../lib/data';
import { fmt } from '../../../lib/standings';
import fs from 'fs';
import path from 'path';

export const dynamic = 'force-static';

// 旗帜缺失时退回首字占位，不显示破图（用户原则：无真实数据显示 —）
const FLAG_DIR = path.resolve(process.cwd(), 'public/assets/logo/flags');
function flagImg(code: string, label: string): React.ReactNode {
  const file = path.join(FLAG_DIR, `${code}.png`);
  if (code && fs.existsSync(file)) return <img src={`/assets/logo/flags/${code}.png`} alt="" loading="lazy" width="18" />;
  return <span className="lg-ph">{(label || '?').slice(0, 1)}</span>;
}

const KO_LABEL: Record<string, string> = {
  R32: '32 强', R16: '16 强', QF: '1/4 决赛', SF: '半决赛', THIRD: '季军赛', FINAL: '决赛',
};

export default function WorldCupPage() {
  const wc = getWorldCup();
  const groups = wc.groups || {};
  const knockout = wc.knockout || {};
  return (
    <LegacyShell active="features">
      <div className="wc-page">
        <div className="wc-hero">
          {wc.champion && <div className="wc-champ">🏆 冠军：{wc.champion}<small>{wc.champion_en || ''}</small></div>}
          {wc.runner_up && <div className="wc-runner">亚军：{wc.runner_up}</div>}
          <div className="wc-sub">{wc.season || ''} · 数据来自 ESPN，每小时更新</div>
        </div>

        <div className="wc-tabs">
          <input type="radio" name="wc-tab" className="fm-focus" id="wc-t1" defaultChecked />
          <input type="radio" name="wc-tab" className="fm-focus" id="wc-t2" />
          <div className="wc-tabbar">
            <label htmlFor="wc-t1">淘汰赛</label>
            <label htmlFor="wc-t2">小组积分</label>
          </div>
          <div className="wc-pane p1">
            <div className="wc-ko">
              {Object.entries(knockout).map(([stage, matches]: [string, any]) => (
                <section className="wc-stage" key={stage}>
                  <div className="wc-stage-title">{KO_LABEL[stage] || stage}</div>
                  {(matches || []).map((m: any, i: number) => (
                    <div className="wc-match" key={m.id || i}>
                      <span className="wc-team">{m.home_cn || m.home} <small>{m.home_abbr || ''}</small></span>
                      <span className="wc-score">{m.final ? `${m.hs ?? '—'} - ${m.as ?? '—'}` : 'vs'}</span>
                      <span className="wc-team">{m.away_cn || m.away} <small>{m.away_abbr || ''}</small></span>
                      <span className="wc-meta">{m.date || ''} {m.venue ? '· ' + m.venue : ''}</span>
                    </div>
                  ))}
                </section>
              ))}
            </div>
          </div>
          <div className="wc-pane p2">
            <div className="wc-groups">
              {Object.entries(groups).sort(([a], [b]) => a.localeCompare(b)).map(([g, rows]: [string, any]) => (
                <div className="wc-group" key={g}>
                  <h3 className="wc-group-h">{g} 组</h3>
                  <table className="wc-table">
                    <thead><tr>{['#', '球队', '场', '胜', '平', '负', '进', '失', '净', '积分'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
                    <tbody>
                      {(rows || []).map((r: any, i: number) => (
                        <tr key={r.team || i}>
                          <td className="wc-rk">{r.rank || i + 1}</td>
                          <td className="wc-tm"><span>{flagImg(r.flag, r.name_cn || r.team)}{r.name_cn || r.team}</span></td>
                          {['p', 'w', 'd', 'l', 'gf', 'ga'].map((k) => <td key={k}>{fmt(r[k])}</td>)}
                          <td>{fmt(r.gd, true)}</td>
                          <td className="wc-pts">{fmt(r.pts)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </LegacyShell>
  );
}
