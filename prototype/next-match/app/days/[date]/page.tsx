import { legacyRoute, legacyParamValues } from '../../../lib/legacy';

export const dynamic = 'force-static';
export function generateStaticParams() {
  // 从 _site/days 动态枚举：新增交易日自动包含，不再因漏改硬编码数组而 404。
  return legacyParamValues('days').map((date) => ({ date }));
}

export default function Page(props: { params: { date: string } }) {
  const seg = ['days', props.params.date];
  const page = legacyRoute(seg);
  if (!page) return <div style={{ padding: 40 }}>暂无数据 —</div>;
  return (<>
    <div dangerouslySetInnerHTML={{ __html: page.body }} />
    {page.scripts.map((c, i) => <script key={i} dangerouslySetInnerHTML={{ __html: c }} />)}
  </>);
}
