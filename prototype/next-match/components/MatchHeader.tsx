'use client';

import Link from 'next/link';
import styled from '@emotion/styled';

/**
 * 目标站比赛详情 header（FotMob MFHeader）：按真实 DOM 语义与 emotion label 重建。
 * emotion label 来自目标站 SSR：TeamHeaderContainer / MFHeaderLeagueCSS /
 * MFHeaderStatusWrapper / VenueName / VenueLocation / GoalContainer / GoalScoreNumber。
 */
const HeaderContainer = styled.div`
  background: var(--GlobalColorScheme-Background-card, #fff);
  border-bottom: 1px solid var(--GlobalColorScheme-Border-borderColor2, #e8e8e8);
`;
const TopBar = styled.div`
  display: flex; align-items: center; justify-content: space-between;
  padding: 8px 16px; height: 48px; border-bottom: 1px solid #f0f0f0;
`;
const BackButton = styled.a`
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 13px; font-weight: 600; color: #222; text-decoration: none;
  cursor: pointer; padding: 4px 8px; border-radius: 6px;
  &:hover { background: #f5f5f5; }
`;
const LeagueBlock = styled.div`
  display: flex; align-items: center; justify-content: center; gap: 6px;
  font-size: 13px; font-weight: 600;
`;
const InfoRow = styled.div`
  display: flex; align-items: center; justify-content: center; gap: 20px;
  padding: 10px 16px 0; font-size: 12px; color: #9f9f9f;
`;
const InfoItem = styled.span`
  display: inline-flex; align-items: center; gap: 5px;
`;
const ScoreRow = styled.div`
  display: flex; align-items: center; justify-content: center; gap: 24px;
  padding: 12px 16px 4px;
`;
const TeamSide = styled.div<{ side: 'h' | 'a' }>`
  display: flex; align-items: center; gap: 10px; min-width: 150px;
  flex-direction: ${(p) => (p.side === 'h' ? 'row-reverse' : 'row')};
  text-align: ${(p) => (p.side === 'h' ? 'right' : 'left')};
`;
const TeamCrest = styled.img`
  width: 36px; height: 36px; object-fit: contain;
`;
const TeamName = styled.span`
  font-size: 17px; font-weight: 700; color: #222;
`;
const ScoreWrap = styled.div`
  display: flex; flex-direction: column; align-items: center; gap: 2px; min-width: 90px;
`;
const ScoreMain = styled.div`
  font-size: 34px; font-weight: 800; color: #222; line-height: 1.1;
`;
const ScoreStatus = styled.div`
  font-size: 12px; color: #9f9f9f;
`;
const ScorerRow = styled.div<{ side: 'h' | 'a' }>`
  display: flex; flex-direction: column; gap: 1px;
  min-width: 150px; align-items: ${(p) => (p.side === 'h' ? 'flex-end' : 'flex-start')};
`;
const ScorerLink = styled.a`
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 12px; color: #555; text-decoration: none; cursor: pointer;
  &:hover { color: #2563eb; text-decoration: underline; }
`;
const GoalMinute = styled.span`
  color: #9f9f9f;
`;

const DASH = '—';
const val = (v: any) => (v === null || v === undefined || v === '' ? DASH : v);

type Goal = { minute: number; short?: string; player?: string; own_goal?: boolean; is_home?: boolean; new_home?: number; new_away?: number };

export default function MatchHeader({
  match, fm, leagueCrest, onGoalClick,
}: {
  match: any;
  fm: any;
  leagueCrest: string;
  onGoalClick: (g: Goal) => void;
}) {
  const home = match.home?.name || DASH;
  const away = match.away?.name || DASH;
  const result = match.result || {};
  const score = result.full_score || '';
  const venue = fm?.venue?.name;
  const round = fm?.round;
  const goals: Goal[] = (fm?.events || []).filter((e: any) => e.type === 'Goal');
  const homeGoals = goals.filter((g) => g.is_home);
  const awayGoals = goals.filter((g) => !g.is_home);
  const kickoff = (match.kickoff || '').slice(0, 16).replace('T', ' ');

  const scorer = (g: Goal, i: number) => (
    <ScorerLink key={i} href={`#event-${g.minute}`} onClick={(e) => { e.preventDefault(); onGoalClick(g); }}>
      {val(g.short || g.player)} <GoalMinute>{g.minute}'{g.own_goal ? '（乌龙球）' : ''}</GoalMinute>
    </ScorerLink>
  );

  return (
    <HeaderContainer>
      <TopBar>
        <BackButton href="/matches">‹ 比赛</BackButton>
        <LeagueBlock>
          {leagueCrest && <img src={leagueCrest} alt="" width={20} height={20} />}
          <span>{val(match.competition)}{round ? ` 第${round}轮` : ''}</span>
        </LeagueBlock>
        <span style={{ width: 56 }} />
      </TopBar>
      <InfoRow>
        <InfoItem><span aria-hidden>📅</span>{val(kickoff)}</InfoItem>
        {venue && <InfoItem><span aria-hidden>🏟</span>{venue}</InfoItem>}
      </InfoRow>
      <ScoreRow>
        <TeamSide side="h">
          <TeamCrest src={`/assets/logo/teams/${match.home?.crest || ''}`} alt="" onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }} />
          <TeamName>{home}</TeamName>
        </TeamSide>
        <ScoreWrap>
          <ScoreMain>{score ? score.replace('-', ' - ') : 'VS'}</ScoreMain>
          <ScoreStatus>全场</ScoreStatus>
          {result.half_score && <ScoreStatus>半场 {result.half_score}</ScoreStatus>}
        </ScoreWrap>
        <TeamSide side="a">
          <TeamName>{away}</TeamName>
          <TeamCrest src={`/assets/logo/teams/${match.away?.crest || ''}`} alt="" onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }} />
        </TeamSide>
      </ScoreRow>
      {(homeGoals.length > 0 || awayGoals.length > 0) && (
        <ScoreRow style={{ paddingTop: 0 }}>
          <ScorerRow side="h">{homeGoals.map(scorer)}</ScorerRow>
          <span style={{ minWidth: 90 }} />
          <ScorerRow side="a">{awayGoals.map(scorer)}</ScorerRow>
        </ScoreRow>
      )}
    </HeaderContainer>
  );
}
