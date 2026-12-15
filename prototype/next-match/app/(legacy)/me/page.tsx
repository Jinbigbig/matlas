import LegacyShell from '../../../components/LegacyShell';
import MeClient from './MeClient';
import { getNextData } from '../../../lib/data';

export const dynamic = 'force-static';

export default function MePage() {
  const archive = getNextData<any>('archive', { leagues: [], teams: [], dates: [] });
  const rows = getNextData<any[]>('export_rows', []);
  const teams: string[] = (archive.teams || []).map((t: any) => t[0]);
  const leagues: string[] = (archive.leagues || []).map((l: any) => l[0]);
  const matches = rows.map((r) => [r['日期'], r['编号'], r['联赛'], r['主队'], r['客队']]);
  return (
    <LegacyShell active="me">
      <MeClient teams={teams} leagues={leagues} matches={matches} />
    </LegacyShell>
  );
}
