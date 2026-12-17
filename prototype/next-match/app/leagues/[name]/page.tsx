import { legacyRoute } from '../../../lib/legacy';

export const dynamic = 'force-static';
export function generateStaticParams() {
  return ['亚冠乙', '亚冠精英', '亚运女足', '亚运男足', '国际赛', '巴甲', '巴西杯', '德乙', '德国杯', '德甲', '意大利杯', '意甲', '挪超', '日职乙', '日职联', '日联赛杯', '杯赛', '欧冠', '欧协联', '欧国联', '欧罗巴', '沙特联', '法乙', '法甲', '澳超', '瑞超', '美职联', '芬超', '英冠', '英联杯', '英超', '英锦标赛', '荷乙', '荷兰杯', '荷甲', '葡超', '西甲', '解放者杯', '韩K联'].map(v => ({ name: v }));
}

export default function Page(props: { params: { name: string } }) {
  const seg = ['leagues', props.params.name];
  const page = legacyRoute(seg);
  if (!page) return <div style={{ padding: 40 }}>暂无数据 —</div>;
  return (<>
    <div dangerouslySetInnerHTML={{ __html: page.body }} />
    {page.scripts.map((c, i) => <script key={i} dangerouslySetInnerHTML={{ __html: c }} />)}
  </>);
}
