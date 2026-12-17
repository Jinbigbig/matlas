import { legacyParamValues, legacyRoute } from '../../../lib/legacy';

export const dynamic = 'force-static';
export function generateStaticParams() {
  return legacyParamValues('preview').map((v) => ({ date: v }));
}

export default function Page(props: { params: { date: string } }) {
  const seg = ['preview', props.params.date];
  const page = legacyRoute(seg);
  if (!page) return <div style={{ padding: 40 }}>暂无数据 —</div>;
  return (<>
    <div dangerouslySetInnerHTML={{ __html: page.body }} />
    {page.scripts.map((c, i) => <script key={i} dangerouslySetInnerHTML={{ __html: c }} />)}
  </>);
}
