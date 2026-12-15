/** 与旧站 extra_pages.py 完全一致的格式化helper —— 保证数值呈现逐字相同 */

export const dash = (v: any) => (v === null || v === undefined || v === '' ? '—' : v);

export function fnum(v: any, nd = 1): string {
  if (v === null || v === undefined || v === '') return '—';
  const n = Number(v);
  if (Number.isNaN(n)) return String(v);
  return n.toFixed(nd);
}

export function Pct({ v, nd = 1, cls = '' }: { v: any; nd?: number; cls?: string }) {
  if (v === null || v === undefined || v === '') return <>—</>;
  const n = Number(v);
  if (Number.isNaN(n)) return <>—</>;
  return <span className={'pct' + (cls ? ' ' + cls : '')}>{n.toFixed(nd)}%</span>;
}

export function Seq({ seq }: { seq: string[] | undefined }) {
  if (!seq || !seq.length) return <>—</>;
  return <>{seq.map((x, i) => <b key={i} className={'sq sq-' + x.toLowerCase()}>{x}</b>)}</>;
}

export function tagCls(tag: string): string {
  return ({ '共振上行': 'tg-up', '共振下行': 'tg-down', '强弱分化': 'tg-split' } as any)[tag] || 'tg-flat';
}
