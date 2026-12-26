# -*- coding: utf-8 -*-
"""
中医五运六气健康历算引擎 (《黄帝内经·素问》运气七篇大论)
- 纯六十甲子历算公式，100% 确定性
- 先天出生年体质底色 × 目标流年气候 × 六步主客气加临 × 命主八字五行偏颇
"""

from datetime import date
try:
    from bazi_engine.core.constants import TIAN_GAN, DI_ZHI
except ImportError:
    TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
    DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

GAN_WUYUN = {
    "甲": ("土", "太过", "脾胃湿重，防腹胀、浮肿、思虑困倦"),
    "己": ("土", "不及", "脾气偏虚，防消化不良、食欲不振、乏力"),
    "乙": ("金", "不及", "肺气偏弱，防咽干咳喘、皮肤敏感、鼻炎"),
    "庚": ("金", "太过", "肺与大肠燥盛，防咽痛便秘、筋骨酸紧"),
    "丙": ("水", "太过", "寒水偏盛，防肾虚畏寒、腰膝冷痛、水肿"),
    "辛": ("水", "不及", "水亏火旺，防虚火上炎、口燥、腰酸耳鸣"),
    "丁": ("木", "不及", "肝气偏弱或郁滞，防胁痛眼涩、情绪憋闷、抽筋"),
    "壬": ("木", "太过", "肝木偏旺，防肝火头晕、血压波动、急躁失眠"),
    "戊": ("火", "太过", "心火偏亢，防心悸烦躁、口腔溃疡、睡眠浅"),
    "癸": ("火", "不及", "心阳偏弱，防手脚冰凉、胸闷气短、倦怠"),
}

LIUQI_ORDER = ["厥阴风木", "少阴君火", "太阴湿土", "少阳相火", "阳明燥金", "太阳寒水"]
LIUQI_ELEM = {
    "厥阴风木": "木",
    "少阴君火": "火",
    "太阴湿土": "土",
    "少阳相火": "火",
    "阳明燥金": "金",
    "太阳寒水": "水",
}

ZHI_SITIAN_IDX = {
    "子": 1, "午": 1,  # 少阴君火
    "丑": 2, "未": 2,  # 太阴湿土
    "寅": 3, "申": 3,  # 少阳相火
    "卯": 4, "酉": 4,  # 阳明燥金
    "辰": 5, "戌": 5,  # 太阳寒水
    "巳": 0, "亥": 0,  # 厥阴风木
}

MAIN_SIX_STEPS = [
    {"step": 1, "name": "初之气", "period": "1月下旬–3月下旬（大寒~春分）", "main_qi": "厥阴风木", "start_mmdd": "01-20", "end_mmdd": "03-20"},
    {"step": 2, "name": "二之气", "period": "3月下旬–5月下旬（春分~小满）", "main_qi": "少阴君火", "start_mmdd": "03-21", "end_mmdd": "05-20"},
    {"step": 3, "name": "三之气", "period": "5月下旬–7月下旬（小满~大暑）", "main_qi": "少阳相火", "start_mmdd": "05-21", "end_mmdd": "07-22"},
    {"step": 4, "name": "四之气", "period": "7月下旬–9月下旬（大暑~秋分）", "main_qi": "太阴湿土", "start_mmdd": "07-23", "end_mmdd": "09-22"},
    {"step": 5, "name": "五之气", "period": "9月下旬–11月下旬（秋分~小雪）", "main_qi": "阳明燥金", "start_mmdd": "09-23", "end_mmdd": "11-21"},
    {"step": 6, "name": "终之气", "period": "11月下旬–次年1月（小雪~大寒）", "main_qi": "太阳寒水", "start_mmdd": "11-22", "end_mmdd": "01-19"},
]

QI_ADVICE = {
    "厥阴风木": ("肝胆与筋目", "春季风动防情绪急躁、血压波动与眼疲劳，多做舒展运动、少熬夜"),
    "少阴君火": ("心脏与睡眠", "防心火偏旺、多梦失眠或口腔上火，忌暴怒与重油辣"),
    "少阳相火": ("三焦与皮肤", "防暑热攻心、皮肤湿疹或头痛烦躁，注意降温补水"),
    "太阴湿土": ("脾胃与代谢", "防湿热困脾、胃胀腹泻与体重增加，忌生冷甜腻、宜健脾除湿"),
    "阳明燥金": ("肺系与咽喉", "防秋燥伤肺、干咳咽痛与皮肤干燥，宜润肺滋阴、早睡养阴"),
    "太阳寒水": ("肾系与腰膝", "防寒湿伤阳、腰背膝盖酸冷及心脑血管收缩，重保暖、适度泡脚"),
}

