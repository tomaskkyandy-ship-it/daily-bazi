# -*- coding: utf-8 -*-
"""
相位与高阶相位格局识别模块
理论依据：Sue Tompkins《占星相位研究》(Aspects in Astrology)
- 识别五大主要相位：合(0°)、冲(180°)、刑(90°)、拱(120°)、六合(60°)
- 区分发光体容许度加成与外行星紧容许度
- 自动识别：大三角 (Grand Trine)、T三角 (T-Square)、大十字 (Grand Cross)、大风筝 (Kite)
"""

from itertools import combinations
from .constants import MAJOR_ASPECTS, PLANET_META, MODERN_PLANETS


def _ang_diff(lon1: float, lon2: float) -> float:
    d = abs(lon1 - lon2) % 360.0
    return min(d, 360.0 - d)


def _allowed_orb(p1: str, p2: str, base_orb: float) -> float:
    lum = {"Sun", "Moon"}
    angles = {"ASC", "MC"}
    outer = {"Uranus", "Neptune", "Pluto"}
    if p1 in angles or p2 in angles:
        return min(base_orb, 6.5 if (p1 in lum or p2 in lum) else 5.5)
    if p1 in outer and p2 in outer:
        return max(3.0, base_orb - 2.5)
    if p1 in lum or p2 in lum:
        return base_orb + (0.5 if (p1 in outer or p2 in outer) else 1.5)
    if p1 in outer or p2 in outer:
        return max(3.5, base_orb - 1.5)
    return base_orb


def compute_aspects(planets: dict, asc_lon: float, mc_lon: float) -> list[dict]:
    """计算十大行星 + ASC/MC 之间的五大主要相位"""
    pts = {p: planets[p]["lon"] for p in MODERN_PLANETS if p in planets}
    pts["ASC"] = asc_lon
    pts["MC"] = mc_lon

    names = list(pts.keys())
    aspects = []
    for p1, p2 in combinations(names, 2):
        # 跳过 ASC 与 MC 的天然相位以减少噪音
        if {p1, p2} == {"ASC", "MC"}:
            continue
        diff = _ang_diff(pts[p1], pts[p2])
        for asp in MAJOR_ASPECTS:
            orb = abs(diff - asp["angle"])
            max_orb = _allowed_orb(p1, p2, asp["base_orb"])
            if orb <= max_orb:
                aspects.append({
                    "p1": p1,
                    "p1_cn": PLANET_META[p1]["cn"],
                    "p2": p2,
                    "p2_cn": PLANET_META[p2]["cn"],
                    "aspect": asp["name"],
                    "aspect_cn": asp["cn"],
                    "symbol": asp["symbol"],
                    "nature": asp["nature"],
                    "angle": asp["angle"],
                    "orb": round(orb, 2),
                    "tightness": round(max(0.0, 1.0 - orb / max_orb), 2),
                    "label": f"{PLANET_META[p1]['cn']}{asp['symbol']}{PLANET_META[p2]['cn']}（{asp['cn']}，容许度 {orb:.1f}°）",
                })
                break

    aspects.sort(key=lambda x: x["orb"])
    return aspects


