import type { IntelData } from '../lib/matchIntel';

/**
 * 阶段 2：情报 tab 内容组件。
 *
 * 内容由 Python 渲染层 pages.py::_intel_section 产出（伤停/重点关注/新闻动态/
 * 首发阵容/核心球员评分五块，含跨源去重与队名别名防串场等业务口径）。
 * 这里按「情报用原来方式内容 + 1:1」的要求，用真实 <section class="panel"> 元素
 * 逐块承载旧站 DOM，不重算、不臆造；数据经 lib/matchIntel 从同一份 _site 抽取
 * 并做过与迁移桥一致的 URL 改写。
 */
export default function MatchIntel({ sections }: IntelData) {
  return (
    <>
      {sections.map((s, i) => (
        <section key={i} className={s.cls} dangerouslySetInnerHTML={{ __html: s.html }} />
      ))}
    </>
  );
}