WX_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def year_to_ganzhi(year: int) -> tuple[str, str]:
    """公历年转年柱干支 (如 1984 -> 甲子, 2027 -> 丁未)"""
    g = TIAN_GAN[(year - 4) % 10]
    z = DI_ZHI[(year - 4) % 12]
    return g, z


def _year_luck_profile(year: int) -> dict:
    g, z = year_to_ganzhi(year)
    yun_elem, yun_state, yun_note = GAN_WUYUN[g]
    s_idx = ZHI_SITIAN_IDX[z]
    z_idx = (s_idx + 3) % 6
    return {
        "year": year,
        "gan_zhi": f"{g}{z}",
        "yun": f"{yun_elem}运{yun_state}",
        "yun_elem": yun_elem,
        "yun_state": yun_state,
        "yun_note": yun_note,
        "sitian": LIUQI_ORDER[s_idx],
        "zaiquan": LIUQI_ORDER[z_idx],
        "sitian_idx": s_idx,
    }


def _current_step_num(ref_date: date) -> int:
    mmdd = ref_date.strftime("%m-%d")
    for s in MAIN_SIX_STEPS[:5]:
        if s["start_mmdd"] <= mmdd <= s["end_mmdd"]:
            return s["step"]
    return 6


def analyze_wuyun_liuqi(
    birth_year: int,
    target_year: int,
    unfav_elements: list[str] | None = None,
    ref_date: date | None = None,
) -> dict:
    """分析先天出生年 × 目标流年六步主客气健康雷达"""
    natal = _year_luck_profile(birth_year)
    flow = _year_luck_profile(target_year)
    unfav = set(unfav_elements or [])
    cur_step = _current_step_num(ref_date or date.today())

    s_idx = flow["sitian_idx"]
    # 客气加临索引偏移: 三之气=s_idx -> offset = (step - 3)
    steps_out = []
    warn_steps = []
    for s in MAIN_SIX_STEPS:
        guest_idx = (s_idx + (s["step"] - 3)) % 6
        guest_qi = LIUQI_ORDER[guest_idx]
        main_qi = s["main_qi"]
        m_elem = LIUQI_ELEM[main_qi]
        g_elem = LIUQI_ELEM[guest_qi]

        level = "good"
        reason = "主客气平和，按节气常规作息即可"
        if WX_KE[g_elem] == m_elem:
            level = "warn"
            reason = f"客气（{guest_qi}）克主气（{main_qi}），气候反常易诱发不适"
        elif g_elem in unfav and g_elem == m_elem:
            level = "warn"
            reason = f"主客同气（{guest_qi}）且叠加命局忌神【{g_elem}】，务必防过劳"
        elif g_elem in unfav:
            level = "info"
            reason = f"客气【{guest_qi}】引动命局偏颇五行【{g_elem}】，注意饮食与作息"
        elif m_elem == g_elem:
            level = "info"
            reason = f"主客同气（{guest_qi}），当令气候特征极强，顺应调养"

        organ, tip = QI_ADVICE[guest_qi]
        if level == "warn":
            warn_steps.append(f"{s['name']}({s['period'][:9]})")

        steps_out.append({
            "step": s["step"],
            "name": s["name"],
            "period": s["period"],
            "is_current": (s["step"] == cur_step and target_year == (ref_date or date.today()).year),
            "main_qi": main_qi,
            "guest_qi": guest_qi,
            "level": level,
            "organ": organ,
            "reason": reason,
            "tip": tip,
        })

    summary = (
        f"先天【{natal['gan_zhi']}年】体质底色为「{natal['yun']}·{natal['sitian']}司天」（{natal['yun_note']}）。"
        f"{target_year}【{flow['gan_zhi']}年】大气候为「{flow['yun']}·{flow['sitian']}司天·{flow['zaiquan']}在泉」。"
    )
    if warn_steps:
        summary += f" 全年重点体检与防病时段：{'、'.join(warn_steps)}。"

    return {
        "birth_year": birth_year,
        "target_year": target_year,
        "natal": natal,
        "flow": flow,
        "summary": summary,
        "warn_steps": warn_steps,
        "steps": steps_out,
    }
