'use client';

import React, { useState, useMemo } from 'react';
import {
  ResponsiveContainer, ComposedChart, Area, XAxis, YAxis,
  ReferenceLine, ReferenceDot, CartesianGrid, Tooltip,
} from 'recharts';

/**
 * 严格对照目标站 JS chunk 13202.e8a96f1d1a1f57e2.js 的 momentum 组件：
 * - splitColor offset = max / (max - min)
 * - 单个 Area, stroke/fill = url(#splitColor), fillOpacity .9, activeDot false
 * - 曲线 Bezier(大图) / CatmullRom(小图) → 用 type="monotone"/"natural" 近似
 * - X 轴 reversed,tick 0'/HT/FT
 * - onMouseMove → cursorMinute；ReferenceLine + ReferenceDot(r=4, fillOpacity .5)
 * - 事件按分钟分组打点
 */

type MomentumPoint = { minute: number; value: number | null };
type TeamColors = { home: string; away: string };

type Props = {
  data: MomentumPoint[];
  teamColors: TeamColors;
  homeName: string;
  awayName: string;
  events: any[];
};

const MONTH_TICKS = [0, 45, 90.75];
const tickFmt = (v: number) => (v === 0 ? "0'" : v === 45 ? 'HT' : 'FT');

// 目标站 W 组件：渐变 offset 算法
const splitOffset = (data: MomentumPoint[]) => {
  const vals = data.map((d) => d.value ?? 0);
  const mx = Math.max(...vals);
  const mn = Math.min(...vals);
  return mx === mn ? 0.5 : mx / (mx - mn);
};

export default function Momentum({ data, teamColors, homeName, awayName, events }: Props) {
  const [cursorMinute, setCursorMinute] = useState<number | null>(null);

  const offset = useMemo(() => splitOffset(data), [data]);

  // 目标站：事件按 minute 分组，只取有 value 的点做图标
  const goalEvents = useMemo(
    () =>
      (events || [])
        .filter((e) => e.type === 'Goal')
        .map((e) => ({
          minute: e.time,
          side: e.isHome ? 'home' : 'away',
          name: e.nameStr || e.shortName || '',
        })),
    [events]
  );

  const cursorPoint = cursorMinute == null ? null : data.find((d) => d.minute === cursorMinute);

  return (
    <div className="panel">
      <div className="panel-title">进球威胁度走势</div>
      <div style={{ width: '100%', height: 260, padding: '8px 8px 4px' }}>
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart
            data={data}
            margin={{ top: 10, right: 16, bottom: 0, left: 16 }}
            onMouseMove={(e: any) => {
              if (e && e.activeLabel != null) setCursorMinute(Number(e.activeLabel));
            }}
            onMouseLeave={() => setCursorMinute(null)}
            tabIndex={-1}
          >
            <defs>
              <linearGradient id="splitColor" x1="0" y1="0" x2="0" y2="1">
                <stop offset={offset} stopColor={teamColors.home} stopOpacity={1} />
                <stop offset={offset} stopColor={teamColors.away} stopOpacity={1} />
              </linearGradient>
            </defs>

            <CartesianGrid vertical={false} stroke="#e3e3e3" strokeDasharray="3 3" />
            <ReferenceLine y={0} stroke="#e3e3e3" strokeWidth={1} />

            <XAxis
              dataKey="minute"
              type="number"
              domain={[0, 90.75]}
              ticks={MONTH_TICKS}
              tickFormatter={tickFmt as any}
              reversed
              stroke="#9f9f9f"
              tick={{ fontSize: 12, fill: '#9f9f9f' }}
              tickLine={false}
              axisLine={false}
            />
            <YAxis hide domain={['dataMin', 'dataMax']} />

            <Tooltip content={() => null} cursor={{ stroke: 'transparent' }} />

            <Area
              type="monotone"
              dataKey="value"
              stroke="url(#splitColor)"
              fill="url(#splitColor)"
              fillOpacity={0.9}
              activeDot={false}
              isAnimationActive={false}
              connectNulls={false}
            />

            {goalEvents.map((g, i) => (
              <ReferenceLine
                key={`ev-${i}`}
                x={g.minute}
                stroke="#9f9f9f"
                strokeDasharray="2 2"
                strokeWidth={1}
              />
            ))}

            {cursorMinute != null && (
              <ReferenceLine x={cursorMinute} stroke="#9f9f9f" strokeWidth={1.5} />
            )}
            {cursorPoint && cursorPoint.value != null && (
              <ReferenceDot
                x={cursorPoint.minute}
                y={cursorPoint.value}
                r={4}
                fill={cursorPoint.value >= 0 ? teamColors.home : teamColors.away}
                fillOpacity={0.5}
                stroke="#fff"
                strokeWidth={1}
              />
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 16px 12px', fontSize: 12 }}>
        <span style={{ color: teamColors.home, fontWeight: 600 }}>{homeName}</span>
        <span style={{ color: teamColors.away, fontWeight: 600 }}>{awayName}</span>
      </div>
    </div>
  );
}
