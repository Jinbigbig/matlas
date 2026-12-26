#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""网易红彩「数据」tab 采集 → hongcai.json

数据链路：
  scripts/matches_data.json（当日竞彩场次名单）
  + 红彩官方赛程 getMatchSFCList/v2（自带 jcNum 竞彩编号 → matchInfoId，
  按编号严格对应，不依赖上下文 ID）
    → /api/front/matchInfo/v5/data/compare/{id}
      统计对比 / 风格指数 / 裁判执法 / 比赛地天气 / 盘路走势 / 交锋统计 /
      进球时段分布 / 主客分项战绩
    → /api/front/matchInfo/v5/analyse/{id}
      赛前分析短句（含 <span> 标签，清洗为纯文本）/ 伤停名单（带位置与伤情）
    → hongcai.json（按竞彩编号索引，matlas import 与 _gen_report 共用同一份）

口径说明：
  · matchInfoId 只取自红彩自家赛程接口，compare.matchInfo.jcNum（周一001）
    再兜底校准一次，确保编号与场次严格对应，不靠队名猜。
  · 红彩的 winGameRate / winPlateRate / bigGameRate 是 0~1 小数，这里统一
    转成百分数（整数），下游直接展示，不必各自再乘 100。
  · goalDistList 的 scored / conceded 是内嵌 JSON 字符串，元素为
    [占比%, 个数, 起始分钟, 结束分钟]，这里拆成 {pct, n, from, to}。
  · 盘路 / 交锋的 listResultList 是 [3,1,0]（胜/平/负），转成 "WDL" 序列。
  · 伤停 onPlay：受伤 → out，停赛 → suspended；state 作伤情说明（肌肉受伤等）。
  · ELO 曲线需付费订阅，不采集。

用法：
  python _fetch_hongcai.py               # 采当日全部场次
  python _fetch_hongcai.py --date 2026-11-03
  python _fetch_hongcai.py --only 周一001,周一002
  python _fetch_hongcai.py --raw out.json   # 附带保存原始接口响应
