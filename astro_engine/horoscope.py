# -*- coding: utf-8 -*-
"""
西方占星全周期运势引擎 (每日 / 每周 / 每月 / 每年)
- 基于 NASA JPL DE421 高精度星历 (via ephemeris.py)
- 支持双模式:
  1. 个人本命定制模式 (natal != None): 结合本命太阳/月亮/上升/金火木土与真实行运交角
  2. 大众 12 星座速查模式 (natal == None, zodiac_sign_idx 0..11): 太阳整宫制 + 真实天象行运
"""

from datetime import date, datetime, timedelta
import calendar

from .constants import SIGNS, PLANET_META, MAJOR_ASPECTS
from .ephemeris import (
    compute_planet_longitudes_utc,
    format_sign_deg,
    _house_of_lon_whole,
    _house_of_lon_placidus,
)
from .predictive import evaluate_astro_year

HOUSE_TOPICS = {
    1:  ("命宫", "自我状态、行动力、形象气场"),
    2:  ("财帛宫", "正财收入、现金流、消费决策"),
    3:  ("兄弟宫", "沟通表达、文案合同、短途出行"),
    4:  ("田宅宫", "居家环境、家人关系、内心安全感"),
    5:  ("子女宫", "恋爱桃花、创意灵感、投机娱乐"),
    6:  ("奴仆宫", "日常工作、细节执行、作息健康"),
    7:  ("夫妻宫", "伴侣关系、深度合作、签约谈判"),
    8:  ("疾厄宫", "偏财投资、债务税务、深层情绪"),
    9:  ("迁移宫", "远行出差、学习进修、宏观视野"),
    10: ("官禄宫", "事业突破、权威认可、公众名声"),
    11: ("福德宫", "社交人脉、团队协作、长期愿景"),
    12: ("玄秘宫", "独处沉淀、幕后筹备、潜意识清理"),
}

SIGN_LUCKY_STYLE = {
    "火": {"colors": "正红、琥珀橙、暖金色", "numbers": "1、3、9"},
    "土": {"colors": "大地棕、墨绿、米白", "numbers": "2、5、8"},
    "风": {"colors": "天青蓝、银灰、浅紫", "numbers": "4、6、7"},
    "水": {"colors": "深海蓝、珍珠白、玄黑", "numbers": "1、6、9"},
}

SIGN_YEARLY_THEMES = {
    0: "白羊座年度主线：主动破局、强化个人品牌与果断执行，忌冲动硬碰硬。",
    1: "金牛座年度主线：稳固现金流与长期资产护城河，重质不重量。",
    2: "双子座年度主线：信息变现、跨界沟通与人脉串联，忌分心多线作战。",
    3: "巨蟹座年度主线：筑牢家庭与内心秩序，借熟人圈与安全感资产沉淀发力。",
    4: "狮子座年度主线：舞台曝光、领导力兑现与创作输出，注意控制面子消费。",
    5: "处女座年度主线：流程优化、健康管理与专业精进，细节决定成败。",
    6: "天秤座年度主线：合作共赢、伴侣关系平衡与审美变现，忌优柔寡断。",
    7: "天蝎座年度主线：深度整合资源、看透人性边界与长线蛰伏跃升。",
    8: "射手座年度主线：拓宽视野、远行学习与贵人提携，忌承诺过度。",
    9: "摩羯座年度主线：架构搭建、长期主义爬坡与抗压掌权，稳扎稳打。",
    10: "水瓶座年度主线：科技赋能、圈层破圈与独立思考，忌情绪疏离。",
    11: "双鱼座年度主线：直觉灵感、疗愈沉淀与边界守护，忌盲目心软。",
}

SIGN_BODY_FOCUS = {
    "白羊座": "头部、眼部与睡眠质量，忌熬夜上火",
    "金牛座": "咽喉、颈肩与甲状腺，少吃辛辣冰饮",
    "双子座": "呼吸道、支气管与神经放松",
    "巨蟹座": "肠胃消化与情绪波动，宜温热饮食",
    "狮子座": "心脏血压与胸背肌肉，忌过度亢奋",
    "处女座": "肠道吸收与作息规律，少思虑过劳",
    "天秤座": "腰椎、肾脏与水盐代谢，多喝温水",
    "天蝎座": "泌尿生殖与深层精力恢复，忌憋闷",
    "射手座": "肝胆代谢与大腿筋骨，适合户外拉伸",
    "摩羯座": "膝盖关节、牙齿与颈椎保暖",
    "水瓶座": "小腿循环、神经系统与用眼疲劳",
    "双鱼座": "足部保暖、淋巴排毒与深睡节律",
}


