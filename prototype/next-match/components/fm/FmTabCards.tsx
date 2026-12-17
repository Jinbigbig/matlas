import type { FmMatchData, FmH2H } from '../../lib/fmMatch';

function dateZhLong(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '');
  if (!m) return iso;
  const dt = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), 12);
  const wd = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'][dt.getDay()] || '';
  return `${Number(m[1])}年${Number(m[2])}月${Number(m[3])}日${wd}`;
}

export function FmTableCard({ d }: { d: FmMatchData }) {
  const rows = d.leagueTable;
  return (
    <section className="fmx-card fmx-table-card">
      <div className="fmx-tabpage-head">
        <div className="fmx-tabpage-title">
          <span className="fmx-tabpage-league">{d.leagueName}</span>
          {d.roundText && <span className="fmx-tabpage-sub">{d.roundText}</span>}
        </div>
        {d.leagueIcon && (
          <span className="fmx-fixtures-crest"><img src={d.leagueIcon} alt="" width={22} height={22} /></span>
        )}
      </div>
      {rows && rows.length ? (
        <div className="fmx-standings-wrap">
          <table className="fmx-standings">
            <thead>
              <tr>
                <th>#</th>
                <th className="team">球队</th>
                <th>场</th>
                <th>胜</th>
                <th>平</th>
                <th>负</th>
                <th>+/-</th>
                <th>净</th>
                <th>分</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const isHome = r.name === d.home.name || r.name === d.home.nameCn;
                const isAway = r.name === d.away.name || r.name === d.away.nameCn;
                return (
                  <tr key={`${r.pos}-${r.name}`} className={isHome || isAway ? 'current' : undefined}>
                    <td className="pos">{r.pos}</td>
                    <td className="team">
                      <span className="fmx-standings-crest">
                        {r.crest ? <img src={r.crest} alt="" width={22} height={22} loading="lazy" /> : null}
                      </span>
                      <span className="fmx-standings-name">{r.name}</span>
                    </td>
                    <td>{r.played}</td>
                    <td>{r.wins}</td>
                    <td>{r.draws}</td>
                    <td>{r.losses}</td>
                    <td>{r.gf}-{r.ga}</td>
                    <td>{r.gd > 0 ? `+${r.gd}` : r.gd}</td>
                    <td className="pts">{r.pts}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="fmx-empty">暂无积分榜数据</div>
      )}
    </section>
  );
}

export function FmH2HCard({ d }: { d: FmMatchData }) {
  const h: FmH2H | null = d.h2h;
  return (
    <section className="fmx-card fmx-h2h-card">
      {!h ? (
        <div className="fmx-empty">暂无历史交锋数据</div>
      ) : (
        <>
          <div className="fmx-h2h-summary">
            <div className="fmx-h2h-side home">
              {d.home.crest && <img className="fmx-h2h-crest" src={d.home.crest} alt="" width={56} height={56} />}
              <div className="fmx-h2h-pillcol">
                <span className="fmx-h2h-num" style={{ background: d.home.color }}>{h.homeWins}</span>
                <span className="fmx-h2h-lbl">胜</span>
              </div>
            </div>
            <div className="fmx-h2h-side mid">
              <div className="fmx-h2h-pillcol">
                <span className="fmx-h2h-num draw">{h.draws}</span>
                <span className="fmx-h2h-lbl">平</span>
              </div>
            </div>
            <div className="fmx-h2h-side away">
              <div className="fmx-h2h-pillcol">
                <span className="fmx-h2h-num" style={{ background: d.away.color }}>{h.awayWins}</span>
                <span className="fmx-h2h-lbl">胜</span>
              </div>
              {d.away.crest && <img className="fmx-h2h-crest" src={d.away.crest} alt="" width={56} height={56} />}
            </div>
          </div>
          <ul className="fmx-h2h-list">
            {h.matches.map((m, i) => (
              <li className="fmx-h2h-item" key={i}>
                <div className="fmx-h2h-date">{dateZhLong(m.date)}</div>
                <div className="fmx-h2h-row">
                  <span className="fmx-h2h-team home">{m.home}</span>
                  <span className="fmx-h2h-score">{m.score}</span>
                  <span className="fmx-h2h-team away">{m.away}</span>
                  <span className="fmx-h2h-league">{m.league}</span>
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
