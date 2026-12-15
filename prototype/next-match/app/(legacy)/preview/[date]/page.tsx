import LegacyShell from '../../../../components/LegacyShell';
import { getArticleBody } from '../../../../lib/article';

export const dynamic = 'force-static';

export function generateStaticParams() {
  const fs = require('fs') as typeof import('fs');
  const path = require('path') as typeof import('path');
  const d = path.resolve(process.cwd(), '../..', '_site/preview');
  if (!fs.existsSync(d)) return [];
  return fs.readdirSync(d).filter((f: string) => f.endsWith('.html') && f !== 'index.html').map((f: string) => ({ date: f.slice(0, -5) }));
}

export default function PreviewDetailPage({ params }: { params: { date: string } }) {
  const body = getArticleBody(`preview/${params.date}.html`);
  return (
    <LegacyShell active="features">
      {body ? <div className="ins-article" dangerouslySetInnerHTML={{ __html: body }} />
        : <><h1 className="page-h1">AI 报告</h1><div className="nsp-empty">该报告暂无内容</div></>}
    </LegacyShell>
  );
}
