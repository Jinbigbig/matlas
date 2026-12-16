import { legacyRoute, legacyParamValues } from '../../../lib/legacy';

export const dynamic = 'force-static';
export function generateStaticParams() {
  // 从 _site 动态枚举：新增数据自动包含，根除漏改硬编码数组导致的 404。
  return legacyParamValues('news').map((slug) => ({ slug }));
}

export default function Page(props: { params: { slug: string } }) {
  const seg = ['news', props.params.slug];
  const page = legacyRoute(seg);
  if (!page) return <div style={{ padding: 40 }}>暂无数据 —</div>;
  return (<>
    <div dangerouslySetInnerHTML={{ __html: page.body }} />
    {page.scripts.map((c, i) => <script key={i} dangerouslySetInnerHTML={{ __html: c }} />)}
  </>);
}