def detect_aspect_patterns(aspects: list[dict]) -> list[dict]:
    """检测高阶相位格局：大三角、T三角、大十字、大风筝"""
    # 只用十大行星检测格局，避免四轴混入造成过多伪格局
    planet_set = set(MODERN_PLANETS)
    adj = {}
    for a in aspects:
        if a["p1"] not in planet_set or a["p2"] not in planet_set:
            continue
        key = frozenset((a["p1"], a["p2"]))
        adj[key] = a["aspect"]

    nodes = sorted(planet_set)
    patterns = []

    # 1. 先枚举基础大三角与 T 三角候选，随后由高阶 4 星格局（大风筝、大十字）吸收去重
    grand_trines = []
    for a, b, c in combinations(nodes, 3):
        if (
            adj.get(frozenset((a, b))) == "Trine"
            and adj.get(frozenset((b, c))) == "Trine"
            and adj.get(frozenset((a, c))) == "Trine"
        ):
            grand_trines.append((a, b, c))

    t_squares = []
    for a, b, c in combinations(nodes, 3):
        pairs = [
            (a, b, c),  # a-b 冲，c 为顶点刑 a,b
            (a, c, b),
            (b, c, a),
        ]
        for x, y, apex in pairs:
            if (
                adj.get(frozenset((x, y))) == "Opposition"
                and adj.get(frozenset((x, apex))) == "Square"
                and adj.get(frozenset((y, apex))) == "Square"
            ):
                t_squares.append((x, y, apex))

    # 2. 大风筝 (Kite): 大三角 + 第4星冲其中1星且六合另2星（记录被吸收的大三角）
    covered_gt = set()
    for gt in grand_trines:
        for d in nodes:
            if d in gt:
                continue
            for i in range(3):
                opp_target = gt[i]
                others = [gt[j] for j in range(3) if j != i]
                if (
                    adj.get(frozenset((d, opp_target))) == "Opposition"
                    and adj.get(frozenset((d, others[0]))) == "Sextile"
                    and adj.get(frozenset((d, others[1]))) == "Sextile"
                ):
                    covered_gt.add(frozenset(gt))
                    patterns.append({
                        "type": "大风筝 (Kite)",
                        "planets": [PLANET_META[k]["cn"] for k in (*gt, d)],
                        "nature": "大吉",
                        "desc": f"在大三角基础上由【{PLANET_META[d]['cn']}】拉出对冲方向感：既有天赋顺流，又有落地目标，极易成就大事。",
                    })

    # 3. 大十字 (Grand Cross)（记录被吸收的 T 三角子集）
    covered_tsq = set()
    for quad in combinations(nodes, 4):
        opps = sum(1 for u, v in combinations(quad, 2) if adj.get(frozenset((u, v))) == "Opposition")
        sqrs = sum(1 for u, v in combinations(quad, 2) if adj.get(frozenset((u, v))) == "Square")
        if opps == 2 and sqrs == 4:
            for sub3 in combinations(quad, 3):
                covered_tsq.add(frozenset(sub3))
            patterns.append({
                "type": "大十字 (Grand Cross)",
                "planets": [PLANET_META[k]["cn"] for k in quad],
                "nature": "高压淬炼",
                "desc": f"{'、'.join(PLANET_META[k]['cn'] for k in quad)}构成大十字：人生课题密集、四面受力，但扛过去后格局与抗压能力远超常人。",
            })

    # 4. 追加未被大风筝吸收的独立大三角
    for a, b, c in grand_trines:
        if frozenset((a, b, c)) not in covered_gt:
            patterns.append({
                "type": "大三角 (Grand Trine)",
                "planets": [PLANET_META[x]["cn"] for x in (a, b, c)],
                "nature": "吉",
                "desc": f"{'、'.join(PLANET_META[x]['cn'] for x in (a, b, c))}构成大三角：天赋顺畅、自带护城河与贵人缓冲，但需防安逸懈怠。",
            })

    # 5. 追加未被大十字吸收的独立 T 三角
    for x, y, apex in t_squares:
        if frozenset((x, y, apex)) not in covered_tsq:
            patterns.append({
                "type": "T三角 (T-Square)",
                "planets": [PLANET_META[k]["cn"] for k in (x, y, apex)],
                "apex": PLANET_META[apex]["cn"],
                "nature": "挑战/驱动",
                "desc": f"{PLANET_META[x]['cn']}冲{PLANET_META[y]['cn']}，顶点落在【{PLANET_META[apex]['cn']}】：自带极强张力与成就驱动力，压力最终全由{PLANET_META[apex]['cn']}出口释放。",
            })

    return patterns
