import LegacyAliasRedirect from '../../components/LegacyAliasRedirect';
import { BASE } from '../../lib/data';

export const dynamic = 'force-static';

// 趋势共振已并入指标筛选；保留旧地址自动跳转，不再作为独立功能。
export default function Page() {
  return <LegacyAliasRedirect target={`${BASE}/screen/`} label="指标筛选" />;
}
