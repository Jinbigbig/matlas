import LegacyShell from '../../../components/LegacyShell';
import DepthClient from './DepthClient';
import { getNextData } from '../../../lib/data';

export const dynamic = 'force-static';

const AXES = [['attack', '进攻'], ['defence', '防守'], ['control', '控制'], ['form', '状态'], ['value', '阵容'], ['motivation', '战意']];

export default function DepthPage() {
  const board = getNextData<Record<string, any>>('board', {});
  const rows = Object.values(board)
    .filter((b) => b && b.metrics)
    .map((b) => ({
      name: b.name, league: b.league, power: b.power || 0,
      settled: b.settled, matches: b.matches, gf_avg: b.gf_avg, ga_avg: b.ga_avg,
      vals: AXES.map(([k]) => Number(b.metrics[k]) || 0),
    }));
  const lgCount: Record<string, number> = {};
  rows.forEach((b) => { lgCount[b.league] = (lgCount[b.league] || 0) + 1; });
  rows.sort((a, b) => (lgCount[a.league] - lgCount[b.league]) || a.league.localeCompare(b.league) || (b.power - a.power) || a.name.localeCompare(b.name));
  const zones = Object.entries(lgCount).sort((a, b) => (b[1] - a[1]) || a[0].localeCompare(b[0]));
  return (
    <LegacyShell active="features">
      <DepthClient rows={rows} zones={zones} axes={AXES.map((a) => a[1])} />
    </LegacyShell>
  );
}
