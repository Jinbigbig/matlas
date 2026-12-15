import { legacyRoute } from '../../lib/legacy';

export const dynamic = 'force-static';

export default function Page(props: { params: {} }) {
  const seg = ['standings'];
  const page = legacyRoute(seg);
  if (!page) return <div style={{ padding: 40 }}>暂无数据 —</div>;
  return (<>
    <div dangerouslySetInnerHTML={{ __html: page.body }} />
    {page.scripts.map((c, i) => <script key={i} dangerouslySetInnerHTML={{ __html: c }} />)}
  </>);
}
