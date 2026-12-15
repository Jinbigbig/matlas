'use client';

import styled from '@emotion/styled';

const HeaderContainer = styled.div`
  background: #fff;
  border: 1px solid rgba(232, 232, 232, 1);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 16px;
`;

const LeagueRow = styled.div`
  font-size: 12px;
  color: #9f9f9f;
  margin-bottom: 12px;
`;

const ScoreRow = styled.div`
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 16px;
`;

const Team = styled.div<{ align: 'left' | 'right' }>`
  display: flex;
  flex-direction: column;
  align-items: ${(p) => (p.align === 'left' ? 'flex-end' : 'flex-start')};
  gap: 8px;
`;

const Crest = styled.div`
  width: 48px;
  height: 48px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: 700;
  color: #fff;
`;

const TeamName = styled.div`
  font-size: 15px;
  font-weight: 600;
`;

const Score = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
`;
const ScoreLine = styled.div`
  font-size: 30px;
  font-weight: 700;
  letter-spacing: -1px;
`;
const Status = styled.div`
  font-size: 12px;
  color: #16a34a;
  font-weight: 600;
`;

type Props = {
  home: { name: string; id: number };
  away: { name: string; id: number };
  colors: { home: string; away: string };
  score: [number, number];
  league: string;
  round: string;
};

export default function Header({ home, away, colors, score, league, round }: Props) {
  return (
    <HeaderContainer>
      <LeagueRow>{league} · 第 {round} 轮</LeagueRow>
      <ScoreRow>
        <Team align="left">
          <Crest style={{ background: colors.home }}>{home.name.slice(0, 1)}</Crest>
          <TeamName>{home.name}</TeamName>
        </Team>
        <Score>
          <ScoreLine>
            {score[0]} - {score[1]}
          </ScoreLine>
          <Status>全场</Status>
        </Score>
        <Team align="right">
          <Crest style={{ background: colors.away }}>{away.name.slice(0, 1)}</Crest>
          <TeamName>{away.name}</TeamName>
        </Team>
      </ScoreRow>
    </HeaderContainer>
  );
}
