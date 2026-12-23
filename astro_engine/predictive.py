# -*- coding: utf-8 -*-
"""
西方占星三重共振推运引擎：
1. 大运层：法达星限 (Firdaria — Benjamin Dykes《古典占星预测》)
2. 流年层：年小限 (Annual Profections — Chris Brennan《希腊占星学》)
3. 扳机层：外行星行运 (Outer Planet Transits — Robert Hand《占星推运》)
"""

from datetime import datetime, timedelta
from .constants import (
    SIGNS,
    PLANET_META,
    HOUSE_THEMES,
    FIRDARIA_DAY,
    FIRDARIA_NIGHT,
    FIRDARIA_SUB_ORDER,
    MAJOR_ASPECTS,
)
from .ephemeris import compute_planet_longitudes_utc, compute_year_planet_series_utc

TRANSIT_PLANETS = ["Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"]


def _ang_diff(lon1: float, lon2: float) -> float:
    d = abs(lon1 - lon2) % 360.0
    return min(d, 360.0 - d)


def _safe_bday(birth_dt: datetime, yr: int) -> datetime:
    try:
        return birth_dt.replace(year=yr)
    except ValueError:
        return birth_dt.replace(year=yr, month=2, day=28)


def _exact_age_years(birth_dt: datetime, target_dt: datetime) -> float:
    if target_dt <= birth_dt:
        return 0.0
    age_int = target_dt.year - birth_dt.year
    bday_this = _safe_bday(birth_dt, target_dt.year)
    if target_dt < bday_this:
        age_int -= 1
        last_bday = _safe_bday(birth_dt, target_dt.year - 1)
        next_bday = bday_this
    else:
        last_bday = bday_this
        next_bday = _safe_bday(birth_dt, target_dt.year + 1)
    span_sec = max(1.0, (next_bday - last_bday).total_seconds())
    frac = max(0.0, min(0.999999, (target_dt - last_bday).total_seconds() / span_sec))
    return age_int + frac


