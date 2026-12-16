import { legacyRoute, legacyParamValues } from '../../../lib/legacy';

export const dynamic = 'force-static';
export function generateStaticParams() {
  // 从 _site 动态枚举：新增数据自动包含，根除漏改硬编码数组导致的 404。
  return legacyParamValues('standings').map((league) => ({ league }));
}

export default function Page(props: { params: { league: string } }) {
  const seg = ['standings', props.params.league];
  const page = legacyRoute(seg);
  if (!page) return <div style={{ padding: 40 }}>暂无数据 —</div>;
  return (<>
    <div dangerouslySetInnerHTML={{ __html: page.body }} />
    {page.scripts.map((c, i) => <script key={i} dangerouslySetInnerHTML={{ __html: c }} />)}
  </>);
}
