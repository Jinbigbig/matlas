/**
 * 站点 basePath（客户端/服务端共用，不含 Node 依赖）。
 * 由 next.config 的 env 注入 NEXT_BASE，保证服务端渲染与客户端 hydration 一致。
 */
export const BASE = process.env.NEXT_BASE
  ? '/' + process.env.NEXT_BASE.replace(/^\/+|\/+$/g, '')
  : '';
