# -*- coding: utf-8 -*-
"""
本命星盘深度解读模块（古典断事 + 现代心理双视角）
理论依据：
- Sue Tompkins《当代占星研究》
- Steven Forrest《内在的天空》（高阶发挥 vs 低阶陷阱）
- William Lilly《基督教占星学》
"""

from .constants import SIGNS, PLANET_META, HOUSE_THEMES

_SUN_SIGN_CORE = {
    "白羊座": "内核自带先锋气场与行动力，做事直爽敢冲、不甘居人下，高阶是开疆拓土的领军者，低阶需防急躁与硬碰硬。",
    "金牛座": "内核稳重务实、极重视物质安全感与长期复利，耐力惊人，高阶是稳扎稳打的资产建构者，低阶需防固执拖延。",
    "双子座": "内核思维敏捷、信息整合能力极强、善于跨界链接，高阶是高维策士与沟通高手，低阶需防精力分散。",
    "巨蟹座": "内核重情重义、护短且直觉敏锐，渴望建立稳固的个人领地与情感港湾，高阶是极强凝聚力的守护者，低阶需防情绪内耗。",
    "狮子座": "内核自尊心强、慷慨大度、渴望被看见与主导大局，高阶是自带舞台光环的王者，低阶需防爱面子硬扛。",
    "处女座": "内核严谨细致、追求效率与秩序，擅长在混乱中提炼最优解，高阶是顶级专业主义者，低阶需防过度挑剔焦虑。",
    "天秤座": "内核讲究体面、平衡与合作共赢，审美和人际嗅觉佳，高阶是资源撮合大师，低阶需防犹豫不决与过度迁就。",
    "天蝎座": "内核洞察力极深、意志狠辣、绝境重生能力一流，高阶是看透本质的战略家，低阶需防猜忌与极端执念。",
    "射手座": "内核格局宏大、追求自由与远见，天生乐观敢赌大周期，高阶是趋势猎手与思想者，低阶需防盲目乐观漏看细节。",
    "摩羯座": "内核目标感极强、能扛重压、崇尚实力与长期主义，高阶是大器晚成的掌权者，低阶需防过度压抑情感。",
    "水瓶座": "内核独立清醒、反传统、擅长用上帝视角看清未来趋势，高阶是破局革新者，低阶需防疏离冷漠。",
    "双鱼座": "内核共情力与艺术直觉极强、包容度高，高阶是高维灵感与疗愈者，低阶需防边界模糊与逃避现实。",
}

_MOON_SIGN_CORE = {
    "白羊座": "情绪来去如风，最怕被压抑和拖泥带水，需要直接坦诚的情感反馈。",
    "金牛座": "情绪稳定慢热，安全感直接绑定在“看得见的资产、美食与安稳日常”上。",
    "双子座": "靠倾诉、思考和新鲜信息消化情绪，最怕沉闷无聊和冷暴力。",
    "巨蟹座": "情感极其细腻敏感，安全感来自“被坚定偏爱”与可控的私密空间。",
    "狮子座": "内心渴望被真诚欣赏与崇拜，最受不了被轻视或敷衍。",
    "处女座": "习惯用“把事办妥”来安抚焦虑，内心容易反复复盘小细节。",
    "天秤座": "内心极度渴望和谐与体面的亲密关系，怕正面撕破脸，容易为了维持表面和平而委屈自己。",
    "天蝎座": "爱憎分明、占有欲与忠诚度并存，安全感来自绝对的坦诚与深度绑定。",
    "射手座": "需要心理和物理上的自由呼吸空间，遇事靠远行或拉高视野自我疗愈。",
    "摩羯座": "习惯把委屈咽进肚子里自己扛，觉得“有实力、有存款”才是最踏实的安全感。",
    "水瓶座": "习惯用理性抽离处理情绪，需要尊重彼此独立空间的伴侣关系。",
    "双鱼座": "共情极深、容易被伴侣情绪带跑，务必要把情感边界立清楚。",
}


def generate_natal_readings(chart_dict: dict) -> dict:
    """生成结构化的古典+现代双视角本命解读"""
    planets = chart_dict["planets"]
    dignities = chart_dict["dignities"]
    asc = chart_dict["asc"]
    mc = chart_dict["mc"]
    sect = chart_dict["sect"]
    patterns = chart_dict["patterns"]

    sun = planets["Sun"]
    moon = planets["Moon"]
    venus = planets["Venus"]
    mars = planets["Mars"]
    ruler = chart_dict["meta"]["chart_ruler"]
    ruler_cn = chart_dict["meta"]["chart_ruler_cn"]
    ruler_h = planets[ruler]["house_whole"]

    # 找出古典最强与最弱行星
    ranked = sorted(dignities.items(), key=lambda kv: kv[1]["total_score"], reverse=True)
    strongest_p, strongest_d = ranked[0]
    weakest_p, weakest_d = ranked[-1]

    core_triangle = [
        f"【太阳·人生主轴】{sun['text']}（落第{sun['house_whole']}宫·{HOUSE_THEMES[sun['house_whole']]['name']}）：{_SUN_SIGN_CORE.get(sun['sign_cn'], '')}",
        f"【月亮·情绪底色】{moon['text']}（落第{moon['house_whole']}宫·{HOUSE_THEMES[moon['house_whole']]['name']}）：{_MOON_SIGN_CORE.get(moon['sign_cn'], '')}",
        f"【上升·人生赛道】{asc['text']}（命主星【{ruler_cn}】落第{ruler_h}宫·{HOUSE_THEMES[ruler_h]['name']}）：人生核心重心天然围绕「{HOUSE_THEMES[ruler_h]['keywords']}」展开。",
    ]

    classical_verdict = [
        f"【昼夜盘定调】{sect['label']}。第一得力吉星为{sect['benefic_cn']}；首要防备凶星为{sect['contrary_malefic_cn']}。",
        f"【全盘最强王牌】{strongest_d['planet_cn']}（综合 {strongest_d['total_score']:+d} 分，{strongest_d['status']}，落第{planets[strongest_p]['house_whole']}宫）：这是你命盘里最能扛事、最容易出世俗成果的核心引擎。",
        f"【全盘首要短板】{weakest_d['planet_cn']}（综合 {weakest_d['total_score']:+d} 分，{weakest_d['status']}，落第{planets[weakest_p]['house_whole']}宫）：该星所主领域最忌急躁冒进，适合用时间复利和清晰边界慢慢磨。",
        f"【财富与事业轴】天顶落{mc['text']}，福点落{chart_dict['lots']['Fortune']['text']}（第{chart_dict['lots']['Fortune']['house_whole']}宫），精神点落{chart_dict['lots']['Spirit']['text']}（第{chart_dict['lots']['Spirit']['house_whole']}宫）。",
    ]

    love_note = (
        f"金星落{venus['text']}（第{venus['house_whole']}宫），火星落{mars['text']}（第{mars['house_whole']}宫）。"
    )
    if dignities["Venus"]["essential_score"] < 0:
        love_note += "金星古典先天偏弱，感情里容易遇上“爱得用力但条件/节奏错位”的课题，切忌因心软或上头跳过现实考察。"
    else:
        love_note += "金星先天得力，在亲密关系与人缘合作中自带缓冲与滋养力。"

    if patterns:
        love_note += f" 盘面存在【{'、'.join(p['type'] for p in patterns)}】，情感与人生张力集中，把能量导向长期事业与明确边界是最好的转化出口。"

    return {
        "core_triangle": core_triangle,
        "classical_verdict": classical_verdict,
        "love_and_growth": love_note,
    }
