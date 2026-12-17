import { legacyParamValues, legacyRoute } from '../../../lib/legacy';

export const dynamic = 'force-static';
export function generateStaticParams() {
  return legacyParamValues('review').map((v) => ({ id: v }));
}

export default function Page(props: { params: { id: string } }) {
  const seg = ['review', props.params.id];
  const page = legacyRoute(seg);
  if (!page) return <div style={{ padding: 40 }}>暂无数据 —</div>;
  return (<>
    <div dangerouslySetInnerHTML={{ __html: page.body }} />
    {page.scripts.map((c, i) => <script key={i} dangerouslySetInnerHTML={{ __html: c }} />)}
  </>);
}