def _translate_transit_plain(t: dict) -> dict:
    """将占星行运相位翻译成大白话与领域归类 (wealth / love / health)"""
    tp = t.get("transit", "")
    np = t.get("natal", "")
    nat = t.get("nature", "major")
    is_hard = nat in ("hard", "major")

    if tp == "Neptune" and np in ("Venus", "Moon", "ASC") and is_hard:
        return {"topic": "爱情/消费", "level": "warn", "text": "容易戴着滤镜看人或心软，防被画大饼、暧昧消耗及模糊转账"}
    if tp == "Saturn" and np in ("Venus", "Moon") and is_hard:
        return {"topic": "爱情/情绪", "level": "warn", "text": "情感容易觉得冷淡或有压力，沟通别硬碰硬，更别急着做分手/定情决定"}
    if tp == "Saturn" and np in ("Sun", "ASC", "MC") and is_hard:
        return {"topic": "健康/抗压", "level": "warn", "text": "外在压力与体力消耗增大，注意睡眠、血压与腰颈保养，少硬扛"}
    if tp in ("Uranus", "Pluto") and np in ("Sun", "Moon", "Venus", "ASC", "MC") and is_hard:
        return {"topic": "变动/人际", "level": "warn", "text": "节奏易遇突发调整或关系洗牌，遇事留足现金与退路，忌情绪化拍板"}
    if tp == "Jupiter" and nat in ("soft", "major"):
        return {"topic": "财运/贵人", "level": "good", "text": "贵人运与赚钱机会放大，适合谈合作、拓渠道或推进正财项目"}
    if tp == "Venus" and nat in ("soft", "major"):
        return {"topic": "爱情/偏财", "level": "good", "text": "人缘桃花与偏财运升温，适合约会、社交破冰或谈轻松合作"}
    if tp == "Sun" and nat in ("soft", "major"):
        return {"topic": "事业/表现", "level": "good", "text": "个人状态与曝光度走高，适合汇报、拍板推进核心事务"}
    if tp == "Mars" and is_hard:
        return {"topic": "健康/脾气", "level": "warn", "text": "火气偏旺容易急躁，注意出行交通安全、防磕碰上火与口角"}
    if tp == "Mercury" and is_hard:
        return {"topic": "财运/合同", "level": "warn", "text": "沟通与文书易出疏漏，转账、签合同、发重要消息务必核对两遍"}
    if nat == "soft":
        return {"topic": "顺流加分", "level": "good", "text": "整体配合度高，推进计划阻力小，适合按部就班落地"}
    return {"topic": "日常提醒", "level": "info", "text": "保持节奏稳扎稳打，避免情绪上头做决定"}

TRACKED_TRANSIT_BODIES = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]
FAST_TRANSIT_BODIES = ["Sun", "Moon", "Mercury", "Venus", "Mars"]
KEY_NATAL_POINTS = ["Sun", "Moon", "Venus", "Mars", "Jupiter", "Saturn", "ASC", "MC"]


def _ang_diff(lon1: float, lon2: float) -> float:
    d = abs(lon1 - lon2) % 360.0
    return 360.0 - d if d > 180.0 else d


def _score_to_rating(score: float) -> str:
    if score >= 7.5:
        return "大吉"
    if score >= 6.0:
        return "偏吉"
    if score >= 4.8:
        return "平稳"
    if score >= 3.6:
        return "波折"
    return "注意"


def _bj_noon_utc(d: date) -> datetime:
    """北京时间当日 12:00 对应的 UTC 时间"""
    return datetime(d.year, d.month, d.day, 4, 0, 0)


def compute_sky_snapshot(dt_utc: datetime) -> dict:
    """计算指定 UTC 时刻太阳至土星实时黄经、星座与逆行状态"""
    pos_now = compute_planet_longitudes_utc(dt_utc, TRACKED_TRANSIT_BODIES)
    pos_next = compute_planet_longitudes_utc(dt_utc + timedelta(hours=6), TRACKED_TRANSIT_BODIES)

    bodies = {}
    retrogrades = []
    for p in TRACKED_TRANSIT_BODIES:
        lon_now = float(pos_now[p]["lon"]) if isinstance(pos_now[p], dict) else float(pos_now[p])
        lon_next = float(pos_next[p]["lon"]) if isinstance(pos_next[p], dict) else float(pos_next[p])
        diff = (lon_next - lon_now + 540.0) % 360.0 - 180.0
        speed_per_day = round(diff * 4.0, 4)
        is_retro = (p not in ("Sun", "Moon")) and (speed_per_day < 0.0)
        fmt = format_sign_deg(lon_now)
        fmt["element"] = SIGNS[fmt["sign_idx"]]["element"]
        fmt["speed"] = speed_per_day
        fmt["retrograde"] = is_retro
        fmt["planet"] = p
        fmt["planet_cn"] = PLANET_META[p]["cn"]
        fmt["symbol"] = PLANET_META[p]["symbol"]
        bodies[p] = fmt
        if is_retro:
            retrogrades.append(f"{PLANET_META[p]['cn']}逆行")

    return {"bodies": bodies, "retrogrades": retrogrades}


def compute_moon_phase(sun_lon: float, moon_lon: float) -> dict:
    """根据日月黄经差计算 8 大月相"""
    angle = (moon_lon - sun_lon) % 360.0
    illumination = round((1.0 - __import__("math").cos(__import__("math").radians(angle))) * 50.0, 1)
    if angle < 22.5 or angle >= 337.5:
        name, icon, tip = "新月", "🌑", "宜定目标、静心播种、开启新计划"
    elif angle < 67.5:
        name, icon, tip = "蛾眉月", "🌒", "宜迈出第一步、试探沟通与调研"
    elif angle < 112.5:
        name, icon, tip = "上弦月", "🌓", "行动力爬坡期，遇阻力宜果断推进"
    elif angle < 157.5:
        name, icon, tip = "盈凸月", "🌔", "能量渐满，宜打磨细节、准备收网"
    elif angle < 202.5:
        name, icon, tip = "满月", "🌕", "情绪与结果放大期，宜复盘收割、忌上头冲动"
    elif angle < 247.5:
        name, icon, tip = "亏凸月", "🌖", "宜分享成果、整理反馈与感恩复盘"
    elif angle < 292.5:
        name, icon, tip = "下弦月", "🌗", "宜做减法、清理杂务与人际断舍离"
    else:
        name, icon, tip = "残月", "🌘", "宜休养生息、少做大动作，蓄力待发"
    return {
        "angle": round(angle, 2),
        "illumination": illumination,
        "phase_cn": name,
        "phase_icon": icon,
        "tip": tip,
    }


