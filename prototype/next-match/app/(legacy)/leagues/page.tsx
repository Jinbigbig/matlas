import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { getNextData, leagueCrestUrl } from '../../../lib/data';
import { Pct, fnum } from '../../../lib/format';
import fs from 'fs';
import path from 'path';

export const dynamic = 'force-static';

export default function LeaguesPage() {
  const rows = getNextData<any[]>('leagues_board', []);
  // 世界杯与其他联赛同等对待：从 worldcup.json 真实赛果统计，插到同口径位置
  let wcCard: { n: number; goals: number; over3: number } | null = null;
  try {
    const p = path.resolve(process.cwd(), '../..', 'data/worldcup.json');
    if (fs.existsSync(p)) {
      const wc = JSON.parse(fs.readFileSync(p, 'utf-8'));
      const fin = (wc.matches || []).filter((x: any) => x.final);
      if (fin.length) {
        wcCard = {
          n: fin.length,
          goals: fin.reduce((s: number, x: any) => s + (Number(x.hs) || 0) + (Number(x.as) || 0), 0),
          over3: fin.filter((x: any) => (Number(x.hs) || 0) + (Number(x.as) || 0) > 3).length,
        };
      }
    }
  } catch { /* 无世界杯数据则不插入 */ }

  const card = (name: string, n: number, goals: number, over3: number, href: string) => {
    const crest = leagueCrestUrl(name);
    const goalsPg = n ? goals / n : 0;
    const big = n ? over3 / n * 100 : 0;
    return <Link className="lgx-card" href={href} key={name}>
      <span className="lgx-top">{crest ? <img src={crest} alt="" loading="lazy" /> : <span className="lgx-ph">{name.slice(0, 1)}</span>}<b>{name}</b></span>
      <span className="lgx-sub">{n} 场 · 场均 {fnum(goalsPg, 2)} 球</span>
      <span className="lgx-foot">大球率 <Pct v={big} nd={0} /></span>
    </Link>;
  };

  const cards: React.ReactNode[] = rows.map((r) => card(r.name, r.n, r.goals, r.over3, `/league/${r.name}`));
  if (wcCard) {
    const pos = rows.filter((r) => r.n > wcCard!.n).length;
    cards.splice(Math.min(pos, cards.length), 0, card('世界杯', wcCard.n, wcCard.goals, wcCard.over3, '/worldcup'));
  }

  return (
    <LegacyShell active="features">
      <h1 className="page-h1">所有联赛</h1>
      <p className="page-sub">按已收录场次排序，点联赛查看积分榜、赛程与逐场分析。</p>
      <div className="lgx-grid">{cards}</div>
    </LegacyShell>
  );
}