def compute_firdaria(birth_dt: datetime, is_day_chart: bool, target_dt: datetime) -> dict:
    """
    计算指定日期所处的法达主限与副限 (Firdaria — Benjamin Dykes 正统波斯法达)
    注：南北交点 (NorthNode/SouthNode) 依古典规则不细分副限；按精确公历周年计算并兼容 >=75 岁第二轮循环。
    """
    seq = FIRDARIA_DAY if is_day_chart else FIRDARIA_NIGHT
    age_years = _exact_age_years(birth_dt, target_dt)
    cycle_num = int(age_years // 75.0)
    cycle_age = age_years - cycle_num * 75.0
    base_yr = birth_dt.year + cycle_num * 75

    elapsed = 0.0
    for main_planet, dur in seq:
        if elapsed <= cycle_age < elapsed + dur:
            in_main = cycle_age - elapsed
            start_yr = base_yr + int(elapsed)
            end_yr = base_yr + int(elapsed + dur)
            if main_planet in ("NorthNode", "SouthNode"):
                sub_planet = main_planet
                sub_cn = "无副限(交点期)"
            else:
                sub_len = dur / 7.0
                sub_idx = min(6, int(in_main / sub_len))
                start_i = FIRDARIA_SUB_ORDER.index(main_planet)
                sub_planet = FIRDARIA_SUB_ORDER[(start_i + sub_idx) % 7]
                sub_cn = PLANET_META[sub_planet]["cn"]

            return {
                "main_planet": main_planet,
                "main_cn": PLANET_META[main_planet]["cn"],
                "sub_planet": sub_planet,
                "sub_cn": sub_cn,
                "period_years": f"{start_yr}-{end_yr}",
                "label": f"法达【{PLANET_META[main_planet]['cn']}大运 · {sub_cn}小运】（{start_yr}-{end_yr}）",
            }
        elapsed += dur

    return {"main_planet": "Sun", "main_cn": "太阳", "sub_planet": "Sun", "sub_cn": "太阳", "period_years": "", "label": ""}


def compute_annual_profection(birth_dt: datetime, asc_sign_idx: int, target_year: int, sample_month: int = 7) -> dict:
    """
    年小限法 (Annual Profections)：
    按周岁推进（0岁=1宫，1岁=2宫... 每12年轮回），使用整宫制确定流年激活宫位与流年主星 (Lord of the Year)
    """
    sample_dt = datetime(target_year, sample_month, 1)
    age = target_year - birth_dt.year
    if (sample_dt.month, sample_dt.day) < (birth_dt.month, birth_dt.day):
        age -= 1
    age = max(0, age)

    house = (age % 12) + 1
    sign_idx = (asc_sign_idx + house - 1) % 12
    sign = SIGNS[sign_idx]
    lord = sign["ruler"]
    theme = HOUSE_THEMES[house]
    bday_note = f"（每年 {birth_dt.month:02d}.{birth_dt.day:02d} 生日起换限）"

    return {
        "age": age,
        "house": house,
        "house_name": theme["name"],
        "sign_cn": sign["cn"],
        "lord": lord,
        "lord_cn": PLANET_META[lord]["cn"],
        "keywords": theme["keywords"],
        "birthday_switch": f"{birth_dt.month:02d}-{birth_dt.day:02d}",
        "label": f"{age}周岁小限走【第{house}宫·{theme['name']}（{sign['cn']}）】，流年主星【{PLANET_META[lord]['cn']}】{bday_note}",
    }


def compute_year_transits(natal: dict, target_year: int, profection_lord: str = None) -> list[dict]:
    """
    向量化高频扫描目标年份（全年每 10 天一采样，共 37 个节点）外行星（木/土/天/海/冥）对本命重要点位的精确相位 (orb <= 2.2°)
    """
    natal_pts = {
        p: natal["planets"][p]["lon"]
        for p in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn")
        if p in natal["planets"]
    }
    natal_pts["ASC"] = natal["asc"]["lon"]
    natal_pts["MC"] = natal["mc"]["lon"]

    # 记录每对 (transit_p, natal_p, aspect) 在当年最紧的容许度与月份
    best_hits = {}
    series = compute_year_planet_series_utc(target_year, bodies=TRANSIT_PLANETS, step_days=10)
    for sample_dt, t_lons in series:
        m = sample_dt.month
        for tp, tdata in t_lons.items():
            for np_name, nlon in natal_pts.items():
                diff = _ang_diff(tdata["lon"], nlon)
                for asp in MAJOR_ASPECTS:
                    orb = abs(diff - asp["angle"])
                    if orb <= 2.2:
                        key = (tp, np_name, asp["name"])
                        if key not in best_hits or orb < best_hits[key]["orb"]:
                            is_lord = (np_name == profection_lord)
                            best_hits[key] = {
                                "transit": tp,
                                "transit_cn": PLANET_META[tp]["cn"],
                                "natal": np_name,
                                "natal_cn": PLANET_META[np_name]["cn"],
                                "aspect": asp["name"],
                                "aspect_cn": asp["cn"],
                                "symbol": asp["symbol"],
                                "nature": asp["nature"],
                                "orb": round(orb, 2),
                                "peak_month": m,
                                "hits_profection_lord": is_lord,
                                "label": f"行运{PLANET_META[tp]['cn']}{asp['symbol']}本命{PLANET_META[np_name]['cn']}（{asp['cn']}，{m}月前后最紧 {orb:.1f}°）"
                                         + (" ★引动流年主星" if is_lord else ""),
                            }
                        break

    hits = list(best_hits.values())
    # 重要度排序：引动流年主星 > 土木硬相位/合相或触及日月四轴 > 容许度最紧
    def _rank_key(x: dict):
        is_heavy = (
            (x["transit"] in ("Saturn", "Jupiter") and x["nature"] in ("hard", "major"))
            or x["natal"] in ("Sun", "Moon", "ASC", "MC")
        )
        return (not x["hits_profection_lord"], not is_heavy, x["orb"])

    hits.sort(key=_rank_key)
    return hits


def evaluate_astro_year(natal: dict, birth_dt: datetime, target_year: int) -> dict:
    """
    综合评估某年的西方占星运势（法达 + 小限 + 外行星行运）
    返回 0-10 分、评级（大吉/偏吉/平稳/波折/大凶）与核心信号
    """
    is_day = natal["is_day_chart"]
    asc_idx = natal["asc"]["sign_idx"]
    dignities = natal.get("dignities", {})

    # 以该年 7 月 1 日为年中锚点
    mid_dt = datetime(target_year, 7, 1)
    firdaria = compute_firdaria(birth_dt, is_day, mid_dt)
    profection = compute_annual_profection(birth_dt, asc_idx, target_year, sample_month=7)
    transits = compute_year_transits(natal, target_year, profection_lord=profection["lord"])

    score = 5.5
    signals = []

    # 1. 法达主限/副限星在原局的尊贵度与昼夜吉凶
    main_p = firdaria["main_planet"]
    sub_p = firdaria["sub_planet"]
    if main_p in dignities:
        d_sc = dignities[main_p]["total_score"]
        score += max(-1.2, min(1.2, d_sc * 0.12))
    if main_p == ("Jupiter" if is_day else "Venus"):
        score += 0.8
        signals.append(f"法达主限行第一大吉星【{PLANET_META[main_p]['cn']}】")
    elif main_p == ("Mars" if is_day else "Saturn"):
        score -= 0.7
        signals.append(f"法达主限行失时凶星【{PLANET_META[main_p]['cn']}】，需防压力与突发损耗")

    if sub_p in dignities and sub_p != main_p:
        score += max(-0.6, min(0.6, dignities[sub_p]["total_score"] * 0.06))

    # 2. 年小限宫位与流年主星状态
    p_house = profection["house"]
    p_lord = profection["lord"]
    if p_house in (2, 10, 11):
        score += 0.6
        signals.append(f"小限入{p_house}宫（{profection['house_name']}），聚焦事业与财富收获")
    elif p_house in (6, 8, 12):
        score -= 0.7
        signals.append(f"小限入{p_house}宫（{profection['house_name']}），易有暗耗、债务/健康或情绪清理")
    elif p_house in (1, 7):
        signals.append(f"小限入{p_house}宫（{profection['house_name']}），人生赛道/亲密关系关键变动年")

    if p_lord in dignities:
        l_sc = dignities[p_lord]["total_score"]
        score += max(-0.8, min(0.8, l_sc * 0.08))

    # 3. 外行星行运扳机加减分
    for h in transits[:8]:
        tp = h["transit"]
        nat = h["nature"]
        mult = 1.35 if h["hits_profection_lord"] else 1.0
        if tp == "Jupiter":
            if nat in ("soft", "major"):
                score += 0.85 * mult
            else:
                score += 0.15 * mult
        elif tp == "Saturn":
            if nat in ("hard", "major"):
                score -= 0.95 * mult
            else:
                score += 0.45 * mult
        elif tp in ("Uranus", "Pluto"):
            if nat in ("hard", "major"):
                score -= 0.75 * mult
            else:
                score += 0.35 * mult
        elif tp == "Neptune":
            if nat in ("hard", "major"):
                score -= 0.45 * mult

    score = round(max(1.0, min(9.8, score)), 2)
    if score >= 7.2:
        rating = "大吉"
    elif score >= 6.0:
        rating = "偏吉"
    elif score >= 4.8:
        rating = "平稳"
    elif score >= 3.6:
        rating = "波折"
    else:
        rating = "大凶"

    # 4. v5.1 财婚分离：独立提取婚恋/关系专项警报（去重精简，避免重复括号模板）
    love_alerts = []
    if p_house == 7:
        love_alerts.append("夫妻宫主运年：伴侣关系与深度合作易迎关键转折")
    seen_alert_keys = set()
    for h in transits:
        if (
            h["natal"] in ("Venus", "Moon", "ASC")
            and h["transit"] in ("Saturn", "Uranus", "Pluto", "Neptune")
            and h["nature"] in ("hard", "major")
            and h["orb"] <= 1.2
        ):
            key = (h["peak_month"], h["transit"], h["natal"])
            if key in seen_alert_keys:
                continue
            seen_alert_keys.add(key)
            love_alerts.append(f"婚恋高压扳机（{h['peak_month']}月前后）：{h['label']}")

    return {
        "year": target_year,
        "age": profection["age"],
        "score": score,
        "rating": rating,
        "firdaria": firdaria,
        "profection": profection,
        "transits": transits[:6],
        "signals": signals,
        "love_alerts": love_alerts[:4],
    }
