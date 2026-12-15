/** @type {import('next').NextConfig} */
const nextConfig = {
  // 允许用环境变量指定独立构建目录，避免与 dev server 共用 .next 触发缓存清理冲突
  distDir: process.env.NEXT_DIST_DIR || '.next',
  reactStrictMode: true,
  compiler: {
    // 关键：让 emotion 生成 css-<hash>-<Label> 类名，对齐目标站
    emotion: {
      sourceMap: true,
      autoLabel: 'always',
      labelFormat: '[local]',
    },
  },
};

export default nextConfig;
