'use client';

import styled from '@emotion/styled';

/**
 * 目标站 emotion class：css-<hash>-<Label>
 * 用 styled 且变量名 = 目标站语义名 → labelFormat:[local] 生成同名后缀。
 * 样式值来自目标站 SSR CSS：
 *   .EventContainer{grid-template-columns:1fr auto 1fr;gap:16px;padding:0 16px}
 *   .EventTimeMain{width:32px;height:32px;border-radius:20px;background:var(--EventIcons-grey);font-size:12px;font-weight:700}
 *   .GoalScoreNumber{color:var(--EventIcons-green)}
 *   .SubIn{color:var(--EventIcons-green)} .SubOut{color:var(--EventIcons-red)}
 */

const MatchEventsWrapper = styled.ul`
  list-style: none;
  margin: 0;
  padding: 8px 0;
`;

const MatchEventItemWrapper = styled.li`
  display: block;
`;

const EventContainer = styled.div`
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  gap: 16px;
  padding: 0 16px;
  min-height: 44px;
  align-items: center;
`;

const EventItemCSS = styled.div<{ side: 'h' | 'a' }>`
  text-align: ${(p) => (p.side === 'h' ? 'right' : 'left')};
  font-size: 14px;
  line-height: 1.13;
  letter-spacing: 0.24px;
`;

const EventTimeWrapper = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
`;

const EventTimeMain = styled.span`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 20px;
  background: var(--EventIcons-grey);
  font-size: 12px;
  font-weight: 700;
`;

const GoalScoreNumber = styled.span`
  color: var(--EventIcons-green);
  font-weight: 700;
`;

const GoalStringCSS = styled.div`
  line-height: 1.13;
  letter-spacing: 0.24px;
  white-space: nowrap;
`;

const SubText = styled.div`
  font-size: 12px;
  line-height: 14px;
  font-weight: 500;
  color: var(--GlobalColorScheme-Text-secondaryText);
`;

const SubIn = styled.span`
  color: var(--EventIcons-green);
`;
const SubOut = styled.span`
  color: var(--EventIcons-red);
`;

type Props = { events: any[]; homeName: string; awayName: string };

export default function Events({ events, homeName, awayName }: Props) {
  const sorted = [...(events || [])].sort((a, b) => (a.time || 0) - (b.time || 0));

  return (
    <div className="panel">
      <div className="panel-title">赛事</div>
      <MatchEventsWrapper>
        {sorted.map((e, i) => {
          const isHome = !!e.isHome;
          const isGoal = e.type === 'Goal';
          const isSub = e.type === 'Substitution';
          const isCard = e.type === 'Card';
          const score =
            e.newScore && Array.isArray(e.newScore)
              ? `(${e.newScore[0]}-${e.newScore[1]})`
              : '';

          const name = e.nameStr || e.shortName || e.playerName || '';
          const assist = e.assistStr ? (
            <SubText>{e.assistStr}</SubText>
          ) : null;

          const content = (
            <GoalStringCSS>
              {isGoal && e.ownGoal ? `${name} (OG)` : name}{' '}
              {isGoal && score && (
                <GoalScoreNumber>
                  {e.newScore[0]}-{e.newScore[1]}
                </GoalScoreNumber>
              )}
              {isCard && e.card === 'Yellow' ? '🟨' : isCard && e.card === 'Red' ? '🟥' : null}
              {isSub && e.swap && (
                <SubText>
                  <SubIn>IN</SubIn> / <SubOut>OUT</SubOut>
                </SubText>
              )}
              {assist}
            </GoalStringCSS>
          );

          const hCell = (
            <EventItemCSS side="h">{isHome ? content : null}</EventItemCSS>
          );
          const aCell = (
            <EventItemCSS side="a">{!isHome ? content : null}</EventItemCSS>
          );

          return (
            <MatchEventItemWrapper key={`${e.time}-${i}`}>
              <EventContainer>
                {hCell}
                <EventTimeWrapper>
                  <EventTimeMain>{e.time}</EventTimeMain>
                </EventTimeWrapper>
                {aCell}
              </EventContainer>
            </MatchEventItemWrapper>
          );
        })}
      </MatchEventsWrapper>
      <div style={{ padding: '0 16px 12px', fontSize: 11, color: '#9f9f9f' }}>
        主队 {homeName} · 客队 {awayName}
      </div>
    </div>
  );
}