"""

from __future__ import annotations

import pathlib as _pathlib
ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent  # matlas 根


import argparse
import json
import re
import sys
import time
import urllib.request
from datetime import date as _date

BASE = 'https://hongcai.163.com'
MATCHES = 'scripts/matches_data.json'
OUT = str(ROOT / "data" / "hongcai.json")
HEADERS = {
    'User-Agent': ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) '
                   'AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148'),
    'Referer': 'https://hongcai.163.com/vuehtml/compare/',
    'Accept': 'application/json, text/plain, */*',
}

# 盘路 / 交锋的 8 个维度（红彩字段名 → 本站风格 key）
DISH_KEYS = (
    ('homeSame6', 'home6'), ('homeSame12', 'home12'),
    ('allTeam6', 'all6'), ('allTeam12', 'all12'),
    ('leagueSame6', 'lg6'), ('leagueSame12', 'lg12'),
    ('homeAndLeagueSame6', 'home_lg6'), ('homeAndLeagueSame12', 'home_lg12'),
)

# 统计对比 10 项（红彩字段名 → 本站 key）
STAT_KEYS = (
    ('possessionPct', 'possession'), ('shotsPerMatch', 'shots'),
    ('shotsAgainstPerMatch', 'shots_against'), ('cornersPerMatch', 'corners'),
    ('foulsPerMatch', 'fouls'), ('freeKicksPerMatch', 'freekicks'),
    ('yellowCardsPerMatch', 'yellow'), ('redCardsPerMatch', 'red'),
    ('goalEfficiency', 'attack_eff'), ('defenseEfficiency', 'defense_eff'),
)

# 风格指数 7 维（红彩 goal 即进攻）
STYLE_KEYS = (
    ('goal', 'attack'), ('defense', 'defense'), ('possession', 'possession'),
    ('duel', 'duel'), ('discipline', 'discipline'), ('value', 'value'),
    ('overall', 'overall'),
)

RE_TAG = re.compile(r'<[^>]+>')
RE_FIRST_NUM = re.compile(r'-?\d+(?:\.\d+)?')


def api(path: str, tries: int = 3):
    """GET 一个红彩接口，返回 data 字段；失败重试后抛异常。"""
    url = BASE + path if path.startswith('/') else f'{BASE}/{path}'
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15) as resp:
                payload = json.loads(resp.read().decode('utf-8'))
            if payload.get('code') != 200:
                raise RuntimeError(f"code={payload.get('code')}: {payload.get('message')}")
            return payload.get('data')
        except Exception as e:  # noqa: BLE001 - 网络抖动重试，末次抛出
            last = e
            if i + 1 < tries:
                time.sleep(1.5 * (i + 1))
    raise last  # type: ignore[misc]


def soft(path: str):
    """单接口失败不阻塞整体：返回 (data, err)。"""
    try:
        return api(path), None
    except Exception as e:  # noqa: BLE001
        return None, str(e)


SFC_LIST = '/api/web/matchInfo/getMatchSFCList/v2'
SFC_LIST_WAP = '/api/wap/matchInfo/v4/getMatchSFCList'
FOCUS_LIST = '/api/wap/matchInfo/v4/getUserFocusMatch/0/50'
MATCH_INFO_LIST = '/api/wap/matchInfo/v4/getMatchInfoList/1'
# 本场新闻动态：红彩资讯流（type=3 = 按 matchInfoId 取）
NEWS_LIST = '/api/front/forum/topic/index/article/list?type=3&offset=0&limit=8&id='
# 资讯正文：App 原生详情页（路由 117）走的就是这个接口，topicInfo.content 为全文
NEWS_DETAIL = '/api/front/forum/topic/info?topicId='
IDS_CACHE = str(_pathlib.Path(__file__).resolve().parent / 'hc_ids_cache.json')
# 红彩 matchInfoId 分段：欧洲联赛 548xxxxx、亚洲/澳超等 557xxxxx。
# 竞彩停售或未进在售接口的场次（如日职）只能按队名从这些段里反查。
# 558xxxx 是红彩新分配的赛事 ID 段（2026-12-26 实际出现 5582062/5582204/5582210）。
# 只扫旧 548/557 段会把澳超与部分英冠误当成“红彩未收录”，继续拿体彩 ID 请求而得到空/错数据。
ID_SCAN_SEGS = (range(5580000, 5587000, 100), range(5480000, 5486000, 100), range(5570000, 5576000, 100))


def _row_of(x: dict) -> dict:
    """红彩赛程/详情记录 → {matchInfoId, home, away, teams}。"""
    return {
        'matchInfoId': int(x.get('matchInfoId')),
        'home': str((x.get('homeTeam') or {}).get('teamName') or ''),
        'away': str((x.get('guestTeam') or {}).get('teamName') or ''),
        'teams': {
            'home': team_obj(x.get('homeTeam')),
            'guest': team_obj(x.get('guestTeam')),
        },
    }


def _scan_ids_by_team(sched: list[dict], missing_nums: set[str]) -> dict[str, dict]:
    """按队名从 ID 段反查缺失场次的 matchInfoId。

    红彩的 getMatchSFCList 只覆盖竞彩在售场次，已开赛/停售的日职等不在其中；
    getUserFocusMatch 只给少量精选。对仍缺的场次，用批量详情接口扫 ID 段，
    以「主客队名同时命中」为判据（jcNum 会跨日期撞号，不能只靠编号）。
    """
    want = {}
    for m in sched:
        num = str(m.get('matchNumStr') or '').strip()
        if num in missing_nums:
            home = str(m.get('homeTeamName') or m.get('homeTeam') or m.get('home') or '').strip()
            away = str(m.get('awayTeamName') or m.get('awayTeam') or m.get('away') or '').strip()
            want[num] = (home, away)
    if not want:
        return {}
    out: dict[str, dict] = {}
    for seg in ID_SCAN_SEGS:
        for start in seg:
            ids = ','.join(str(i) for i in range(start, start + 100))
            try:
                rows = api(f'{MATCH_INFO_LIST}?matchInfoIds={ids}', tries=1) or []
            except Exception:  # noqa: BLE001 - 扫描段内大量空号，失败即跳过
                continue
            for x in rows:
                h = str((x.get('homeTeam') or {}).get('teamName') or '')
                a = str((x.get('guestTeam') or {}).get('teamName') or '')
                jc = str(x.get('jcNum') or '').strip()
                for num, (wh, wa) in list(want.items()):
                    if num in out:
                        continue
                    # 队名双向包含（简称/全称），并且红彩自带编号与竞彩编号一致
                    pair = lambda s, w: bool(w and s and (w in s or s in w))
                    if pair(h, wh) and pair(a, wa) and (not jc or jc == num):
                        out[num] = _row_of(x)
            if len(out) == len(want):
                return out
            time.sleep(0.08)
    return out


def hc_ids(day: str = '') -> dict[str, dict]:
    """红彩当日全部竞彩场次 → {竞彩编号: {matchInfoId, home, away, teams}}。

    三源合并保证 20 场全覆盖：
      1) getMatchSFCList（web + wap）——竞彩在售场次，自带 jcNum
      2) getUserFocusMatch——精选/关注场次（含部分日职）
      3) 按队名扫描 ID 段——停售/未收录场次的兜底
    扫描结果按日期缓存，避免每日重复扫 12000 个 ID。
    """
    out: dict[str, dict] = {}

    def _absorb(rows):
        for x in rows or []:
            num = str(x.get('jcNum') or '').strip()
            mid = x.get('matchInfoId')
            if num and mid:
                out[num] = _row_of(x)

    for path in (SFC_LIST, SFC_LIST_WAP):
        try:
            _absorb(api(path) or [])
        except Exception as e:  # noqa: BLE001
            print(f'⚠️ 红彩赛程接口失败 {path}: {e}', file=sys.stderr)
    try:
        focus = api(FOCUS_LIST) or {}
        _absorb((focus.get('hotList') if isinstance(focus, dict) else None) or [])
    except Exception as e:  # noqa: BLE001
        print(f'⚠️ 红彩关注赛程失败: {e}', file=sys.stderr)

    # 用当日赛程名单算出仍缺编号，按队名扫描补齐
    try:
        with open(MATCHES, encoding='utf-8') as f:
            sched = [m for m in (json.load(f) or {}).get('matches', [])
                     if str(m.get('matchNumStr') or '').strip()]
    except Exception:  # noqa: BLE001
        sched = []
    missing = {str(m['matchNumStr']).strip() for m in sched} - set(out)

    cache_key = day or _sched_day()
    cache = {}
    if cache_key:
        try:
            with open(IDS_CACHE, encoding='utf-8') as f:
                cache = json.load(f) or {}
        except Exception:  # noqa: BLE001
            pass
    cached = (cache.get(cache_key) or {}) if cache_key else {}
    for num in list(missing):
        if num in cached and cached[num].get('matchInfoId'):
            out[num] = cached[num]
            missing.discard(num)

    if missing:
        scanned = _scan_ids_by_team(sched, missing)
        out.update(scanned)
        if scanned and cache_key:
            cache.setdefault(cache_key, {}).update(scanned)
            try:
                with open(IDS_CACHE, 'w', encoding='utf-8') as f:
                    json.dump(cache, f, ensure_ascii=False, indent=1)
            except Exception:  # noqa: BLE001
                pass
    return out


def emb(v):
    """红彩部分字段是「内嵌 JSON 字符串」，且常再包一层 {"compareData": "..."}。"""
    if isinstance(v, dict) and v.get('compareData') is not None:
        v = v.get('compareData')
    if isinstance(v, str):
        try:
            return json.loads(v)
        except ValueError:
            return {}
    return v or {}


def pct100(v) -> int | None:
    """0~1 小数 → 百分数整数。"""
    try:
        return round(float(v) * 100)
    except (TypeError, ValueError):
        return None


def num(v):
    try:
        f = float(v)
        return int(f) if f == int(f) else round(f, 2)
    except (TypeError, ValueError):
        return None


def first_num(v):
    """从「12°C」「64%」「3.7m/s」这类带单位字符串里取数字。"""
    if isinstance(v, (int, float)):
        return num(v)
    m = RE_FIRST_NUM.search(str(v or ''))
    return num(m.group()) if m else None


def seq_of(arr) -> str:
    """[3,1,0] → "WDL"。"""
    m = {'3': 'W', '1': 'D', '0': 'L'}
    return ''.join(m.get(str(x), '') for x in (arr or []))


def norm_bucket(b: dict | None) -> dict | None:
    """盘路/交锋的单维度：多场统计 + 胜平负序列。"""
    if not isinstance(b, dict) or not b:
        return None
    n = num(b.get('matchNum'))
    if not n:
        return None
    return {
        'n': n,
        'w': num(b.get('winNum')) or 0,
        'd': num(b.get('dogfallNum')) or 0,
        'l': num(b.get('loserNum')) or 0,
        'win_rate': pct100(b.get('winGameRate')),
        'plate_rate': pct100(b.get('winPlateRate')),
        'big_rate': pct100(b.get('bigGameRate')),
        'gf': num(b.get('goalNum')),
        'ga': num(b.get('ballverlustNum')),
        'seq': seq_of(b.get('listResultList')),
    }


def norm_stat_list(items, id_keys: tuple) -> dict:
    """把 dishList / meetingList（[{teamId, ...8 维}]）整理成 {home|away: {key: bucket}}。"""
    out = {}
    for it in items or []:
        if not isinstance(it, dict):
            continue
        tid = it.get('teamId')
        side = 'home' if tid == id_keys[0] else ('away' if tid == id_keys[1] else None)
        if not side:
            continue
        got = {}
        for src, key in DISH_KEYS:
            b = norm_bucket(it.get(src))
            if b:
                got[key] = b
        if got:
            out[side] = got
    return out


def norm_goal_dist(items, id_keys: tuple) -> dict:
    """进球时段分布 → {home|away: {scored: [...], conceded: [...]}}。"""
    out = {}
    for it in items or []:
        if not isinstance(it, dict):
            continue
        tid = it.get('teamId')
        side = 'home' if tid == id_keys[0] else ('away' if tid == id_keys[1] else None)
        if not side:
            continue
        got = {}
        for kind in ('scored', 'conceded'):
            arr = emb(it.get(kind))
            if not isinstance(arr, list):
                continue
            rows = []
            for x in arr:
                if not isinstance(x, list) or len(x) < 4:
                    continue
                # 实测口径：[个数, 占比%, 起始分钟, 结束分钟]
                rows.append({'n': num(x[0]), 'pct': num(x[1]),
                             'from': num(x[2]), 'to': num(x[3])})
            if rows:
                got[kind] = rows
        if got:
            out[side] = got
    return out


def norm_ref_stats(b: dict | None) -> dict | None:
    """裁判执法战绩：场次/胜平负 + 场均黄红点。"""
    if not isinstance(b, dict) or not b:
        return None
    n = num(b.get('matchCount'))
    if not n:
        return None
    return {
        'n': n,
        'w': num(b.get('winCount')) or 0,
        'd': num(b.get('drawCount')) or 0,
        'l': num(b.get('lossCount')) or 0,
        'yellow': num(b.get('averageYellowCard')),
        'red': num(b.get('averageRedCard')),
        'pen': num(b.get('averagePenalty')),
    }


def norm_wx_stats(b: dict | None) -> dict | None:
    """某天气等级下的战绩（红彩 winRate 已是百分数，不再乘 100）。"""
    if not isinstance(b, dict) or not b:
        return None
    n = num(b.get('matchCount'))
    if not n:
        return None
    return {
        'n': n,
        'w': num(b.get('winCount')) or 0,
        'd': num(b.get('drawCount')) or 0,
        'l': num(b.get('lossCount')) or 0,
        'win_rate': first_num(b.get('winRate')),
    }


def norm_injuries(rows) -> list[dict]:
    """伤停名单：onPlay 受伤→out / 停赛→suspended，state 作伤情。"""
    out = []
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        name = str(r.get('playerName') or '').strip()
        if not name:
            continue
        play = str(r.get('onPlay') or '').strip()
        state = str(r.get('state') or '').strip()
        # 红彩的 onPlay 只分「受伤 / 停赛」两类，轮休也被归到停赛里，
        # 用 state 再校正一次：轮休算缺阵、state 明确写停赛的才算停赛。
        if '轮休' in state:
            status = 'out'
        elif '停赛' in play or '停赛' in state:
            status = 'suspended'
        elif '伤' in play or '伤' in state:
            status = 'out'
        else:
            status = 'doubt'
        out.append({
            'name': name,
            'position': str(r.get('position') or '').strip(),
            'shirt': str(r.get('shirtNumberStr') or r.get('shirtNumber') or '').strip(),
            'player_id': r.get('playerId'),
            'logo': str(r.get('logo') or '').strip(),
            'status': status,
            'state': state,
        })
    return out


def _odds_rows(lst) -> list[dict]:
    """初盘 / 变盘明细 → [{t: 毫秒时间戳, o: [主胜, 平, 客胜]}]，按时间升序。"""
    out = []
    for it in lst or []:
        if not isinstance(it, dict):
            continue
        items = it.get('playItemList') or []
        odds = [num((x or {}).get('odds')) for x in items]
        if len(odds) < 3 or any(o is None for o in odds[:3]):
            continue
        out.append({'t': int(it.get('updateTimeLong') or 0), 'o': odds[:3]})
    out.sort(key=lambda r: r['t'])
    return out


def norm_odds(oa: dict | None) -> dict | None:
    """指数分析：让球（HHDA）与让球 0（HDA）两档，各带初盘到即时的全部时点。"""
    oa = oa or {}
    hh, hd = _odds_rows(oa.get('hhdaDetailList')), _odds_rows(oa.get('hdaDetailList'))
    out = {}
    if hh:
        rows = [r for r in (oa.get('hhdaDetailList') or []) if isinstance(r, dict)]
        out['hhda'] = {
            'concede': str((rows[-1] if rows else {}).get('concede') or '').strip(),
            'rows': hh,
        }
    if hd:
        rows = [r for r in (oa.get('hdaDetailList') or []) if isinstance(r, dict)]
        out['hda'] = {
            'concede': str((rows[-1] if rows else {}).get('concede') or '0').strip() or '0',
            'rows': hd,
        }
    return out or None


def norm_count(v) -> dict | None:
    """交锋 / 战绩汇总桶：场次 + 胜平负 + 进失 + 三项比率。"""
    if not isinstance(v, dict) or not num(v.get('matchNum')):
        return None
    return {
        'n': num(v.get('matchNum')),
        'w': num(v.get('winNum')) or 0,
        'd': num(v.get('dogfallNum')) or 0,
        'l': num(v.get('loserNum')) or 0,
        'gf': num(v.get('goalNum')),
        'ga': num(v.get('ballverlustNum')),
        'plate': pct100(v.get('winPlateRate')),
        'win': pct100(v.get('winGameRate')),
        'big': pct100(v.get('bigGameRate')),
    }


def norm_rows(lst, cap: int = 30) -> list[dict]:
    """逐场明细：日期 / 赛事 / 主客队与比分 / 半场 / 让球盘 / 盘路结果。"""
    out = []
    for x in (lst or [])[:cap]:
        if not isinstance(x, dict):
            continue
        out.append({
            'd': str(x.get('matchTime') or '').strip(),
            'lg': str(x.get('leagueMatchName') or '').strip(),
            'h': str(x.get('homeName') or x.get('homeTeamName') or '').strip(),
            'hid': num(x.get('homeId')),
            'hs': num(x.get('homeScore')),
            'g': str(x.get('guestName') or x.get('guesteTeamName') or '').strip(),
            'gid': num(x.get('guestId')),
            'gs': num(x.get('guestScore')),
            'half': str(x.get('halfScore') or '').strip(),
            'hc': num(x.get('handicap')),
            'st': num(x.get('status')),
        })
    return out


def norm_meeting(mt: dict | None) -> dict | None:
    """交锋战绩：全部 / 主场两套口径，各带汇总与逐场表。"""
    mt = mt or {}
    out = {}
    for key, ck, lk in (('all', 'allMeetingCountVo', 'allMeetingList'),
                        ('home', 'homeMeetingCountVo', 'homeMeetingList')):
        c, rows = norm_count(mt.get(ck)), norm_rows(mt.get(lk))
        if c or rows:
            out[key] = {'c': c, 'rows': rows}
    return out or None


def norm_recent(dr: dict | None) -> dict | None:
    """近期战绩（disroad）：主客队各一套，全部赛事里再分全部 / 主场。"""
    dr = dr or {}
    out = {}
    for side, key in (('home', 'homeMatchInfo'), ('guest', 'guestMatchInfo')):
        blk = dr.get(key) or {}
        got = {}
        for scope, ck, lk in (('all', 'allDishCountVo', 'allMatchList'),
                              ('team', 'teamDishCountVo', 'teamMatchList')):
            c, rows = norm_count(blk.get(ck)), norm_rows(blk.get(lk))
            if c or rows:
                got[scope] = {'c': c, 'rows': rows}
        if got:
            out[side] = got
    return out or None


def simp(s) -> str:
    """上游正文/人名统一转简体（「內山翔太」「曺貴裁」这类），再修回人名里的乾。"""
    txt = str(s or "")
    try:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from matlas.t2s import to_simplified

        txt = to_simplified(txt)
    except Exception:  # noqa: BLE001 - 转换失败就按原文出，构建期红线还会兜一层
        return txt
    return txt.replace("干贵士", "乾贵士")


def norm_news(rows) -> list[dict]:
    """新闻动态：红彩本场资讯流（标题 / 发布时间 / 评论数 / 缩略图）。"""
    out = []
    for a in rows or []:
        t = (a or {}).get('topic') or {}
        title = str(t.get('title') or '').strip()
        if not title:
            continue
        img = t.get('img') or {}
        out.append({
            'title': simp(title),
            'time': str(t.get('time') or '').strip(),
            'comments': int(t.get('commentNum') or 0),
            'img': str(img.get('url') or '') if isinstance(img, dict) else '',
            'id': t.get('topicId'),
        })
    return out


def fill_news_content(news: list[dict], workers: int = 6) -> int:
    """就地补齐每条资讯的正文（红彩 topic/info 接口），返回成功条数。

    列表接口只给标题；正文在 App 原生资讯详情页，接口 topicInfo.content 为全文。
    并发抓取、单条失败不阻塞，已抓过的（content 非空）直接跳过，便于增量补采。
    """
    import concurrent.futures as cf

    todo = [n for n in news if n.get('id') and not n.get('content')]
    if not todo:
        return 0

    def one(n: dict) -> bool:
        d, err = soft(f"{NEWS_DETAIL}{n['id']}")
        if err or not isinstance(d, dict):
            return False
        ti = d.get('topicInfo') or {}
        body = simp(str(ti.get('content') or '').strip())
        if not body:
            return False
        n['content'] = body
        ui = d.get('userInfo') or {}
        if ui.get('nickname'):
            n['source'] = simp(str(ui['nickname']))
        if ti.get('area'):
            n['area'] = simp(str(ti['area']))
        if ti.get('createTime'):
            n['created'] = ti['createTime']
        return True

    ok = 0
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for hit in ex.map(one, todo):
            ok += bool(hit)
    return ok


def norm_lineup(lu: dict | None) -> dict | None:
    """球员情报：首发阵容（阵型 / 首发 / 替补），红彩 lineup 接口。"""
    lu = lu or {}
    if not lu.get('matchInfoId'):
        return None
    out = {'confirmed': bool(lu.get('confirmed'))}
    for side, pk in (('home', 'homePlayList'), ('away', 'awayPlayList')):
        ps = lu.get(pk) or []
        start, bench = [], []
        for p in ps:
            row = {
                'no': str(p.get('shirtNumberStr') or p.get('shirtNumber') or ''),
                'name': simp(p.get('name')),
                'pos': (p.get('xaxis'), p.get('yaxis')),
            }
            if not row['name']:
                continue
            (start if p.get('firstStatus') == 1 else bench).append(row)
        team = lu.get('homeTeam' if side == 'home' else 'guestTeam') or {}
        form = lu.get('homeFormation' if side == 'home' else 'awayFormation') or ''
        if start or bench:
            out[side] = {'team': str(team.get('teamName') or '').strip(),
                         'formation': str(form).strip(),
                         'start': start, 'bench': bench}
    return out if len(out) > 1 else None


def norm_fixture(fx: dict | None) -> dict | None:
    """未来赛事：两队各自接下来的比赛（日期 / 赛事 / 主客对阵）。"""
    fx = fx or {}
    out = {}
    for side, key in (('home', 'homeTeam'), ('guest', 'guestTeam')):
        blk = fx.get(key) or {}
        rows = []
        for x in (blk.get('appTeamFixtureDetailDtoList') or []):
            rows.append({
                'date': str(x.get('date') or ''),
                'league': str(x.get('leagueMatchName') or ''),
                'home': str(x.get('homeTeamName') or ''),
                'away': str(x.get('guesteTeamName') or ''),
                'interval': x.get('timeInterval'),
            })
        rows.sort(key=lambda r: r['date'])
        if rows:
            out[side] = {'team': str(blk.get('teamName') or ''), 'rows': rows}
    return out or None


def clean_lines(rows) -> list[str]:
    """赛前分析短句：去 HTML 标签、去空行、去重。"""
    out, seen = [], set()
    for r in rows or []:
        txt = RE_TAG.sub('', str((r or {}).get('content') or '')).strip()
        txt = re.sub(r'\s+', ' ', txt)
        if txt and txt not in seen:
            seen.add(txt)
            out.append(txt)
    return out


def crest_sync(matches: dict) -> None:
    """把本场次的队徽落成本地素材与持久映射（网易图标优先）。

    只在采到数据时跑；失败只打印，不影响 hongcai.json 本身。
    """
    rows = []
    for got in (matches or {}).values():
        for side in ('home', 'guest'):
            t = (got.get('teams') or {}).get(side) or {}
            if not (t.get('name') or t.get('full')):
                continue
            for nm in (t.get('name'), t.get('full')):
                if nm:
                    rows.append({'name': nm, 'icon': t.get('icon'), 'en': t.get('en')})
    if not rows:
        return
    try:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from matlas import crest_map
        r = crest_map.fill(rows)
        # 顺带回扫近几天的页面：漏掉的队只要别名或赛程源能对上，这里自动补
        s = crest_map.sweep()
        if s.get('ok'):
            print(f'[队徽] 回扫补录 {s["ok"]} 队')
        msg = f'[队徽] 命中 {r["ok"]} 队'
        if r['fail']:
            msg += f'，待补 {len(set(r["fail"]))} 队（下轮自动重试）'
        print(msg + ' / ' + crest_map.stats())
    except Exception as e:  # noqa: BLE001 - 队徽非关键路径
        print(f'[队徽] 补图跳过: {e}', file=sys.stderr)


def team_obj(x) -> dict:
    """红彩球队对象 → 队徽补图要用的最小字段（名称/英文名/图标地址）。"""
    x = x or {}
    return {
        'name': str(x.get('teamName') or x.get('fullName') or '').strip(),
        'full': str(x.get('fullName') or '').strip(),
        'en': str(x.get('teamEnName') or '').strip(),
        'icon': str(x.get('teamIcon') or '').strip(),
    }


def fetch_one(info: dict) -> dict:
    """采一场：数据对比 + 赛前分析。info 来自 matches_data.json 的单场。"""
    hc_id = int(info['matchId'])
    cmp_data, err = soft(f'/api/front/matchInfo/v5/data/compare/{hc_id}')
    if err:
        raise RuntimeError(f'数据对比失败: {err}')
    cmp_data = cmp_data or {}
    ana, a_err = soft(f'/api/front/matchInfo/v5/analyse/{hc_id}')
    ana = ana or {}
    info_data, i_err = soft(f'/api/front/matchInfo/v2/data/info/{hc_id}')
    info_data = info_data or {}
    line_data, _l_err = soft(f'/api/front/matchInfo/v4/lineup/info?matchInfoId={hc_id}')
    line_data = line_data or {}
    news_data, _n_err = soft(f'{NEWS_LIST}{hc_id}&sportType=1&isNew=0')
    news_data = news_data or []
    news = norm_news(news_data)
    fill_news_content(news)

    mi = cmp_data.get('matchInfo') or {}
    # ID 错位守卫：matches_data 的 matchId 若是体彩 ID，红彩会返回别场比赛
    # （甚至历史旧赛），空数据还算无害，错场数据会整块灌进 extras。校验队名。
    mi_home = str((mi.get('homeMatchTeam') or {}).get('teamName') or '').strip()
    mi_guest = str((mi.get('guestMatchTeam') or {}).get('teamName') or '').strip()
    if mi and mi_home and mi_guest:
        sch_home, sch_away = str(info.get('home') or '').strip(), str(info.get('away') or '').strip()
        pair_ok = lambda a, b: bool(a and b and (a in b or b in a))
        if not ((pair_ok(sch_home, mi_home) or pair_ok(mi_home, sch_home))
                and (pair_ok(sch_away, mi_guest) or pair_ok(mi_guest, sch_away))):
            raise RuntimeError(f'红彩ID错位: 红彩返回 {mi_home} vs {mi_guest}')
    hid, gid = mi.get('homeId'), mi.get('guestId')
    stats = cmp_data.get('statsCompare') or {}
    style = cmp_data.get('styleCompare') or {}
    rng = cmp_data.get('range') or {}

    def _side_stat(blk):
        got = {}
        for src, key in STAT_KEYS:
            v = num((blk or {}).get(src))
            if v is not None:
                got[key] = v
        return got

    def _side_style(blk):
        got = {}
        for src, key in STYLE_KEYS:
            v = num((blk or {}).get(src))
            if v is not None:
                got[key] = v
        return got

    def _side_range(blk):
        got = {}
        for src, key in (('game', 'n'), ('win', 'w'), ('draw', 'd'), ('loss', 'l'),
                         ('score', 'gf'), ('lossScore', 'ga'),
                         ('rank', 'rank'), ('point', 'pts'), ('scoreDiff', 'gd')):
            v = num((blk or {}).get(src))
            if v is not None:
                got[key] = v
        return got

    # range 四象限：主/客队 × 赛季总/主场/客场。全季只有 total，
    # 主客分项各只有 4 场左右的小样本，两套口径分开存，不混用。
    ht_rng = rng.get('homeTeam') or {}
    gt_rng = rng.get('guestTeam') or {}
    range_out = {
        'home_total': _side_range(ht_rng.get('total')),
        'away_total': _side_range(gt_rng.get('total')),
        'home_home': _side_range(ht_rng.get('home')),
        'home_guest': _side_range(ht_rng.get('guest')),
        'away_home': _side_range(gt_rng.get('home')),
        'away_guest': _side_range(gt_rng.get('guest')),
    }
    # 兼容旧键：home=主队主场、away=客队客场（下游按这两键取「同主客」口径）
    range_out['home'] = range_out['home_home']
    range_out['away'] = range_out['away_guest']

    ref = emb(cmp_data.get('refereeCompare'))
    wx = emb(cmp_data.get('weatherCompare'))
    referee = None
    if ref.get('nameZh') or ref.get('nameEn'):
        referee = {
            'name': str(ref.get('nameZh') or ref.get('nameEn') or '').strip(),
            'name_en': str(ref.get('nameEn') or '').strip(),
            'career': norm_ref_stats(ref.get('overall')),
            'by_home': norm_ref_stats(ref.get('homeTeam')),
            'by_away': norm_ref_stats(ref.get('guestTeam')),
        }
    weather = None
    if wx.get('weatherName') or wx.get('temperature') is not None:
        # 红彩风速单位 m/s，站内 Open-Meteo 用 km/h，统一折算成 km/h 便于对比替换
        wind_ms = first_num(wx.get('wind'))
        weather = {
            'name': str(wx.get('weatherName') or '').strip(),
            'temperature': first_num(wx.get('temperature')),
            'humidity': first_num(wx.get('humidity')),
            'wind': round(wind_ms * 3.6) if wind_ms is not None else None,
            'by_home': norm_wx_stats(wx.get('homeTeam')),
            'by_away': norm_wx_stats(wx.get('guestTeam')),
        }

    out = {
        'hc_id': hc_id,
        'jc_num': str(mi.get('jcNum') or info.get('matchNumStr') or '').strip(),
        'league': str((cmp_data.get('leagueMatch') or {}).get('leagueName')
                      or info.get('league') or '').strip(),
        'kickoff': str(mi.get('matchTime') or '').strip(),
        'home': str((mi.get('homeMatchTeam') or {}).get('teamName') or info.get('home') or '').strip(),
        'away': str((mi.get('guestMatchTeam') or {}).get('teamName') or info.get('away') or '').strip(),
        'stats': {'home': _side_stat(stats.get('home')), 'away': _side_stat(stats.get('away'))},
        'style': {'home': _side_style(style.get('home')), 'away': _side_style(style.get('away'))},
        'range': range_out,
        'referee': referee,
        'weather': weather,
        'dish': norm_stat_list(cmp_data.get('dishList'), (hid, gid)),
        'meeting': norm_stat_list(cmp_data.get('meetingList'), (hid, gid)),
        # 详情视图三块：指数分析（初盘/即时全部时点）、交锋逐场、近期战绩逐场
        'odds': norm_odds(info_data.get('oddsAnalyse')),
        'meeting_list': norm_meeting(info_data.get('meeting')),
        'recent': norm_recent(info_data.get('dishroad')),
        'fixture': norm_fixture(info_data.get('fixture')),
        'lineup': norm_lineup(line_data),
        'news': news,
        'goal_dist': norm_goal_dist(cmp_data.get('goalDistList'), (hid, gid)),
        'analyse': {
            'home': clean_lines(ana.get('homeAnalyseVo')),
            'guest': clean_lines(ana.get('guestAnalyseVo')),
        },
        'injuries': {
            'home': norm_injuries(ana.get('homeInjure')),
            'guest': norm_injuries(ana.get('guestInjure')),
        },
        # 队徽补图用：红彩自带网易图标地址与英文名，赛程源没编号时靠它兜底
        'teams': info.get('hc_teams') or {
            'home': team_obj(mi.get('homeMatchTeam') or ana.get('homeTeam')),
            'guest': team_obj(mi.get('guestMatchTeam') or ana.get('guestTeam')),
        },
    }
    if a_err:
        out['_warn'] = f'赛前分析缺失: {a_err}'
    return out


def _sched_day() -> str:
    """取 matches_data.json 自带的报告日。

    系统日期不可靠：凌晨到上午这段时间已经跨到开赛日，而报告日仍是前一天
    （例：周二 09:35 跑，场次是「周一001」，报告日应为周一）。用报告日
    才能让 matlas / _gen_report 的日期校验对得上。
    """
    try:
        with open(MATCHES, encoding='utf-8') as f:
            return str((json.load(f) or {}).get('today') or '')[:10]
    except Exception:  # noqa: BLE001
        return ''


def load_schedule(day: str | None) -> list[dict]:
    try:
        with open(MATCHES, encoding='utf-8') as f:
            d = json.load(f)
    except Exception as e:  # noqa: BLE001
        print(f'读取 {MATCHES} 失败: {e}', file=sys.stderr)
        return []
    if day and str(d.get('today') or '')[:10] not in ('', day):
        print(f'⚠️ {MATCHES} 的 today={d.get("today")} 与请求日期 {day} 不一致，'
              f'仍按文件内容采集', file=sys.stderr)
    sched = [m for m in (d.get('matches') or []) if str(m.get('matchNumStr') or '').strip()]
    # 红彩官方赛程按编号校准 matchId（红彩 matchInfoId 与任何外部 ID 空间都不同）
    ids = hc_ids(day or '')
    if ids:
        hit = miss = 0
        for m in sched:
            num = str(m.get('matchNumStr') or '').strip()
            row = ids.get(num)
            if row:
                m['matchId'] = str(row['matchInfoId'])
                m['hc_teams'] = row.get('teams')
                # 用红彩赛程的官方队名覆盖，保证 fetch_one 的错位守卫拿到正确队名
                if row.get('home'):
                    m['home'] = row['home']
                if row.get('away'):
                    m['away'] = row['away']
                hit += 1
            else:
                miss += 1
                # matches_data 的 matchId 是体彩 ID，不是红彩 matchInfoId；未匹配时绝不能直接拿来请求红彩。
                m['_hc_unresolved'] = True
        print(f'[红彩赛程] 编号对上 {hit} 场' + (f'，{miss} 场红彩未收录' if miss else ''))
    else:
        for m in sched:
            m['_hc_unresolved'] = True
    return sched


def main() -> None:
    ap = argparse.ArgumentParser(description='网易红彩数据tab采集 → hongcai.json')
    ap.add_argument('--date', default=None, help='日期（仅用于校核 matches_data.json，默认今天）')
    ap.add_argument('--only', default='', help='只采指定编号，逗号分隔，如 周一001,周一002')
    ap.add_argument('--raw', default='', help='同时保存原始接口响应到该文件')
    args = ap.parse_args()

    today = args.date or _sched_day() or _date.today().isoformat()
    sched = load_schedule(today)
    only = {x.strip() for x in args.only.split(',') if x.strip()}
    if only:
        sched = [m for m in sched if m.get('matchNumStr') in only]
    if not sched:
        print('今日无场次可采')
        return

    matches: dict[str, dict] = {}
    raw_all: dict[str, dict] = {}
    miss: list[str] = []
    for m in sched:
        num_s = str(m.get('matchNumStr') or '')
        if m.get('_hc_unresolved'):
            msg = f'{num_s} {m.get("home")}vs{m.get("away")}: 红彩赛程未匹配到 matchInfoId，跳过（不使用体彩 ID）'
            miss.append(msg)
            print(f'  - {msg}')
            continue
        try:
            got = fetch_one(m)
        except Exception as e:  # noqa: BLE001 - 单场失败只记缺失
            miss.append(f'{num_s} {m.get("home")}vs{m.get("away")}: {e}')
            print(f'  ✗ {num_s} {m.get("home")} vs {m.get("away")} — {e}')
            continue
        key = got.get('jc_num') or num_s
        if key != num_s:
            print(f'  ⚠️ {num_s} 红彩返回编号 {key}，按 matches_data 的编号归档', file=sys.stderr)
            key = num_s
        matches[key] = got
        st = got['stats']['home']
        print(f'  ✓ {num_s} {got["home"]} vs {got["away"]} — '
              f'统计 {len(st)} 项 / 伤停 {len(got["injuries"]["home"])}+'
              f'{len(got["injuries"]["guest"])} / 分析 '
              f'{len(got["analyse"]["home"])}+{len(got["analyse"]["guest"])} 条'
              + (f' / ⚠️ {got["_warn"]}' if got.get('_warn') else ''))
        raw_all[key] = got
        time.sleep(0.4)

    payload = {
        'updated': time.strftime('%Y-%m-%d %H:%M'),
        'date': today,
        'source': '网易红彩',
        'count': len(matches),
        'matches': matches,
        'missing': miss,
    }
    if not matches and miss:
        print('\n[!] 本轮未采到任何红彩详情，保留现有 hongcai.json，避免用空文件覆盖。')
        return
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print(f'\n已写入 {OUT}：{len(matches)}/{len(sched)} 场'
          + (f'，缺失 {len(miss)} 场' if miss else ''))
    crest_sync(matches)
    if args.raw:
        with open(args.raw, 'w', encoding='utf-8') as f:
            json.dump(raw_all, f, ensure_ascii=False, indent=1)
        print(f'原始响应已保存 {args.raw}')


if __name__ == '__main__':
    main()
