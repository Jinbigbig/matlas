'use client';

import { createContext, useContext } from 'react';
import type { FmTabKey } from './FmShell';

/** 单场页标签切换（客户端状态，对应目标站 hash 切换不刷新页面）。 */
export const FmTabContext = createContext<(tab: FmTabKey) => void>(() => {});

export function useFmTab(): (tab: FmTabKey) => void {
  return useContext(FmTabContext);
}
