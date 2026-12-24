# -*- coding: utf-8 -*-
"""
西方古典卜卦占星引擎 (William Lilly《基督教占星学》卷二 Horary)
- 复用 ephemeris.py (DE421) 与 dignities.py (先天/后天尊贵、互容)
- 判断 1 宫主/月亮 与 用神宫主的入相位 (Applying)、互容、同宫主自旺、月空亡与古典阻滞项
"""

from datetime import datetime

from .constants import SIGNS, PLANET_META, MAJOR_ASPECTS
from .ephemeris import compute_natal_positions, local_to_utc, resolve_location_ex
from .horoscope import compute_sky_snapshot, compute_void_of_course_moon
from .dignities import _find_mutual_reception, evaluate_essential_dignity

CATEGORY_HOUSE_MAP = {
    "love":   (7, "伴侣与情感关系"),
    "wealth": (2, "正财与收益落袋"),
    "coop":   (7, "合作签约与对手方"),
    "career": (10, "事业职位与权威认可"),
    "travel": (9, "出行远途与事务推进"),
    "misc":   (2, "所求事务与资源落袋"),
}


def _ang_diff(lon1: float, lon2: float) -> float:
    d = abs(lon1 - lon2) % 360.0
    return 360.0 - d if d > 180.0 else d


def _is_applying(lon1: float, spd1: float, lon2: float, spd2: float, asp_angle: float) -> tuple[bool, float]:
    """判断两颗星体是否正在入相位 (使用 0.02 天精细步长，防月亮越过精准点误判)"""
    cur_orb = abs(_ang_diff(lon1, lon2) - asp_angle)
    next_orb = abs(_ang_diff((lon1 + spd1 * 0.02) % 360.0, (lon2 + spd2 * 0.02) % 360.0) - asp_angle)
    return next_orb <= cur_orb, round(cur_orb, 2)


def evaluate_horary(
    category: str = "love",
    city: str = "贵阳",
    cast_dt: datetime | None = None,
) -> dict:
    """以问事时刻起古典卜卦星盘并评估成败"""
    now = cast_dt or datetime.now()
    chart = compute_natal_positions(now, city=city)
    _, _, tz_h, iana, _ = resolve_location_ex(city=city)
    utc_dt, _ = local_to_utc(now, tz_h, True, iana)
    sky = compute_sky_snapshot(utc_dt)
    voc = compute_void_of_course_moon(utc_dt, sky["bodies"])

    asc_sign_idx = chart["asc"]["sign_idx"]
    cusps_placidus = chart["cusps_placidus"]
    target_house, target_topic = CATEGORY_HOUSE_MAP.get(category, (7, "所求之事"))
    target_sign_idx = cusps_placidus[target_house - 1]["sign_idx"]

    lord_1 = SIGNS[asc_sign_idx]["ruler"]
    lord_t = SIGNS[target_sign_idx]["ruler"]

    p1_data = chart["planets"][lord_1]
    pt_data = chart["planets"][lord_t]
    moon_data = chart["planets"]["Moon"]

    score = 60
    reasons = []
    applying_hits = []

    def _add_reason(txt: str):
        if txt not in reasons:
            reasons.append(txt)

    if voc["is_voc"]:
        score -= 16
        _add_reason("天象处于月亮空亡期（古典占星核心警示：事情多半雷声大雨点小、推进不动）")

    # 同宫主处理 (1宫主与用神宫主同为一颗星，例如上升双子问事业双鱼/处女等)
    same_lord = (lord_1 == lord_t)
    if same_lord:
        d_info = evaluate_essential_dignity(
            lord_1, p1_data["sign_idx"], p1_data["deg_in_sign"], chart["is_day_chart"], chart["planets"]
        )
        d_score = d_info["score"]
        if d_score >= 3:
            score += 10
            _add_reason(f"问事人与目标宫同受{PLANET_META[lord_1]['cn']}守护且状态强旺，气场同频顺畅")
        elif d_score <= -3:
            score -= 6
            _add_reason(f"问事人与目标宫同受{PLANET_META[lord_1]['cn']}守护，但主星落陷受制，需借外力破局")
        else:
            score += 4
            _add_reason(f"问事人与目标宫同受{PLANET_META[lord_1]['cn']}守护，双方诉求天然一致")

    # 检查 1 宫主 & 月亮 对用神主星的入相位
    actors = [("Moon", moon_data)] if same_lord else [(lord_1, p1_data), ("Moon", moon_data)]
    for actor_name, actor_data in actors:
        if actor_name == lord_t:
            continue
        for asp in MAJOR_ASPECTS:
            is_app, orb = _is_applying(
                actor_data["lon"], actor_data["speed"],
                pt_data["lon"], pt_data["speed"],
                asp["angle"],
            )
            if orb <= 5.5 and is_app:
                actor_cn = PLANET_META[actor_name]["cn"]
                target_cn = PLANET_META[lord_t]["cn"]
                applying_hits.append(f"{actor_cn}入相{asp['cn']}{target_cn}({orb}°)")
                if asp["nature"] in ("soft", "major"):
                    score += 12
                    _add_reason("代表星正在精准合拢（入相位），说明事情有推进落地的基础")
                else:
                    score -= 8
                    _add_reason("代表星呈紧张对峙（刑冲入相），能谈但过程费劲、容易扯皮")
                break

    if not applying_hits and not same_lord and not voc["is_voc"]:
        _add_reason("双方代表星暂无直接入相位，需要你主动创造联系或等条件成熟")

    # 古典互容 (Mutual Reception) 检测
    mr_p1 = _find_mutual_reception(lord_1, p1_data["sign_idx"], chart["planets"])
    mr_moon = _find_mutual_reception("Moon", moon_data["sign_idx"], chart["planets"])
    mr_hit = False
    if not same_lord and mr_p1 and lord_t in mr_p1:
        mr_hit = True
        score += 10
        _add_reason(f"1宫主({PLANET_META[lord_1]['cn']})与用神主星({PLANET_META[lord_t]['cn']})形成互容，双方有台阶可下、易达成妥协")
    elif mr_moon and lord_t in mr_moon:
        mr_hit = True
        score += 8
        _add_reason(f"月亮与用神主星({PLANET_META[lord_t]['cn']})互容，过程虽有周折但能获配合")

    # 古典阻滞检查: 土星落 1 宫或 7 宫
    sat_house = chart["planets"]["Saturn"]["house_placidus"]
    if sat_house in (1, 7):
        score -= 8
        _add_reason(f"土星落在第{sat_house}宫，主现实阻力、拖延或心理压力偏大")

    # 木星吉利加持
    jup_house = chart["planets"]["Jupiter"]["house_placidus"]
    if jup_house in (1, target_house):
        score += 8
        _add_reason(f"木星照耀第{jup_house}宫，有贵人托底或额外好运加持")

    score = max(15, min(95, int(round(score))))
    return {
        "cast_time": now.strftime("%Y-%m-%d %H:%M:%S"),
        "asc_sign": SIGNS[asc_sign_idx]["cn"],
        "target_house": target_house,
        "target_topic": target_topic,
        "lord_1": PLANET_META[lord_1]["cn"],
        "lord_target": PLANET_META[lord_t]["cn"],
        "same_lord": same_lord,
        "mutual_reception": mr_hit,
        "moon_sign": moon_data["sign_cn"],
        "voc": voc["is_voc"],
        "applying_hits": applying_hits,
        "score": score,
        "reasons": reasons[:4],
    }