def compute_void_of_course_moon(dt_utc: datetime, sky_bodies: dict) -> dict:
    """
    判断月亮是否处于“月亮空亡 (Void of Course)”状态：
    若月亮在离开当前星座前，不再与太阳/水/金/火/木/土形成精准主要相位，则为空亡。
    """
    moon = sky_bodies["Moon"]
    moon_lon = moon["lon"]
    deg_left = 30.0 - moon["deg_in_sign"]
    moon_speed = max(moon["speed"], 11.0)
    hours_to_exit = round((deg_left / moon_speed) * 24.0, 1)

    has_future_aspect = False
    next_aspect_desc = ""
    min_deg_to_exact = 999.0

    for p in ["Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]:
        p_lon = sky_bodies[p]["lon"]
        for asp in MAJOR_ASPECTS:
            # 顺行月亮到达未来精确相位点所需角度（简化同日尺度估算）
            for target_lon in ((p_lon + asp["angle"]) % 360.0, (p_lon - asp["angle"]) % 360.0):
                delta = (target_lon - moon_lon) % 360.0
                if 0.05 < delta < deg_left:
                    has_future_aspect = True
                    if delta < min_deg_to_exact:
                        min_deg_to_exact = delta
                        next_aspect_desc = f"约 {round((delta / moon_speed) * 24.0, 1)} 小时后{asp['cn']}{PLANET_META[p]['cn']}"

    is_voc = not has_future_aspect
    note = (
        f"月亮空亡中（约 {hours_to_exit} 小时后换座）：不宜重要签约、大额消费或草率承诺"
        if is_voc
        else (f"月亮非空亡（{next_aspect_desc}），常规事务可正常推进" if next_aspect_desc else "月亮非空亡，正常推进")
    )
    return {
        "is_voc": is_voc,
        "hours_to_exit": hours_to_exit,
        "note": note,
    }


def _resolve_house(lon: float, natal: dict | None, house_system: str, zodiac_sign_idx: int | None) -> int:
    if natal is None:
        base_idx = int(zodiac_sign_idx or 0) % 12
        return _house_of_lon_whole(lon, base_idx)
    if house_system == "placidus":
        cusps = [c["lon"] if isinstance(c, dict) else float(c) for c in natal["cusps_placidus"]]
        return _house_of_lon_placidus(lon, cusps)
    return _house_of_lon_whole(lon, natal["asc"]["sign_idx"])


def _planet_impact_weight(p_transit: str, natal: dict | None) -> float:
    is_day = natal.get("is_day_chart", True) if natal else True
    if p_transit == "Jupiter":
        return 1.35 if is_day else 1.1
    if p_transit == "Venus":
        return 1.35 if not is_day else 1.15
    if p_transit == "Saturn":
        return 1.1 if is_day else 1.35
    if p_transit == "Mars":
        return 1.35 if is_day else 1.1
    return 1.0


def evaluate_astro_day(
    natal: dict | None,
    target_date: date,
    house_system: str = "whole",
    zodiac_sign_idx: int | None = None,
) -> dict:
    """评估单日个人星座运势（支持个人本命盘与大众 12 星座太阳宫位模式）"""
    dt_utc = _bj_noon_utc(target_date)
    sky = compute_sky_snapshot(dt_utc)
    bodies = sky["bodies"]
    moon_info = bodies["Moon"]
    sun_info = bodies["Sun"]
    phase = compute_moon_phase(sun_info["lon"], moon_info["lon"])
    voc = compute_void_of_course_moon(dt_utc, bodies)

    moon_house = _resolve_house(moon_info["lon"], natal, house_system, zodiac_sign_idx)
    sun_house = _resolve_house(sun_info["lon"], natal, house_system, zodiac_sign_idx)
    venus_house = _resolve_house(bodies["Venus"]["lon"], natal, house_system, zodiac_sign_idx)
    mars_house = _resolve_house(bodies["Mars"]["lon"], natal, house_system, zodiac_sign_idx)

    # 基础分 5.6
    score = 5.6
    dims = {"career": 58.0, "wealth": 58.0, "love": 58.0, "mood": 58.0}

    # 宫位加权
    if moon_house in (1, 5, 9, 10, 11):
        score += 0.35
        dims["mood"] += 6.0
    elif moon_house in (6, 8, 12):
        score -= 0.25
        dims["mood"] -= 4.0
    if moon_house in (2, 8, 10, 11):
        dims["wealth"] += 4.0
    if moon_house in (5, 7):
        dims["love"] += 6.0

    if venus_house in (1, 2, 5, 7, 10, 11):
        dims["love"] += 5.0
        dims["wealth"] += 4.0
    if mars_house in (1, 6, 10):
        dims["career"] += 4.0
    elif mars_house in (7, 8, 12):
        dims["love"] -= 3.0

    # 扫描行运相位
    transits = []
    if natal is not None:
        natal_pts = {}
        for pt in KEY_NATAL_POINTS:
            if pt == "ASC":
                natal_pts["ASC"] = natal["asc"]["lon"]
            elif pt == "MC":
                natal_pts["MC"] = natal["mc"]["lon"]
            elif pt in natal["planets"]:
                natal_pts[pt] = natal["planets"][pt]["lon"]

        for t_body in FAST_TRANSIT_BODIES:
            t_lon = bodies[t_body]["lon"]
            orb_limit = 4.0 if t_body == "Moon" else 2.5
            for n_pt, n_lon in natal_pts.items():
                diff = _ang_diff(t_lon, n_lon)
                for asp in MAJOR_ASPECTS:
                    orb = abs(diff - asp["angle"])
                    if orb <= orb_limit:
                        tightness = max(0.35, 1.0 - orb / orb_limit)
                        w = _planet_impact_weight(t_body, natal)
                        if asp["nature"] == "soft":
                            delta = 0.55 * tightness * (1.2 if t_body in ("Venus", "Sun") else 1.0)
                        elif asp["nature"] == "hard":
                            delta = -0.50 * tightness * w
                        else:
                            # 合相看行星吉凶
                            if t_body in ("Venus", "Sun") and n_pt in ("Sun", "Moon", "Venus", "Jupiter", "ASC", "MC"):
                                delta = 0.65 * tightness
                            elif t_body == "Mars" and n_pt in ("Moon", "Venus", "Saturn", "ASC"):
                                delta = -0.45 * tightness
                            else:
                                delta = 0.25 * tightness

                        score += delta
                        # 维度映射
                        if n_pt in ("Venus", "Moon", "ASC") or t_body == "Venus":
                            dims["love"] += delta * 12.0
                        if n_pt in ("Sun", "MC", "Mars") or t_body in ("Sun", "Mars"):
                            dims["career"] += delta * 11.0
                        if n_pt in ("Jupiter", "Venus", "Saturn", "Sun"):
                            dims["wealth"] += delta * 10.0
                        if t_body == "Moon" or n_pt == "Moon":
                            dims["mood"] += delta * 13.0

                        n_cn = PLANET_META[n_pt]["cn"]
                        t_cn = PLANET_META[t_body]["cn"]
                        transits.append({
                            "transit": t_body,
                            "transit_cn": t_cn,
                            "natal": n_pt,
                            "natal_cn": n_cn,
                            "aspect_cn": asp["cn"],
                            "symbol": asp["symbol"],
                            "nature": asp["nature"],
                            "orb": round(orb, 2),
                            "label": f"行运{t_cn}{asp['symbol']}本命{n_cn}（{asp['cn']} {round(orb, 1)}°）",
                        })
    else:
        # 大众 12 星座模式：看天上内行星与太阳星座守护星及当日月相的谐和度
        z_idx = int(zodiac_sign_idx or 0) % 12
        z_elem = SIGNS[z_idx]["element"]
        if moon_info["element"] == z_elem:
            score += 0.65
            dims["mood"] += 10.0
            transits.append({"nature": "soft", "orb": 0.0, "label": f"今日月亮落同元素【{moon_info['sign_cn']}】，情绪同频顺畅"})
        if bodies["Venus"]["element"] == z_elem:
            score += 0.55
            dims["love"] += 10.0
            dims["wealth"] += 8.0
            transits.append({"nature": "soft", "orb": 0.0, "label": f"金星落同元素【{bodies['Venus']['sign_cn']}】，人际与偏财加分"})
        if bodies["Mars"]["element"] == z_elem:
            dims["career"] += 8.0
            transits.append({"nature": "major", "orb": 0.0, "label": f"火星落【{bodies['Mars']['sign_cn']}】激活行动力，注意控制急性子"})

    # 逆行小幅扣分提醒
    if bodies["Mercury"]["retrograde"]:
        score -= 0.25
        dims["career"] -= 4.0
    if bodies["Venus"]["retrograde"]:
        score -= 0.25
        dims["love"] -= 5.0
    if voc["is_voc"]:
        score -= 0.20

    transits.sort(key=lambda x: x.get("orb", 9.9))
    transits = transits[:6]

    score = round(max(1.5, min(9.8, score)), 2)
    for k in dims:
        dims[k] = int(round(max(20.0, min(98.0, dims[k]))))

    rating = _score_to_rating(score)
    best_dim_key = max(dims, key=lambda k: dims[k])
    dim_cn_map = {"career": "事业", "wealth": "财富", "love": "情感", "mood": "心态"}

    ref_sign_idx = natal["asc"]["sign_idx"] if natal else (int(zodiac_sign_idx or 0) % 12)
    lucky_meta = SIGN_LUCKY_STYLE.get(moon_info["element"], SIGN_LUCKY_STYLE["火"])
    moon_h_name, moon_h_topic = HOUSE_TOPICS[moon_house]
    sun_h_name, _ = HOUSE_TOPICS[sun_house]

    avoid_note = "月亮空亡期间忌草率签约与冲动消费" if voc["is_voc"] else (
        "水逆期间反复核对文字、转账与行程" if bodies["Mercury"]["retrograde"] else (
            f"留意硬相位摩擦（{transits[0]['label']}）" if transits and transits[0]["nature"] == "hard" else "稳扎稳打，避免情绪过度消费"
        )
    )

    radar_3s = {
        "tone": f"{rating}（{score} 分）· {phase['phase_icon']} {phase['phase_cn']}",
        "focus": f"月亮入本命第{moon_house}宫【{moon_h_name}】：重心在{moon_h_topic}",
        "best_domain": f"最旺领域：{dim_cn_map[best_dim_key]}（{dims[best_dim_key]} 分）",
        "avoid": avoid_note,
        "lucky_colors": lucky_meta["colors"],
        "lucky_numbers": lucky_meta["numbers"],
    }

    summary = (
        f"今日太阳落{sun_info['sign_cn']}（第{sun_house}宫·{sun_h_name}），"
        f"月亮进入{moon_info['sign_cn']}（第{moon_house}宫·{moon_h_name}），月相为{phase['phase_cn']}（{phase['tip']}）。"
    )
    if transits:
        summary += f" 核心行运：{transits[0]['label']}。"

    plain_transits = [_translate_transit_plain(t) for t in transits[:3]]
    wealth_s = int(round((dims["wealth"] * 0.6 + dims["career"] * 0.4)))
    love_s = dims["love"]
    health_s = int(round((dims["mood"] * 0.6 + (68 if not voc["is_voc"] else 58) * 0.4)))
    body_focus = SIGN_BODY_FOCUS.get(moon_info["sign_cn"], "作息与情绪放松")

    day_timeline = []
    if voc["is_voc"]:
        day_timeline.append({"when": f"未来 {voc['hours_to_exit']} 小时内", "level": "warn", "topic": "避坑时段", "text": "月亮空亡期：忌签约、大额消费或草率承诺"})
    else:
        day_timeline.append({"when": "全天主时段", "level": "good", "topic": "推进窗口", "text": f"能量聚焦「{moon_h_topic}」，常规决策可正常推进"})
    for pt in plain_transits[:2]:
        day_timeline.append({"when": "今日行运", "level": pt["level"], "topic": pt["topic"], "text": pt["text"]})

    sections = {
        "wealth": {
            "score": wealth_s,
            "summary": f"今日财运与工作表现{('较顺' if wealth_s >= 68 else ('需稳守' if wealth_s < 55 else '平稳'))}，重点适合围绕「{moon_h_topic}」推进。",
            "caution": "水逆期间务必核对合同与转账数字" if bodies["Mercury"]["retrograde"] else "忌因一时情绪冲动消费或跟风短线投资",
        },
        "love": {
            "score": love_s,
            "summary": f"今日情感人际{('氛围融洽，适合沟通约会' if love_s >= 68 else ('易有小别扭，宜多倾听少争辩' if love_s < 55 else '平淡稳妥，重在日常陪伴'))}。",
            "caution": "金星逆行期忌翻旧账或复合冲动" if bodies["Venus"]["retrograde"] else "保持边界感，不轻易替人情绪兜底",
        },
        "health": {
            "score": health_s,
            "summary": f"今日精力{('充沛' if health_s >= 68 else '偏易疲惫，注意早点收工休息')}，月相为{phase['phase_cn']}。",
            "body_focus": body_focus,
            "caution": "避免熬夜刷手机，睡前温水泡脚或拉伸 10 分钟",
        },
        "timeline": day_timeline,
        "do_list": [
            f"优先处理「{moon_h_topic}」相关事务",
            f"穿戴开运色（{lucky_meta['colors']}）提升气场",
        ],
        "dont_list": [
            avoid_note,
            "忌在饥饿或疲惫时做重要人际/财务决定",
        ],
    }

    return {
        "mode": "personal" if natal is not None else "zodiac",
        "date": target_date.strftime("%Y-%m-%d"),
        "weekday": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][target_date.weekday()],
        "score": score,
        "score_100": int(round(score * 10)),
        "rating": rating,
        "dimensions": dims,
        "moon": {
            "sign_cn": moon_info["sign_cn"],
            "symbol": moon_info["symbol"],
            "deg_in_sign": round(moon_info["deg_in_sign"], 1),
            "house": moon_house,
            "house_name": moon_h_name,
            "phase_cn": phase["phase_cn"],
            "phase_icon": phase["phase_icon"],
            "illumination": phase["illumination"],
            "voc": voc["is_voc"],
            "voc_note": voc["note"],
        },
        "sun": {
            "sign_cn": sun_info["sign_cn"],
            "symbol": sun_info["symbol"],
            "house": sun_house,
            "house_name": sun_h_name,
        },
        "retrogrades": sky["retrogrades"],
        "transits": transits,
        "radar_3s": radar_3s,
        "summary": summary,
        "sections": sections,
        "ref_sign_cn": SIGNS[ref_sign_idx]["cn"],
    }


