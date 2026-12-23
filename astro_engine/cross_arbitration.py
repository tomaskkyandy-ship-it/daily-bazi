# -*- coding: utf-8 -*-
"""
东西方双核交叉仲裁引擎 (East-West Cross-Verification v1.0)
三大铁律：
1. 绝不取平均分：输出「四象限行动信号」
2. 分场景主次权重：现实财官(八字70%+占星30%) / 心理关系(占星60%+八字40%)
3. 保守风险一票否决制：任意一方大凶 -> 严禁借贷/担保/加杠杆
"""

_GOOD_RATINGS = {"大吉", "偏吉"}
_BAD_RATINGS = {"波折", "大凶"}


def _to_100(score_10: float) -> float:
    return round(max(0.0, min(100.0, score_10 * 10.0)), 1)


def arbitrate_year(bazi_year: dict, astro_year: dict) -> dict:
    """
    交叉仲裁某一年的八字与占星结果
    bazi_year: 含 year, rating, score (0-10)
    astro_year: evaluate_astro_year() 返回值，含 year, rating, score (0-10)
    """
    b_rat = bazi_year.get("rating", "平稳")
    a_rat = astro_year.get("rating", "平稳")
    b_sc = float(bazi_year.get("score", 5.5))
    a_sc = float(astro_year.get("score", 5.5))

    b_good = b_rat in _GOOD_RATINGS
    b_bad = b_rat in _BAD_RATINGS
    a_good = a_rat in _GOOD_RATINGS
    a_bad = a_rat in _BAD_RATINGS

    veto = (b_rat == "大凶") or (a_rat == "大凶")

    if b_bad and a_bad:
        quadrant = "🔴 双红灯·高危防守"
        code = "double_red"
        verdict = "东西方双核同时预警，严控现金流与边界，严禁借贷、担保、加杠杆或冲动大决策。"
    elif veto:
        quadrant = "🔴 单边大凶·一票否决"
        code = "single_veto"
        verdict = "虽另一侧有缓冲，但已触发单边大凶红线！依保守风控铁律：严禁借贷、担保、加杠杆或孤注一掷，先保本金与健康安全。"
    elif b_good and a_good:
        quadrant = "🟢 双绿灯·共振进攻"
        code = "double_green"
        verdict = "东西方双核同时看涨，置信度最高，适合主动推进核心目标、扩大成果。"
    elif b_bad and a_good:
        quadrant = "🟡 视角分歧·破而后立"
        code = "bazi_bad_astro_good"
        verdict = "八字见现实折腾/开销，但占星见贵人缓冲或终局解套：现实事务务必防损，但长远来看有转机或了结旧账的契机。"
    elif b_good and a_bad:
        quadrant = "🟠 视角分歧·事成心累"
        code = "bazi_good_astro_bad"
        verdict = "八字见现实财官机会，但占星提示心理承压或关系紧绷：赚钱办事可行，但务必守住健康作息与情绪底线。"
    elif b_bad or a_bad:
        side = "八字现实层" if b_bad else "占星心理与行运层"
        quadrant = "🟡 单边波折·稳守防漏"
        code = "single_caution"
        verdict = f"一侧平稳但{side}亮起波折预警，切忌掉以轻心：控制风险敞口，留足安全垫，重要协议落纸留痕。"
    elif b_good or a_good:
        side = "八字现实财官" if b_good else "占星贵人与心境"
        quadrant = "🟢 单核顺风·借势推进"
        code = "single_good"
        verdict = f"{side}向好、另一侧平稳托底，属温和上升期，适合围绕优势领域稳步发力。"
    else:
        quadrant = "⚪ 温和过渡·稳中求进"
        code = "neutral"
        verdict = "东西方信号整体平稳，按部就班积累筹码、修炼内功即可。"

    wealth_career_score = round(b_sc * 0.70 + a_sc * 0.30, 2)
    emotion_relation_score = round(b_sc * 0.40 + a_sc * 0.60, 2)

    return {
        "year": astro_year["year"],
        "age": astro_year["age"],
        "bazi_rating": b_rat,
        "bazi_score": round(b_sc, 2),
        "astro_rating": a_rat,
        "astro_score": round(a_sc, 2),
        "quadrant": quadrant,
        "code": code,
        "conservative_veto": veto,
        "wealth_career_score": wealth_career_score,
        "emotion_relation_score": emotion_relation_score,
        "verdict": verdict,
        "astro_summary": f"{astro_year['firdaria']['main_cn']}大运 · 小限{astro_year['profection']['house']}宫({astro_year['profection']['house_name']})",
    }


