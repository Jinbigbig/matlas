import LegacyShell from '../../../components/LegacyShell';
import { getWorldCup } from '../../../lib/data';
import { fmt } from '../../../lib/standings';

export const dynamic = 'force-static';

const KO_LABEL: Record<string, string> = {
  R32: '32 强', R16: '16 强', QF: '1/4 决赛', SF: '半决赛', THIRD: '季军赛', FINAL: '决赛',
};

function flagUrl(code: string): string {
  return code ? `/assets/logo/flags/${code}.png` : '';
}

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

        <h2 className="wc-h2">小组赛</h2>
        <div className="wc-groups">
          {Object.entries(groups).map(([g, rows]: [string, any]) => (
            <div className="wc-group" key={g}>
              <h3>{g}</h3>
              <div className="lg-card"><div style={{ overflowX: 'auto' }}>
                <table className="lg-tbl">
                  <thead><tr>{['#', '球队', '场', '胜', '平', '负', '进', '失', '净', '积分'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
                  <tbody>
                    {(rows || []).map((r: any, i: number) => {
                      const crest = flagUrl(r.flag);
                      return <tr key={r.team || i}>
                        <td className="c-rk">{r.rank || i + 1}</td>
                        <td className="c-team"><span>{crest ? <img src={crest} alt="" loading="lazy" width="18" /> : <span className="lg-ph">{(r.name_cn || r.team || '').slice(0, 1)}</span>}{r.name_cn || r.team}</span></td>
                        {['p', 'w', 'd', 'l', 'gf', 'ga'].map((k) => <td key={k}>{fmt(r[k])}</td>)}
                        <td className="c-gd">{fmt(r.gd, true)}</td>
                        <td className="c-pts">{fmt(r.pts)}</td>
                      </tr>;
                    })}
                  </tbody>
                </table>
              </div></div>
            </div>
          ))}
        </div>

        <h2 className="wc-h2">淘汰赛</h2>
        <div className="wc-ko">
          {Object.entries(knockout).map(([stage, matches]: [string, any]) => (
            <section className="wc-stage" key={stage}>
              <h3>{KO_LABEL[stage] || stage}</h3>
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
    </LegacyShell>
  );
}