def evaluate_astro_week(
    natal: dict | None,
    ref_date: date,
    house_system: str = "whole",
    zodiac_sign_idx: int | None = None,
) -> dict:
    """评估 ref_date 所在自然周（周一~周日）星座运势"""
    monday = ref_date - timedelta(days=ref_date.weekday())
    days = []
    sign_changes = []
    prev_signs = None

    for i in range(7):
        d = monday + timedelta(days=i)
        day_res = evaluate_astro_day(natal, d, house_system=house_system, zodiac_sign_idx=zodiac_sign_idx)
        days.append(day_res)

        snap = compute_sky_snapshot(_bj_noon_utc(d))["bodies"]
        cur_signs = {p: snap[p]["sign_cn"] for p in ["Sun", "Mercury", "Venus", "Mars"]}
        if prev_signs is not None:
            for p, s_cn in cur_signs.items():
                if s_cn != prev_signs[p]:
                    sign_changes.append(f"{d.strftime('%m-%d')} {PLANET_META[p]['cn']}进入{s_cn}")
        prev_signs = cur_signs

    avg_score = round(sum(x["score"] for x in days) / 7.0, 2)
    best_day = max(days, key=lambda x: x["score"])
    caution_day = min(days, key=lambda x: x["score"])
    retro_union = sorted({r for d in days for r in d["retrogrades"]})

    w_wealth = int(round(sum((x["dimensions"]["wealth"] * 0.6 + x["dimensions"]["career"] * 0.4) for x in days) / 7.0))
    w_love = int(round(sum(x["dimensions"]["love"] for x in days) / 7.0))
    w_health = int(round(sum(x["dimensions"]["mood"] for x in days) / 7.0))

    w_timeline = [
        {"when": f"{best_day['date'][5:]} ({best_day['weekday']})", "level": "good", "topic": "本周最强发力日", "text": f"综合 {best_day['score']} 分，适合谈合作、约会或推进重要事务"},
        {"when": f"{caution_day['date'][5:]} ({caution_day['weekday']})", "level": "warn", "topic": "本周重点避坑日", "text": f"综合仅 {caution_day['score']} 分，少做大决定、防口角与情绪耗损"},
    ]
    for sc in sign_changes[:2]:
        w_timeline.append({"when": sc[:5], "level": "info", "topic": "天象换座", "text": sc[6:]})

    week_sections = {
        "wealth": {
            "score": w_wealth,
            "summary": f"本周财官节奏{('顺畅，可抓住高峰日冲刺' if w_wealth >= 66 else '以稳守现金流、打磨细节为主')}。",
            "caution": f"重点把重要谈判/签约排在 {best_day['weekday']}，避开 {caution_day['weekday']}",
        },
        "love": {
            "score": w_love,
            "summary": f"本周人际与情感{('互动融洽，适合安排线下见面' if w_love >= 66 else '重在平和沟通，别因小事闷气冷战')}。",
            "caution": "遇意见分歧先冷处理半天，避免在情绪低谷日争论对错",
        },
        "health": {
            "score": w_health,
            "summary": f"本周身心精力{('整体在线，保持规律运动更佳' if w_health >= 65 else '中后段易感疲乏，注意劳逸结合')}。",
            "body_focus": "睡眠节律、肩颈放松与适度有氧出汗",
            "caution": f"{caution_day['weekday']}前后尽量早睡，减少夜间社交内耗",
        },
        "timeline": w_timeline,
        "do_list": [
            f"把本周最重要的一件事放到 {best_day['date'][5:]}（{best_day['weekday']}）推进",
            "每周安排 2～3 次运动出汗，稳住情绪与气场",
        ],
        "dont_list": [
            f"不在 {caution_day['date'][5:]}（{caution_day['weekday']}）拍板大额消费或争吵",
            "不轻信本周突然冒出来的暴富/画大饼邀约",
        ],
    }

    return {
        "week_start": monday.strftime("%Y-%m-%d"),
        "week_end": (monday + timedelta(days=6)).strftime("%Y-%m-%d"),
        "avg_score": avg_score,
        "rating": _score_to_rating(avg_score),
        "best_day": {"date": best_day["date"], "weekday": best_day["weekday"], "score": best_day["score"]},
        "caution_day": {"date": caution_day["date"], "weekday": caution_day["weekday"], "score": caution_day["score"]},
        "retrogrades": retro_union,
        "sign_changes": sign_changes,
        "days": [
            {
                "date": d["date"],
                "weekday": d["weekday"],
                "score": d["score"],
                "rating": d["rating"],
                "moon_sign": d["moon"]["sign_cn"],
                "moon_house": d["moon"]["house"],
                "phase": f"{d['moon']['phase_icon']} {d['moon']['phase_cn']}",
                "top_transit": d["transits"][0]["label"] if d["transits"] else d["radar_3s"]["focus"],
            }
            for d in days
        ],
        "summary": (
            f"本周（{monday.strftime('%m.%d')}–{(monday + timedelta(days=6)).strftime('%m.%d')}）整体均分 {avg_score}（{_score_to_rating(avg_score)}）。"
            f"最佳发力日为 {best_day['date']}（{best_day['weekday']}，{best_day['score']}分）；"
            f"最需谨慎日为 {caution_day['date']}（{caution_day['weekday']}，{caution_day['score']}分）。"
        ),
        "sections": week_sections,
    }