def arbitrate_synastry(bazi_synastry: dict, astro_synastry: dict) -> dict:
    """
    双人合婚东西方双核交叉仲裁：
    - 现实婚姻/财官格局稳定度：八字 60% + 占星 40%
    - 情感共鸣与相处舒适度：占星 60% + 八字 40%
    """
    b_sc = float(bazi_synastry.get("overall_score", 60.0))
    a_sc = float(astro_synastry.get("overall_score", 60.0))
    a_conflict = float(astro_synastry.get("dimensions", {}).get("冲突风险", 30.0))

    b_good = b_sc >= 70.0
    b_bad = b_sc < 58.0
    a_good = a_sc >= 70.0
    a_bad = a_sc < 58.0

    reality_score = round(b_sc * 0.60 + a_sc * 0.40, 1)
    comfort_score = round(b_sc * 0.40 + a_sc * 0.60, 1)
    combined = round(b_sc * 0.55 + a_sc * 0.45, 1)

    if b_good and a_good:
        badge = "🟢 东西方双核高契合"
        verdict = "八字喜用/财官与占星情感/相处双双过关，属于既旺现实又处得舒服的优质缘分。"
    elif b_bad and a_bad:
        badge = "🔴 东西方双核高风险"
        verdict = "八字现实格局与占星相处模式双双亮红灯，强行捆绑极易两败俱伤，建议极度谨慎。"
    elif b_good and a_bad:
        badge = "🟠 现实互补·相处高摩擦"
        verdict = "八字现实条件互补，但占星比较盘亮红灯（性格或沟通冲突明显），若无成熟边界意识极易陷入内耗。"
    elif a_good and b_bad:
        badge = "🟡 情感投契·现实防消耗"
        verdict = "占星吸引力强、聊得投机，但八字现实婚宫/喜忌亮红灯，恋爱虽甜，谈婚论嫁与财务重度绑定务必审慎。"
    elif b_bad or a_bad:
        side = "八字现实格局" if b_bad else "占星日常相处"
        badge = "🟠 单核红灯·需设边界"
        verdict = f"一侧尚属平稳，但{side}偏弱存在明显摩擦雷区，不宜盲目乐观，须拉长考察期并立清相处与财务规则。"
    elif b_good and not a_good:
        badge = "🟢 现实旺财·磨合向好"
        verdict = "八字层面彼此帮扶、适合共同过日子/合伙，占星相处中规中矩，建立清晰沟通节奏即可长久稳固。"
    elif a_good and not b_good:
        badge = "🟢 情感舒适·稳步经营"
        verdict = "占星层面情绪共鸣与默契佳，八字现实层面平稳无大冲克，共同做好现实财务规划即可顺遂同行。"
    else:
        badge = "⚪ 中等可经营"
        verdict = "东西方均处于中等区间，无明显硬伤但也非天然躺赢，靠双方成熟沟通与共同目标经营。"

    if a_conflict >= 68:
        verdict += f"（⚠️ 占星冲突风险偏高 {a_conflict} 分，遇分歧切忌冷战或翻旧账。）"

    return {
        "combined_score": combined,
        "reality_score": reality_score,
        "comfort_score": comfort_score,
        "bazi_score": round(b_sc, 1),
        "astro_score": round(a_sc, 1),
        "badge": badge,
        "verdict": verdict,
    }
