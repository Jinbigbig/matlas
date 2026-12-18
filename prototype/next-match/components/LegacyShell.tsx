'use client';

import SiteHeader from './SiteHeader';

export default function LegacyShell({ active, children }: { active?: string; children: React.ReactNode }) {
  return (
    <>
      <SiteHeader active={active} />
      <main className="page-main">{children}</main>
      <footer className="site"><div className="wrap"><p>Matlas · 足球赛事量化图谱</p></div></footer>
      <a className="back-top" href="#" aria-label="回顶部">
        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 19V5" /><path d="M6 11l6-6 6 6" />
        </svg>
      </a>
    </>
  );
}
