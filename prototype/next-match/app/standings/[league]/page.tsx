import { legacyRoute } from '../../../lib/legacy';
import LegacyAliasRedirect from '../../../components/LegacyAliasRedirect';
import { BASE } from '../../../lib/data';

export const dynamic = 'force-static';
export function generateStaticParams() {
  return ['世界杯', '世界杯20', '世预赛', '东亚锦', '亚冠乙', '亚冠精英', '亚洲杯', '亚洲杯23', '亚运女足', '亚运男足', '俱世界杯', '国际赛', '奥运女足', '奥运男足', '女世界杯', '女东亚锦', '巴甲', '德乙', '德甲', '意甲', '挪超', '日乙', '日职', '日职联', '欧冠', '欧协联', '欧国联', '欧洲杯', '欧罗巴', '欧锦赛21', '欧预赛', '沙特联', '沙职', '法乙', '法甲', '澳超', '瑞超', '美洲杯', '美职', '美职联', '芬超', '英冠', '英甲', '英超', '英锦标赛', '荷乙', '荷甲', '葡超', '西甲', '解放者杯', '金杯赛', '非洲杯', '韩职'].map(v => ({ league: v }));
}

export default function Page(props: { params: { league: string } }) {
  let league = props.params.league;
  try { league = decodeURIComponent(league); } catch {}
  if (league === '国际赛') return <LegacyAliasRedirect target={`${BASE}/worldcup/`} />;
  const seg = ['standings', props.params.league];
  const page = legacyRoute(seg);
  if (!page) return <div style={{ padding: 40 }}>暂无数据 —</div>;
  return (<>
    <div dangerouslySetInnerHTML={{ __html: page.body }} />
    {page.scripts.map((c, i) => <script key={i} dangerouslySetInnerHTML={{ __html: c }} />)}
  </>);
}
