import type { FmMatchData, FmH2H } from '../../lib/fmMatch';
import FmShell, { type FmTabKey } from './FmShell';
import FmHero from './FmHero';
import {
  FmReviewCard, FmMomentumStatsCard, FmEventsCard, FmLineupCard,
  FmTeamFormCard, FmNextMatchCard, FmNewsCard, FmAboutCard,
} from './FmCards';
import FmSidebar from './FmSidebar';
import FmStatsPanel from './FmStatsPanel';
import { FmTableCard, FmH2HCard } from './FmTabCards';

/**
 * 单场页 FotMob DOM 组件树（960+300 两列）。
 * 一级标签与目标站一致，各自为独立页面：
 * 数据 / 实况 / 阵容 / 积分榜 / 技术统计 / 对决；
 * 每页均复用 hero + tabs + 右栏（场馆/裁判/同轮赛程/解析/预测），仅左栏内容不同。
 */
export default function FmMatchPage({ data, tab = 'facts' }: { data: FmMatchData; tab?: FmTabKey }) {
  let content;
  if (tab === 'stats') {
    content = <FmStatsPanel d={data} />;
  } else if (tab === 'lineup') {
    content = <FmLineupCard d={data} full />;
  } else if (tab === 'commentary') {
    content = data.events.length
      ? <FmEventsCard d={data} />
      : <section className="fmx-card fmx-empty-card">暂无文字直播数据</section>;
  } else if (tab === 'table') {
    content = <FmTableCard d={data} />;
  } else if (tab === 'h2h') {
    content = <FmH2HCard d={data} />;
  } else {
    content = (
      <>
        <FmReviewCard d={data} />
        <FmMomentumStatsCard d={data} />
        <FmEventsCard d={data} />
        <FmLineupCard d={data} />
        <FmTeamFormCard d={data} />
        <FmNextMatchCard d={data} />
        <FmNewsCard d={data} />
        <FmAboutCard d={data} />
      </>
    );
  }
  return (
    <FmShell
      id={data.id}
      activeTab={tab}
      hero={<FmHero d={data} />}
      content={content}
      right={<FmSidebar d={data} />}
    />
  );
}

export type { FmH2H };
