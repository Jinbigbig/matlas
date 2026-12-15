import { legacyPage } from '../lib/legacy';

export const dynamic = 'force-static';

/**
 * 就地迁移第一步：首页直接承载现有 Python 站已渲染的 DOM。
 * - 结构、样式（assets/style.css）、运行时脚本全部与现有站点同源，保证 1:1；
 * - 数据方式不变：脚本仍轮询 data/live/ + /api/live，实时比分照常刷新；
 * - 后续再把各区块（导航/比赛卡/积分轮播）逐个替换为 React 组件。
 * 原 React 组件版保留在 page.react.backup.tsx 供逐块替换参考。
 */
export default function HomePage() {
  const page = legacyPage('index.html');
  if (!page) return <div style={{ padding: 24 }}>暂无赛事数据</div>;
  return (
    <>
      <div dangerouslySetInnerHTML={{ __html: page.body }} />
      {page.scripts.map((code, i) => (
        <script key={i} dangerouslySetInnerHTML={{ __html: code }} />
      ))}
    </>
  );
}
