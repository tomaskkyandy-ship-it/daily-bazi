# -*- coding: utf-8 -*-
"""
古典尊贵打分 & 昼夜盘(Sect) & 四元素三模式配比模块
理论依据：
- William Lilly《基督教占星学》(1647): 先天尊贵(+5/+4/+3/+2/+1, -5/-4/-5)、后天宫位力量、互容接纳、太阳灼伤/核中
- Chris Brennan《希腊占星学》: 昼夜盘(Sect)与吉凶阵营
- Stephen Arroyo《占星、心理学与四元素》: 四元素与三模式能量配比
"""

from .constants import (
    SIGNS,
    PLANET_META,
    CLASSICAL_PLANETS,
    TRIPLICITY_RULERS,
    EGYPTIAN_TERMS,
    CHALDEAN_ORDER,
)


def _ang_diff(lon1: float, lon2: float) -> float:
    d = abs(lon1 - lon2) % 360.0
    return min(d, 360.0 - d)


def get_term_ruler(sign_idx: int, deg_in_sign: float) -> str:
    for end_deg, ruler in EGYPTIAN_TERMS[sign_idx]:
        if deg_in_sign < end_deg:
            return ruler
    return EGYPTIAN_TERMS[sign_idx][-1][1]


def get_face_ruler(sign_idx: int, deg_in_sign: float) -> str:
    decan = min(2, int(deg_in_sign // 10))
    idx = (sign_idx * 3 + decan) % 7
    return CHALDEAN_ORDER[idx]


def _find_mutual_reception(planet: str, sign_idx: int, all_planets: dict | None) -> tuple[str | None, str]:
    """检测入庙互容或入旺互容：返回 (互容星英文名, 类型说明)"""
    if not all_planets or planet not in CLASSICAL_PLANETS:
        return None, ""
    my_sign = SIGNS[sign_idx]
    for other in CLASSICAL_PLANETS:
        if other == planet or other not in all_planets:
            continue
        other_sign = SIGNS[all_planets[other]["sign_idx"]]
        if my_sign["ruler"] == other and other_sign["ruler"] == planet:
            return other, "入庙互容"
        if my_sign["exaltation"] == other and other_sign["exaltation"] == planet:
            return other, "入旺互容"
        if (my_sign["ruler"] == other and other_sign["exaltation"] == planet) or (
            my_sign["exaltation"] == other and other_sign["ruler"] == planet
        ):
            return other, "庙旺互容"
    return None, ""


def format_total_dignity_status(total_score: int) -> str:
    """根据先天+后天综合得分输出匹配的强弱状态，避免出现‘-4分·偏强’的自相矛盾"""
    if total_score >= 6:
        return "极强(庙旺得势)"
    if total_score >= 2:
        return "偏强(得助有力)"
    if total_score >= -2:
        return "平和(吉凶互见)"
    return "受困(逆行/灼伤/失势)"


def evaluate_essential_dignity(
    planet: str,
    sign_idx: int,
    deg_in_sign: float,
    is_day_chart: bool,
    all_planets: dict = None,
) -> dict:
    """
    古典先天尊贵计分（多罗修斯三分 + 埃及界 + 迦勒底面 + Lilly 计分框架）：
    入庙 +5, 入旺 +4, 三分主/次/共主 +3/+2/+1, 界 +2, 面 +1; 入陷 -5, 入弱 -4, 游走(无先天尊贵且无互容) -5
    """
    if planet not in CLASSICAL_PLANETS:
        return {"score": 0, "tags": [], "status": "现代星体(不计古典尊贵)"}

    sign = SIGNS[sign_idx]
    score = 0
    tags = []
    positive_hit = False

    # 1. 入庙 (Domicile)
    if sign["ruler"] == planet:
        score += 5
        tags.append("入庙(+5)")
        positive_hit = True

    # 2. 入旺 (Exaltation)
    if sign["exaltation"] == planet:
        score += 4
        tags.append("入旺(+4)")
        positive_hit = True

    # 3. 多罗修斯三分主星 (Triplicity: 主星+3 / 次主+2 / 共主+1，严格保持阶梯且均免游走)
    day_r, night_r, part_r = TRIPLICITY_RULERS[sign["element"]]
    primary_trip = day_r if is_day_chart else night_r
    secondary_trip = night_r if is_day_chart else day_r
    if planet == primary_trip:
        score += 3
        tags.append("三分主星(+3)")
        positive_hit = True
    elif planet == secondary_trip:
        score += 2
        tags.append("三分次主(+2)")
        positive_hit = True
    elif planet == part_r:
        score += 1
        tags.append("三分共主(+1)")
        positive_hit = True

    # 4. 界主星 (Egyptian Term)
    if get_term_ruler(sign_idx, deg_in_sign) == planet:
        score += 2
        tags.append("入界(+2)")
        positive_hit = True

    # 5. 面主星 (Face/Decan)
    if get_face_ruler(sign_idx, deg_in_sign) == planet:
        score += 1
        tags.append("入面(+1)")
        positive_hit = True

    # 6. 入陷 (Detriment) & 入弱 (Fall)
    if sign["detriment"] == planet:
        score -= 5
        tags.append("入陷(-5)")
    if sign["fall"] == planet:
        score -= 4
        tags.append("入弱(-4)")

    # 7. 游走 (Peregrine — 若存在互容接纳，依 Lilly 规则免判游走)
    mr_host, _ = _find_mutual_reception(planet, sign_idx, all_planets)
    if not positive_hit and not mr_host:
        score -= 5
        tags.append("游走(-5)")

    if score >= 5:
        status = "极强(庙旺得地)"
    elif score >= 1:
        status = "偏强(先天有根)"
    elif score >= -3:
        status = "平和(中庸)"
    else:
        status = "偏弱(落陷/游走)"

    return {"score": score, "tags": tags, "status": status}


def evaluate_accidental_dignity(
    planet: str,
    p_data: dict,
    sun_lon: float,
    all_planets: dict,
) -> dict:
    """
    后天宫位力量(整宫制) + 逆行 + 太阳灼伤/核中(含庙旺战车 Chariot 豁免) + 互容接纳
    """
    if planet not in CLASSICAL_PLANETS:
        return {"score": 0, "tags": []}

    score = 0
    tags = []
    house = p_data["house_whole"]
    my_sign = SIGNS[p_data["sign_idx"]]
    in_chariot = (my_sign["ruler"] == planet) or (my_sign["exaltation"] == planet)

    # 1. 宫位力量 (始/续/果宫)
    if house in (1, 10):
        score += 5
        tags.append(f"落{house}宫始宫强位(+5)")
    elif house in (4, 7):
        score += 4
        tags.append(f"落{house}宫始宫(+4)")
    elif house in (2, 5, 11):
        score += 2
        tags.append(f"落{house}宫续宫(+2)")
    elif house == 8:
        score -= 2
        tags.append("落8宫暗宫(-2)")
    elif house == 9:
        score += 1
        tags.append("落9宫吉果宫(+1)")
    elif house in (6, 12):
        score -= 4
        tags.append(f"落{house}宫凶果宫(-4)")
    else:
        score -= 1
        tags.append(f"落{house}宫果宫(-1)")

    # 2. 逆行
    if p_data.get("retrograde") and planet not in ("Sun", "Moon"):
        score -= 5
        tags.append("逆行(-5)")

    # 3. 太阳焦伤 / 核中 (Cazimi <= 17', Combust <= 8.5°, Under Beams <= 17°；庙旺坐战车 Chariot 大幅减免灼伤)
    if planet != "Sun":
        diff_sun = _ang_diff(p_data["lon"], sun_lon)
        if diff_sun <= 0.2833:
            score += 5
            tags.append("日核Cazimi(+5)")
        elif diff_sun <= 8.5:
            if in_chariot:
                score -= 1
                tags.append("坐庙旺战车·减免灼伤(-1)")
            else:
                score -= 5
                tags.append("太阳灼伤(-5)")
        elif diff_sun <= 17.0:
            if in_chariot:
                tags.append("坐庙旺战车·免日光掩蔽(0)")
            else:
                score -= 2
                tags.append("日光掩蔽(-2)")

    # 4. 守护/入旺互容 (Mutual Reception)
    mr_host, mr_kind = _find_mutual_reception(planet, p_data["sign_idx"], all_planets)
    if mr_host:
        mr_pts = 5 if mr_kind == "入庙互容" else 4
        score += mr_pts
        tags.append(f"与{PLANET_META[mr_host]['cn']}{mr_kind}(+{mr_pts})")

    return {"score": score, "tags": tags}


def analyze_sect(is_day_chart: bool) -> dict:
    """Chris Brennan《希腊占星学》昼夜盘(Sect)分析"""
    if is_day_chart:
        return {
            "sect": "day",
            "label": "日生盘（太阳在地平线之上）",
            "benefic_of_sect": "Jupiter",
            "benefic_cn": "木星（日盘第一大吉星，最易直接带来贵人与财富扩张）",
            "malefic_of_sect": "Saturn",
            "malefic_cn": "土星（日盘得时凶星，虽带来压力与磨砺，但可控且能成就结构与权威）",
            "contrary_malefic": "Mars",
            "contrary_malefic_cn": "火星（日盘失时凶星，冲动、冲突与突发损耗的首要风险源）",
            "sect_team": ["Sun", "Jupiter", "Saturn"],
        }
    return {
        "sect": "night",
        "label": "夜生盘（太阳在地平线之下）",
        "benefic_of_sect": "Venus",
        "benefic_cn": "金星（夜盘第一大吉星，最易通过人缘、魅力、合作与审美生财）",
        "malefic_of_sect": "Mars",
        "malefic_cn": "火星（夜盘得时凶星，行动力与爆发力可控，敢拼敢赢）",
        "contrary_malefic": "Saturn",
        "contrary_malefic_cn": "土星（夜盘失时凶星，延误、压抑、冷战与长期沉重负担的首要风险源）",
        "sect_team": ["Moon", "Venus", "Mars"],
    }


def analyze_elements_modalities(planets: dict, asc_sign_idx: int, mc_sign_idx: int) -> dict:
    """
    Stephen Arroyo《占星、心理学与四元素》加权统计：
    Sun/Moon/ASC=3, Mercury/Venus/Mars/MC=2, Jupiter/Saturn=1.5, Outer=1
    """
    elements = {"火": 0.0, "土": 0.0, "风": 0.0, "水": 0.0}
    modalities = {"基本": 0.0, "固定": 0.0, "变动": 0.0}

    points = []
    for p_name, p_data in planets.items():
        w = PLANET_META.get(p_name, {}).get("weight", 0.0)
        if w > 0:
            points.append((p_data["sign_idx"], w))
    points.append((asc_sign_idx, 3.0))
    points.append((mc_sign_idx, 2.0))

    total = sum(w for _, w in points) or 1.0
    for s_idx, w in points:
        s = SIGNS[s_idx]
        elements[s["element"]] += w
        modalities[s["modality"]] += w

    el_pct = {k: round(v / total * 100, 1) for k, v in elements.items()}
    mod_pct = {k: round(v / total * 100, 1) for k, v in modalities.items()}

    dominant_el = max(el_pct, key=el_pct.get)
    lacking_els = [k for k, v in el_pct.items() if v < 12.0]
    dominant_mod = max(mod_pct, key=mod_pct.get)

    el_desc = {
        "火": "行动力强、直觉果断、自尊心强，遇事敢冲，但需防急躁与过度自信",
        "土": "务实稳重、看重结果与物质安全感，耐力极佳，但需防固执与过度焦虑",
        "风": "逻辑清晰、善于抽离思考与信息整合，社交灵活，但需防想多做少或情感疏离",
        "水": "共情深沉、直觉敏锐、重视情感连接与安全感，但需防情绪内耗与边界模糊",
    }

    return {
        "elements_pct": el_pct,
        "modalities_pct": mod_pct,
        "dominant_element": dominant_el,
        "lacking_elements": lacking_els,
        "dominant_modality": dominant_mod,
        "summary": f"主导元素【{dominant_el}（{el_pct[dominant_el]}%）】：{el_desc[dominant_el]}。"
                   + (f"偏弱元素【{'、'.join(lacking_els)}】，建议在决策与关系中有意识补足。" if lacking_els else "四元素分布相对均衡。"),
    }
