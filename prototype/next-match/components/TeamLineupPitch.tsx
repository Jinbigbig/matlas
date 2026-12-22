'use client';

import { useState } from 'react';

type Starter = {
  id?: string | number;
  name?: string;
  shirtNumber?: string | number;
  verticalLayout?: { x?: number; y?: number };
  performance?: {
    rating?: number;
    seasonRating?: number;
    seasonGoals?: number;
    seasonAssists?: number;
    events?: { type?: string }[];
  };
};

function BallIcon() {
  return (
    <svg viewBox="0 0 16 16" width="11" height="11" aria-hidden="true">
      <circle cx="8" cy="8" r="6.4" fill="none" stroke="currentColor" strokeWidth="1.4" />
      <path d="M8 4.4l2.7 1.9-1 3.2H6.3l-1-3.2z" fill="currentColor" />
      <path d="M8 1.7v2.7M13.9 6.3l-3.2 0M11.6 13l-1.3-3.5M4.4 13l1.3-3.5M2.1 6.3l3.2 0" fill="none" stroke="currentColor" strokeWidth="1.1" />
    </svg>
  );
}

function AssistIcon() {
  return (
    <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
      <path d="M1.8 3.4h3l1.4 3.1 3.1.5c2.3.4 3.8 1.5 4.9 3.8l-.8.7H2.5L1.8 9.3z" fill="currentColor" />
    </svg>
  );
}

export default function TeamLineupPitch({ starters }: { starters: Starter[] }) {
  const [failed, setFailed] = useState<Record<string, boolean>>({});
  return (
    <>
    <div className="tm-pitch-lines" aria-hidden="true"><i /><i /><i /></div>
    <div className="tm-lineup-pitch">
      {starters.map((p, i) => {
        const id = String(p.id || '');
        const key = id || `player-${i}`;
        const pos = p.verticalLayout || {};
        const perf = p.performance || {};
        const rating = perf.rating ?? perf.seasonRating;
        const events = perf.events || [];
        const goals = Number(perf.seasonGoals ?? events.filter((e) => e.type === 'goal').length) || 0;
        const assists = Number(perf.seasonAssists ?? events.filter((e) => e.type === 'assist').length) || 0;
        const fullName = String(p.name || '');
        const surname = fullName.split(' ').slice(-1)[0];
        const imgUrl = id ? `https://images.fotmob.com/image_resources/playerimages/${encodeURIComponent(id)}.png` : '';
        return (
          <div className="tm-lineup-player" key={key} style={{ left: `${Number(pos.x ?? 0.5) * 100}%`, bottom: `${Number(pos.y ?? 0.5) * 100}%` }}>
            {rating != null && <span className={`tm-player-rating${Number(rating) < 6.5 ? ' low' : ''}`}>{rating}</span>}
            <span className="tm-player-avatar" title={fullName}>
              {imgUrl && !failed[key]
                ? <img src={imgUrl} alt={`${fullName}头像`} loading="eager" onError={() => setFailed((old) => ({ ...old, [key]: true }))} />
                : <span className="tm-player-fallback">{p.shirtNumber || fullName.slice(0, 1) || '•'}</span>}
            </span>
            {(goals > 0 || assists > 0) && (
              <span className="tm-player-events">
                {goals > 0 && <span className="tm-ev-goal" title={`本赛季进球 ${goals}`} aria-label={`本赛季进球 ${goals}`}><BallIcon /><b>{goals}</b></span>}
                {assists > 0 && <span className="tm-ev-assist" title={`本赛季助攻 ${assists}`} aria-label={`本赛季助攻 ${assists}`}><AssistIcon /><b>{assists}</b></span>}
              </span>
            )}
            <span className="tm-player-name"><b>{p.shirtNumber}</b> {surname}</span>
          </div>
        );
      })}
    </div>
    </>
  );
}
