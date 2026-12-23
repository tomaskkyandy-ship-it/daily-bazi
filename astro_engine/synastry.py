# -*- coding: utf-8 -*-
"""
西方占星双人比较盘 (Synastry) 引擎
理论依据：Penny Thornton《占星合盘》(Synastry) & Robert Hand《关系占星》
输出：
- 双方跨盘主要相位（日月水金火木土 + 上升）
- 五维关系雷达：情感共鸣、吸引力、沟通顺畅、长久稳定、冲突风险
- 综合占星合盘评分 (0-100) 与核心亮点/雷区
"""

from .constants import PLANET_META, MAJOR_ASPECTS

SYNASTRY_POINTS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "ASC"]


def _ang_diff(lon1: float, lon2: float) -> float:
    d = abs(lon1 - lon2) % 360.0
    return min(d, 360.0 - d)


def _get_point_lon(chart_dict: dict, pt: str) -> float:
    if pt == "ASC":
        return chart_dict["asc"]["lon"]
    return chart_dict["planets"][pt]["lon"]


def compute_astro_synastry(chart_a_dict: dict, chart_b_dict: dict, name_a: str = "男方", name_b: str = "女方") -> dict:
    """计算双人占星比较盘 (Synastry)"""
    hits = []
    dims = {
        "emotional": 62.0,     # 情感共鸣 (日/月/金)
        "attraction": 60.0,    # 吸引力与火花 (金/火/上升)
        "communication": 64.0, # 沟通顺畅 (水星/太阳/月亮)
        "stability": 60.0,     # 长久稳定 (土星/木星/太阳)
        "conflict": 25.0,      # 冲突摩擦风险 (越低越好，0-100)
    }

    for pa in SYNASTRY_POINTS:
        lon_a = _get_point_lon(chart_a_dict, pa)
        for pb in SYNASTRY_POINTS:
            lon_b = _get_point_lon(chart_b_dict, pb)
            diff = _ang_diff(lon_a, lon_b)
            for asp in MAJOR_ASPECTS:
                max_orb = 6.0 if (pa in ("Sun", "Moon") or pb in ("Sun", "Moon")) else 4.5
                if asp["name"] == "Sextile":
                    max_orb = min(max_orb, 4.0)
                orb = abs(diff - asp["angle"])
                if orb <= max_orb:
                    tight = 1.0 - orb / max_orb
                    pair = {pa, pb}
                    nat = asp["nature"]
                    has_malefic = bool(pair & {"Mars", "Saturn"})
                    is_malefic_conj = (nat == "major" and has_malefic and pair != {"Venus", "Mars"})
                    # 同代人木星/土星相互相位适度降权，防止同年出生凭空虚增高分
                    gen_scale = 0.30 if pair <= {"Jupiter", "Saturn"} else 1.0
                    weight = (0.6 + 0.4 * tight) * gen_scale

                    # 1. 情感共鸣 (日/月/金 + 日月合拱上升)
                    if pair <= {"Sun", "Moon", "Venus"}:
                        if nat in ("soft", "major"):
                            dims["emotional"] += 9.5 * weight
                        else:
                            dims["emotional"] -= 6.5 * weight
                            dims["conflict"] += 8.5 * weight
                    elif pair in ({"Sun", "ASC"}, {"Moon", "ASC"}):
                        if nat in ("soft", "major"):
                            dims["emotional"] += 8.5 * weight
                            dims["attraction"] += 5.5 * weight
                            dims["stability"] += 5.0 * weight
                        else:
                            dims["emotional"] -= 4.5 * weight
                            dims["conflict"] += 6.5 * weight

                    # 2. 吸引力与火花 (金/火/日/月/上升)
                    if pair in ({"Venus", "Mars"}, {"Venus", "ASC"}, {"Mars", "ASC"}, {"Sun", "Mars"}):
                        if nat == "soft" or (nat == "major" and pair in ({"Venus", "Mars"}, {"Venus", "ASC"})):
                            dims["attraction"] += 11.0 * weight
                        elif nat == "major":
                            dims["attraction"] += 6.5 * weight
                            dims["conflict"] += 6.5 * weight
                        else:
                            dims["attraction"] += 3.5 * weight
                            dims["conflict"] += 9.5 * weight
                    elif pair == {"Moon", "Mars"}:
                        if nat == "soft":
                            dims["attraction"] += 7.5 * weight
                            dims["emotional"] += 4.5 * weight
                        else:
                            dims["emotional"] -= 5.0 * weight
                            dims["conflict"] += 10.5 * weight

                    # 3. 沟通顺畅 (水星 — 区分水火/水土凶合相)
                    if "Mercury" in pair:
                        if nat == "soft" or (nat == "major" and not has_malefic):
                            dims["communication"] += 8.5 * weight
                        elif nat == "major" and has_malefic:
                            dims["communication"] -= 4.5 * weight
                            dims["conflict"] += 6.5 * weight
                        else:
                            dims["communication"] -= 7.0 * weight
                            dims["conflict"] += 7.5 * weight

                    # 4. 木星增益
                    if "Jupiter" in pair:
                        if nat == "soft" or (nat == "major" and not has_malefic):
                            dims["stability"] += 7.5 * weight
                            dims["emotional"] += 4.0 * weight
                        elif nat == "major":
                            dims["stability"] += 3.5 * weight
                        else:
                            dims["stability"] += 1.5 * weight

                    # 5. 土星承诺 vs 压抑
                    if "Saturn" in pair:
                        if nat == "soft":
                            dims["stability"] += 9.5 * weight
                        elif nat == "major":
                            dims["stability"] += 4.0 * weight
                            dims["emotional"] -= 3.0 * weight
                            dims["conflict"] += 7.0 * weight
                        else:
                            dims["stability"] -= 5.5 * weight
                            dims["conflict"] += 11.0 * weight

                    # 6. 火火碰撞
                    if pair == {"Mars", "Mars"}:
                        if nat == "soft":
                            dims["attraction"] += 5.0 * weight
                        else:
                            dims["conflict"] += 10.5 * weight

                    # 生成可读标签（区分纯吉合相与凶星高压合相）
                    eff_nature = "tense_conj" if is_malefic_conj else nat
                    is_key = (
                        pair in ({"Sun", "Moon"}, {"Venus", "Mars"}, {"Moon", "Moon"}, {"Venus", "Venus"}, {"Sun", "ASC"}, {"Moon", "ASC"})
                        or ("Saturn" in pair and bool(pair & {"Sun", "Moon", "Venus"}))
                        or ("Jupiter" in pair and bool(pair & {"Sun", "Moon", "Venus"}))
                    )
                    hits.append({
                        "pa": pa,
                        "pb": pb,
                        "aspect": asp["name"],
                        "aspect_cn": asp["cn"],
                        "symbol": asp["symbol"],
                        "nature": eff_nature,
                        "orb": round(orb, 2),
                        "is_key": is_key,
                        "label": f"{name_a}{PLANET_META[pa]['cn']}{asp['symbol']}{name_b}{PLANET_META[pb]['cn']}（{asp['cn']}，{orb:.1f}°）",
                    })
                    break

    # 归一化到 [15, 96]
    for k in dims:
        dims[k] = round(max(15.0, min(96.0, dims[k])), 1)

    overall = (
        dims["emotional"] * 0.30
        + dims["attraction"] * 0.20
        + dims["communication"] * 0.20
        + dims["stability"] * 0.25
        + (100.0 - dims["conflict"]) * 0.05
    )
    # 若冲突风险极高，适度扣减总分
    if dims["conflict"] >= 65:
        overall -= (dims["conflict"] - 65) * 0.35
    overall = round(max(20.0, min(96.0, overall)), 1)

    if overall >= 80:
        level = "星盘高契合（灵魂共振型）"
    elif overall >= 68:
        level = "星盘中上契合（互补可经营）"
    elif overall >= 56:
        level = "星盘中等（有甜有磨，需边界沟通）"
    else:
        level = "星盘摩擦偏大（情感与节奏易错位）"

    hits.sort(key=lambda x: (not x["is_key"], x["orb"]))
    highlights = [h["label"] for h in hits if h["nature"] in ("soft", "major")][:5]
    cautions = [h["label"] for h in hits if h["nature"] in ("hard", "tense_conj")][:5]

    return {
        "overall_score": overall,
        "level": level,
        "dimensions": {
            "情感共鸣": dims["emotional"],
            "吸引力火花": dims["attraction"],
            "沟通顺畅": dims["communication"],
            "长久稳定": dims["stability"],
            "冲突风险": dims["conflict"],
        },
        "highlights": highlights,
        "cautions": cautions,
        "total_aspects": len(hits),
        "top_aspects": hits[:12],
    }