def evaluate_astro_month(
    natal: dict | None,
    year: int,
    month: int,
    house_system: str = "whole",
    zodiac_sign_idx: int | None = None,
) -> dict:
    """评估指定公历年月的星座运势（含新月/满月落宫、吉凶日历）"""
    _, num_days = calendar.monthrange(year, month)
    days = []
    new_moon_cand = None
    full_moon_cand = None
    min_new_dist = 999.0
    min_full_dist = 999.0
    sign_changes = []
    prev_signs = None

    for day_num in range(1, num_days + 1):
        d = date(year, month, day_num)
        day_res = evaluate_astro_day(natal, d, house_system=house_system, zodiac_sign_idx=zodiac_sign_idx)
        days.append(day_res)

        dt_utc = _bj_noon_utc(d)
        snap = compute_sky_snapshot(dt_utc)["bodies"]
        angle = (snap["Moon"]["lon"] - snap["Sun"]["lon"]) % 360.0
        new_dist = min(angle, 360.0 - angle)
        full_dist = abs(angle - 180.0)

        if new_dist < min_new_dist:
            min_new_dist = new_dist
            h_num = _resolve_house(snap["Moon"]["lon"], natal, house_system, zodiac_sign_idx)
            h_name, h_topic = HOUSE_TOPICS[h_num]
            new_moon_cand = {
                "date": d.strftime("%Y-%m-%d"),
                "sign_cn": snap["Moon"]["sign_cn"],
                "house": h_num,
                "house_name": h_name,
                "theme": f"新月落第{h_num}宫【{h_name}】：适合开启与「{h_topic}」相关的新规划与许愿",
            }
        if full_dist < min_full_dist:
            min_full_dist = full_dist
            h_num = _resolve_house(snap["Moon"]["lon"], natal, house_system, zodiac_sign_idx)
            h_name, h_topic = HOUSE_TOPICS[h_num]
            full_moon_cand = {
                "date": d.strftime("%Y-%m-%d"),
                "sign_cn": snap["Moon"]["sign_cn"],
                "house": h_num,
                "house_name": h_name,
                "theme": f"满月照亮第{h_num}宫【{h_name}】：「{h_topic}」迎来阶段性收割、曝光或情绪释放",
            }

        cur_signs = {p: snap[p]["sign_cn"] for p in ["Sun", "Venus", "Mars"]}
        if prev_signs is not None:
            for p, s_cn in cur_signs.items():
                if s_cn != prev_signs[p]:
                    h_num = _resolve_house(snap[p]["lon"], natal, house_system, zodiac_sign_idx)
                    sign_changes.append(f"{d.strftime('%m-%d')} {PLANET_META[p]['cn']}入{s_cn}（第{h_num}宫·{HOUSE_TOPICS[h_num][0]}）")
        prev_signs = cur_signs

    avg_score = round(sum(x["score"] for x in days) / len(days), 2)
    dim_avg = {
        k: int(round(sum(x["dimensions"][k] for x in days) / len(days)))
        for k in ("career", "wealth", "love", "mood")
    }
    top_days = sorted(days, key=lambda x: x["score"], reverse=True)[:3]
    low_days = sorted(days, key=lambda x: x["score"])[:3]

    m_wealth = int(round(dim_avg["wealth"] * 0.6 + dim_avg["career"] * 0.4))
    m_timeline = []
    if new_moon_cand:
        m_timeline.append({"when": new_moon_cand["date"][5:], "level": "good", "topic": "本月新月启动", "text": new_moon_cand["theme"]})
    if full_moon_cand:
        m_timeline.append({"when": full_moon_cand["date"][5:], "level": "info", "topic": "本月满月节点", "text": full_moon_cand["theme"]})
    if top_days:
        m_timeline.append({"when": "、".join(x["date"][5:] for x in top_days[:2]), "level": "good", "topic": "全月高光吉日", "text": "精力与贵人运最佳，适合签约、拓展或表白约会"})
    if low_days:
        m_timeline.append({"when": "、".join(x["date"][5:] for x in low_days[:2]), "level": "warn", "topic": "全月避坑低谷", "text": "易感疲惫或沟通生硬，宜守成休息、防破财"})

    month_sections = {
        "wealth": {
            "score": m_wealth,
            "summary": f"{month}月财官均分 {m_wealth}，适合借新月节点布局，把关键商务动作集中在「{top_days[0]['date'][5:]}」前后。",
            "caution": f"「{low_days[0]['date'][5:]}」前后严防冲动下单、借贷与仓促改方案",
        },
        "love": {
            "score": dim_avg["love"],
            "summary": f"{month}月情感人际均分 {dim_avg['love']}，满月前后情绪与关系张力最明显，适合坦诚沟通、清理心结。",
            "caution": "满月当天少翻旧账，单身者注意分辨虚情假意与实质付出",
        },
        "health": {
            "score": dim_avg["mood"],
            "summary": f"{month}月身心活力均分 {dim_avg['mood']}，整体节奏顺畅时别透支加班，低谷日注意补觉。",
            "body_focus": "脾胃消化、深度睡眠与情绪解压",
            "caution": f"重点保护 {low_days[0]['date'][5:]} 前后的作息，少熬夜",
        },
        "timeline": m_timeline,
        "do_list": [
            f"趁新月（{new_moon_cand['date'][5:] if new_moon_cand else '月初'}）立一个本月核心小目标",
            f"把重要见面/签约排在 {top_days[0]['date'][5:]}、{top_days[1]['date'][5:]} 等高光日",
        ],
        "dont_list": [
            f"避开 {low_days[0]['date'][5:]}、{low_days[1]['date'][5:]} 做重大财务或感情决定",
            "不在满月情绪上头时发狠话或冲动消费",
        ],
    }

    return {
        "year": year,
        "month": month,
        "avg_score": avg_score,
        "rating": _score_to_rating(avg_score),
        "dimensions": dim_avg,
        "new_moon": new_moon_cand,
        "full_moon": full_moon_cand,
        "sign_changes": sign_changes,
        "top_days": [{"date": x["date"], "weekday": x["weekday"], "score": x["score"]} for x in top_days],
        "low_days": [{"date": x["date"], "weekday": x["weekday"], "score": x["score"]} for x in low_days],
        "calendar": [
            {
                "day": int(x["date"].split("-")[2]),
                "date": x["date"],
                "score": x["score"],
                "rating": x["rating"],
                "phase_icon": x["moon"]["phase_icon"],
            }
            for x in days
        ],
        "sections": month_sections,
    }


