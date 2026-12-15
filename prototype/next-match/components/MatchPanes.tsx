import type { MatchPane } from '../lib/matchPanes';

/**
 * 阶段 2：一级 tabs（数据/实况/阵容/积分榜/技术统计/分析）内容组件。
 *
 * 每个 pane 用真实的顶层元素（section/div）+ dangerouslySetInnerHTML 承载旧站 DOM，
 * 与情报块 MatchIntel 完全同构：不重算、不臆造，数据经 lib/matchPanes 从同一份 _site
 * 抽取并做过与迁移桥一致的 URL 改写。二级 tabs 的 radio/label 作为 section 内部内容
 * 原样承载，tab 切换（纯 CSS radio）不受影响。
 */
export function PaneNodes({ pane }: { pane: MatchPane }) {
  return (
    <>
      {pane.nodes.map((n, i) => {
        const Tag = n.tag as keyof JSX.IntrinsicElements;
        return <Tag key={i} className={n.cls} dangerouslySetInnerHTML={{ __html: n.html }} />;
      })}
    </>
  );
}

export default function MatchPanes({ panes }: { panes: MatchPane[] }) {
  return (
    <>
      {panes.map((pane) => (
        <PaneNodes key={pane.p} pane={pane} />
      ))}
    </>
  );
}
