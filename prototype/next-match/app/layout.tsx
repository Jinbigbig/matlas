import type { Metadata } from 'next';
import fs from 'node:fs';
import path from 'node:path';
import './globals.css';
import './fm-match.css';
import VersionGuard from '../components/VersionGuard';

export const metadata: Metadata = {
  title: 'Matlas · 足球赛事量化图谱',
};

/**
 * 就地迁移：全站统一叠加现有 Python 站的完整样式表（assets/style.css，207KB）。
 * 该文件经 public/assets → _site/assets 符号链接提供，构建后同步到发布目录。
 * globals.css 是它的子集，保留只为兼容尚未迁移的原型页；style.css 后置覆盖，
 * 保证已迁移页面字体/颜色/尺寸/宽度与现有站点逐像素一致。
 */
export default function RootLayout({ children }: { children: React.ReactNode }) {
  const base = process.env.NEXT_BASE ? '/' + process.env.NEXT_BASE.replace(/^\/+|\/+$/g, '') : '';
  let version = '';
  try {
    const manifest = JSON.parse(fs.readFileSync(path.resolve(process.cwd(), '../../_site/version.json'), 'utf8'));
    version = String(manifest.version || '');
  } catch {
    /* 独立预览没有版本清单时不启用自动刷新 */
  }
  return (
    <html lang="zh-CN">
      <head>
        <link rel="stylesheet" href={`${base}/assets/style.css?v=${version || '20261218mob'}`} />
        <link rel="icon" type="image/png" href={`${base}/assets/favicon.png?v=20261218b`} />
      </head>
      <body>{children}<VersionGuard version={version} /></body>
    </html>
  );
}