def evaluate_astro_year_horoscope(
    natal: dict | None,
    birth_dt: datetime | None,
    target_year: int,
    house_system: str = "whole",
    zodiac_sign_idx: int | None = None,
) -> dict:
    """评估年度星座运势精批（结合太阳星座主线 + 上升/个人年运推演 + 12个月趋势）"""
    if natal is not None and birth_dt is not None:
        base_year = evaluate_astro_year(natal, birth_dt, target_year)
        sun_sign_idx = natal["planets"]["Sun"]["sign_idx"]
        asc_sign_idx = natal["asc"]["sign_idx"]
        sun_theme = SIGN_YEARLY_THEMES.get(sun_sign_idx, "")
        asc_cn = SIGNS[asc_sign_idx]["cn"]
        sun_cn = SIGNS[sun_sign_idx]["cn"]
    else:
        sun_sign_idx = int(zodiac_sign_idx or 0) % 12
        sun_cn = SIGNS[sun_sign_idx]["cn"]
        asc_cn = f"{sun_cn}（太阳宫位）"
        sun_theme = SIGN_YEARLY_THEMES.get(sun_sign_idx, "")
        # 大众模式：以年中太阳/木星/土星位置生成年度基调
        mid_snap = compute_sky_snapshot(datetime(target_year, 7, 1, 4, 0, 0))["bodies"]
        jup_h = _house_of_lon_whole(mid_snap["Jupiter"]["lon"], sun_sign_idx)
        sat_h = _house_of_lon_whole(mid_snap["Saturn"]["lon"], sun_sign_idx)
        score = 6.2 + (0.9 if jup_h in (1, 2, 5, 7, 9, 10, 11) else 0.2) - (0.7 if sat_h in (1, 4, 7, 10) else 0.2)
        score = round(max(2.0, min(9.5, score)), 2)
        base_year = {
            "year": target_year,
            "score": score,
            "rating": _score_to_rating(score),
            "firdaria": {"label": "大众星座模式（填写生辰可解锁精准法达星限）"},
            "profection": {"label": f"年度木星照耀第{jup_h}宫【{HOUSE_TOPICS[jup_h][0]}】· 土星考验第{sat_h}宫【{HOUSE_TOPICS[sat_h][0]}】"},
            "love_alerts": [],
            "signals": [
                f"木星年内重点加持第{jup_h}宫（{HOUSE_TOPICS[jup_h][1]}）",
                f"土星年内锤炼第{sat_h}宫（{HOUSE_TOPICS[sat_h][1]}）",
            ],
        }

    # 抽样该年 12 个月每月15日得分，形成年度12个月走势
    monthly_curve = []
    for m in range(1, 13):
        d = date(target_year, m, 15)
        d_res = evaluate_astro_day(natal, d, house_system=house_system, zodiac_sign_idx=zodiac_sign_idx)
        monthly_curve.append({"month": m, "score": d_res["score"], "rating": d_res["rating"]})

    # 生成年度人话版五大板块 (去重、按月份归类，消灭黑话)
    best_months = sorted(monthly_curve, key=lambda x: x["score"], reverse=True)[:2]
    low_months = sorted(monthly_curve, key=lambda x: x["score"])[:2]
    y_score_100 = int(round(base_year["score"] * 10))
    transits_list = base_year.get("transits") or []

    year_timeline = []
    seen_tl = set()
    for t in transits_list:
        pm = t.get("peak_month")
        pt = _translate_transit_plain(t)
        key = (pm, pt["topic"])
        if key in seen_tl:
            continue
        seen_tl.add(key)
        year_timeline.append({
            "when": f"{pm}月前后" if pm else "全年",
            "level": pt["level"],
            "topic": pt["topic"],
            "text": pt["text"],
        })

    # 补上高光月与防守月
    if best_months:
        year_timeline.append({
            "when": "、".join(f"{x['month']}月" for x in best_months),
            "level": "good",
            "topic": "全年黄金发力月",
            "text": "全年短周期天象最顺畅的月份，适合谈合作、拓财路与重要社交",
        })
    if low_months:
        year_timeline.append({
            "when": "、".join(f"{x['month']}月" for x in low_months),
            "level": "warn",
            "topic": "全年稳守蓄力月",
            "text": "节奏偏缓或琐事易反复，宜保守控风险、注意休息体检",
        })

    love_warns = [x for x in year_timeline if "爱情" in x["topic"]]
    health_warns = [x for x in year_timeline if "健康" in x["topic"] or "脾气" in x["topic"]]
    wealth_goods = [x for x in year_timeline if "财运" in x["topic"] or "事业" in x["topic"]]

    love_s = max(35, min(92, y_score_100 - len(love_warns) * 8 + (6 if not love_warns else 0)))
    health_s = max(40, min(92, y_score_100 - len(health_warns) * 7 + 4))
    wealth_s = max(40, min(95, y_score_100 + len(wealth_goods) * 5))

    love_summary = (
        f"{target_year}年感情重点防范「{'、'.join(x['when'] for x in love_warns)}」："
        f"{love_warns[0]['text']}。"
        if love_warns
        else f"{target_year}年没有明显凶星压制感情宫，人际与桃花走势相对平稳，适合在 {best_months[0]['month']} 月前后多社交。"
    )
    health_summary = (
        f"{target_year}年重点留意「{'、'.join(x['when'] for x in health_warns)}」："
        f"{health_warns[0]['text']}。"
        if health_warns
        else f"{target_year}年整体体能与心态较稳，注意在 {low_months[0]['month']} 月前后保证睡眠、避免过劳。"
    )
    wealth_summary = (
        f"{target_year}年财官总分 {base_year['score']}（{base_year['rating']}），"
        f"可重点在 {best_months[0]['month']} 月、{best_months[1]['month']} 月发力推进；"
        f"{wealth_goods[0]['when'] + '：' + wealth_goods[0]['text'] if wealth_goods else '以稳扎稳打、积累正财与现金流为主。'}"
    )

    year_sections = {
        "wealth": {
            "score": wealth_s,
            "summary": wealth_summary,
            "caution": f"避开 {low_months[0]['month']} 月盲目扩盘、借贷或替人担保",
        },
        "love": {
            "score": love_s,
            "summary": love_summary,
            "caution": "遇暧昧不清或伸手要钱的对象直接远离，重要决定先过 2 周冷静期",
        },
        "health": {
            "score": health_s,
            "summary": health_summary,
            "body_focus": SIGN_BODY_FOCUS.get(sun_cn, "作息规律、血压与颈腰保养"),
            "caution": "建议每年固定一次全面体检，熬夜后及时补觉",
        },
        "timeline": year_timeline[:6],
        "do_list": [
            f"把全年重点推进事项集中到 {best_months[0]['month']} 月、{best_months[1]['month']} 月",
            "守住现金流与长线节奏，不轻易被他人情绪或承诺带偏",
        ],
        "dont_list": [
            f"不在 {', '.join(x['when'] for x in love_warns)} 感情高压期冲动拍板或妥协" if love_warns else f"不在 {low_months[0]['month']} 月盲目折腾大项目",
            "绝对不借钱给熟人、不做担保、不加短线高杠杆",
        ],
    }

    return {
        **base_year,
        "sun_sign_cn": sun_cn,
        "asc_sign_cn": asc_cn,
        "sun_theme": sun_theme,
        "monthly_curve": monthly_curve,
        "sections": year_sections,
    }
