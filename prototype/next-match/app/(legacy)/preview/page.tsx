import LegacyShell from '../../../components/LegacyShell';
import Link from 'next/link';
import { listArticles } from '../../../lib/article';

export const dynamic = 'force-static';

export default function PreviewIndexPage() {
  const dates = listArticles('preview').sort().reverse();
  return (
    <LegacyShell active="features">
      <h1 className="page-h1">AI 报告</h1>
      <p className="page-sub">每日六板块：比赛总览、市场信心、逐场深度分析、预测汇总、联赛形势、串关推荐。</p>
      {dates.length === 0 ? <div className="nsp-empty">暂无报告</div> : <div className="rw-list">
        {dates.map((d) => <Link className="rw-item" href={`/preview/${d}`} key={d}>
          <span className="rw-date">{d}</span><span className="rw-title">AI 报告 · {d}</span>
        </Link>)}
      </div>}
    </LegacyShell>
  );
}
