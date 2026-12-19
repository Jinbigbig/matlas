import LegacyAliasRedirect from '../../components/LegacyAliasRedirect';
import { BASE } from '../../lib/data';

export const dynamic = 'force-static';

// Elo评级与赛程难度已并入深度数据页的 #elo 区块；旧地址自动跳转。
export default function Page() {
  return <LegacyAliasRedirect target={`${BASE}/depth/#elo`} label="深度数据 · Elo 评级" />;
}
