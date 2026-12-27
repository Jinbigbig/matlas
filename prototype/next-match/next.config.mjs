/** @type {import('next').NextConfig} */
const nextConfig = {
  // 允许用环境变量指定独立构建目录，避免与 dev server 共用 .next 触发缓存清理冲突
  distDir: process.env.NEXT_DIST_DIR || '.next',
  // GH Pages 部署在 /matlas/ 子路径；CF 站点在根路径，构建时不传 NEXT_BASE。
  // 传 'matlas'（Git Bash 会把 '/matlas' 误转成 Windows 路径），这里补前导斜杠。
  basePath: process.env.NEXT_BASE ? '/' + process.env.NEXT_BASE.replace(/^\/+/, '') : '',
  // 让客户端组件也能拿到同一 basePath（避免 hydration 不一致）
  env: { NEXT_BASE: process.env.NEXT_BASE || '' },
  reactStrictMode: true,
  // 默认60秒无响应就重启静态worker；自动发布常在系统繁忙/内存紧张时跑，单页收集可能超过60秒。
  // 提高超时避免worker被SIGTERM误杀（不是失败重试次数增加，最终仍由自动构建日志与视觉门验收）。
  staticPageGenerationTimeout: Number(process.env.NEXT_STATIC_TIMEOUT || '600'),
  // 静态生成 4000+ 页时默认按空闲内存起多 worker，内存紧张会 OOM；用 NEXT_BUILD_CPUS 限制并发
  ...(process.env.NEXT_BUILD_CPUS ? { experimental: { cpus: Number(process.env.NEXT_BUILD_CPUS) } } : {}),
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
