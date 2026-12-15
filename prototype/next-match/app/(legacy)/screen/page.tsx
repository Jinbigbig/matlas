import LegacyShell from '../../../components/LegacyShell';
import ScreenClient from './ScreenClient';
import { getNextData } from '../../../lib/data';
import { dash } from '../../../lib/format';

export const dynamic = 'force-static';

const SCREEN_KEYS = [
  ['hw', '主胜概率', 0, 95, 5, '%', 1],
  ['hg', '主队场均进球', 0, 40, 1, '', 10],
  ['ag', '客队场均失球', 0, 40, 1, '', 10],
  ['goals', '预期总进球', 0, 60, 1, '', 10],
  ['big', '合计大球率', 0, 100, 5, '%', 1],
  ['conv', '最高射门转换率', 0, 400, 5, '%', 10],
  ['upset', '冷门概率', 0, 100, 5, '%', 1],
] as const;

export default function ScreenPage() {
  const rows = getNextData<any[]>('screen', []).slice(0, 400);
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">指标筛选</h1>
      <ScreenClient rows={rows} keys={SCREEN_KEYS.map((k) => [...k])} />
    </LegacyShell>
  );
}
