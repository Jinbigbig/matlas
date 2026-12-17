import type { FmMatchData } from '../../lib/fmMatch';
import FmShell from './FmShell';
import FmHero from './FmHero';
import {
  FmReviewCard, FmMomentumStatsCard, FmAllStatsPanel, FmEventsCard, FmLineupCard,
  FmTeamFormCard, FmNextMatchCard, FmNewsCard, FmAboutCard,
} from './FmCards';
import FmSidebar from './FmSidebar';

/**
 * 第 3 步：单场页 FotMob DOM 组件树。
 * 列布局 960 + 300（gap16），顺序与目标站一致：
 * Header/Facts tabs → Match review → Momentum + Top stats → Events → Lineup →
 * Team form → Next match → News → About；右栏 Stadium / Referee / Round fixtures / Insights / Poll。
 * 只渲染有真实数据的卡片（缺数据不造占位），无 fotmob_details 的场次走旧页兜底。
 */
export default function FmMatchPage({ data }: { data: FmMatchData }) {
  return (
    <FmShell
      hero={<FmHero d={data} />}
      facts={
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
      }
      statsPanel={<FmAllStatsPanel d={data} />}
      right={<FmSidebar d={data} />}
    />
  );
}
