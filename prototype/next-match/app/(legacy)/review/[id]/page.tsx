import LegacyShell from '../../../../components/LegacyShell';
import { getArticleBody } from '../../../../lib/article';

export const dynamic = 'force-static';

export function generateStaticParams() {
  // 从 _site 已生成的文章列表取；构建顺序 Python build 先于 Next build
  const fs = require('fs') as typeof import('fs');
  const path = require('path') as typeof import('path');
  const d = path.resolve(process.cwd(), '../..', '_site/review');
  if (!fs.existsSync(d)) return [];
  return fs.readdirSync(d).filter((f: string) => f.endsWith('.html') && f !== 'index.html').map((f: string) => ({ id: f.slice(0, -5) }));
}

export default function ReviewDetailPage({ params }: { params: { id: string } }) {
  const body = getArticleBody(`review/${params.id}.html`);
  return (
    <LegacyShell active="features">
      {body ? <div className="ins-article" dangerouslySetInnerHTML={{ __html: body }} />
        : <><h1 className="page-h1">赛后复盘</h1><div className="nsp-empty">该文章暂无内容</div></>}
    </LegacyShell>
  );
}
