# -*- coding: utf-8 -*-
"""
占星核心常数表：
- 12星座、四元素、三模式、古典/现代守护星、入旺/入陷/入弱
- William Lilly《基督教占星学》完整先天尊贵表（三分主星、埃及界、迦勒底面）
- Sue Tompkins《占星相位研究》标准相位与容许度
- Benjamin Dykes 法达星限 (Firdaria) 昼夜盘序列
- 中国及常见海外城市经纬度与标准时区偏移表
"""

SIGNS = [
    {"id": 0,  "en": "Aries",       "cn": "白羊座", "short": "白羊", "symbol": "♈", "element": "火", "modality": "基本", "ruler": "Mars",    "modern_ruler": "Mars",    "exaltation": "Sun",     "detriment": "Venus",   "fall": "Saturn"},
    {"id": 1,  "en": "Taurus",      "cn": "金牛座", "short": "金牛", "symbol": "♉", "element": "土", "modality": "固定", "ruler": "Venus",   "modern_ruler": "Venus",   "exaltation": "Moon",    "detriment": "Mars",    "fall": None},
    {"id": 2,  "en": "Gemini",      "cn": "双子座", "short": "双子", "symbol": "♊", "element": "风", "modality": "变动", "ruler": "Mercury", "modern_ruler": "Mercury", "exaltation": None,      "detriment": "Jupiter", "fall": None},
    {"id": 3,  "en": "Cancer",      "cn": "巨蟹座", "short": "巨蟹", "symbol": "♋", "element": "水", "modality": "基本", "ruler": "Moon",    "modern_ruler": "Moon",    "exaltation": "Jupiter", "detriment": "Saturn",  "fall": "Mars"},
    {"id": 4,  "en": "Leo",         "cn": "狮子座", "short": "狮子", "symbol": "♌", "element": "火", "modality": "固定", "ruler": "Sun",     "modern_ruler": "Sun",     "exaltation": None,      "detriment": "Saturn",  "fall": None},
    {"id": 5,  "en": "Virgo",       "cn": "处女座", "short": "处女", "symbol": "♍", "element": "土", "modality": "变动", "ruler": "Mercury", "modern_ruler": "Mercury", "exaltation": "Mercury", "detriment": "Jupiter", "fall": "Venus"},
    {"id": 6,  "en": "Libra",       "cn": "天秤座", "short": "天秤", "symbol": "♎", "element": "风", "modality": "基本", "ruler": "Venus",   "modern_ruler": "Venus",   "exaltation": "Saturn",  "detriment": "Mars",    "fall": "Sun"},
    {"id": 7,  "en": "Scorpio",     "cn": "天蝎座", "short": "天蝎", "symbol": "♏", "element": "水", "modality": "固定", "ruler": "Mars",    "modern_ruler": "Pluto",   "exaltation": None,      "detriment": "Venus",   "fall": "Moon"},
    {"id": 8,  "en": "Sagittarius", "cn": "射手座", "short": "射手", "symbol": "♐", "element": "火", "modality": "变动", "ruler": "Jupiter", "modern_ruler": "Jupiter", "exaltation": None,      "detriment": "Mercury", "fall": None},
    {"id": 9,  "en": "Capricorn",   "cn": "摩羯座", "short": "摩羯", "symbol": "♑", "element": "土", "modality": "基本", "ruler": "Saturn",  "modern_ruler": "Saturn",  "exaltation": "Mars",    "detriment": "Moon",    "fall": "Jupiter"},
    {"id": 10, "en": "Aquarius",    "cn": "水瓶座", "short": "水瓶", "symbol": "♒", "element": "风", "modality": "固定", "ruler": "Saturn",  "modern_ruler": "Uranus",  "exaltation": None,      "detriment": "Sun",     "fall": None},
    {"id": 11, "en": "Pisces",      "cn": "双鱼座", "short": "双鱼", "symbol": "♓", "element": "水", "modality": "变动", "ruler": "Jupiter", "modern_ruler": "Neptune", "exaltation": "Venus",   "detriment": "Mercury", "fall": "Mercury"},
]

PLANET_META = {
    "Sun":       {"cn": "太阳",   "symbol": "☉", "classical": True,  "sect": "day",     "nature": "luminary", "weight": 3.0},
    "Moon":      {"cn": "月亮",   "symbol": "☽", "classical": True,  "sect": "night",   "nature": "luminary", "weight": 3.0},
    "Mercury":   {"cn": "水星",   "symbol": "☿", "classical": True,  "sect": "neutral", "nature": "neutral",  "weight": 2.0},
    "Venus":     {"cn": "金星",   "symbol": "♀", "classical": True,  "sect": "night",   "nature": "benefic",  "weight": 2.0},
    "Mars":      {"cn": "火星",   "symbol": "♂", "classical": True,  "sect": "night",   "nature": "malefic",  "weight": 2.0},
    "Jupiter":   {"cn": "木星",   "symbol": "♃", "classical": True,  "sect": "day",     "nature": "benefic",  "weight": 1.5},
    "Saturn":    {"cn": "土星",   "symbol": "♄", "classical": True,  "sect": "day",     "nature": "malefic",  "weight": 1.5},
    "Uranus":    {"cn": "天王星", "symbol": "♅", "classical": False, "sect": "neutral", "nature": "outer",    "weight": 1.0},
    "Neptune":   {"cn": "海王星", "symbol": "♆", "classical": False, "sect": "neutral", "nature": "outer",    "weight": 1.0},
    "Pluto":     {"cn": "冥王星", "symbol": "♇", "classical": False, "sect": "neutral", "nature": "outer",    "weight": 1.0},
    "NorthNode": {"cn": "北交点", "symbol": "☊", "classical": False, "sect": "neutral", "nature": "node",     "weight": 0.0},
    "SouthNode": {"cn": "南交点", "symbol": "☋", "classical": False, "sect": "neutral", "nature": "node",     "weight": 0.0},
    "Chiron":    {"cn": "凯龙星", "symbol": "⚷", "classical": False, "sect": "neutral", "nature": "minor",    "weight": 0.0},
    "ASC":       {"cn": "上升点", "symbol": "ASC", "classical": False, "sect": "neutral", "nature": "angle",  "weight": 3.0},
    "MC":        {"cn": "天顶",   "symbol": "MC",  "classical": False, "sect": "neutral", "nature": "angle",  "weight": 2.0},
}

CLASSICAL_PLANETS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]
MODERN_PLANETS = CLASSICAL_PLANETS + ["Uranus", "Neptune", "Pluto"]

# 1. 多罗修斯 / 希腊古典三分主星 (Element -> (day_ruler, night_ruler, participating_ruler))
TRIPLICITY_RULERS = {
    "火": ("Sun",    "Jupiter", "Saturn"),
    "土": ("Venus",  "Moon",    "Mars"),
    "风": ("Saturn", "Mercury", "Jupiter"),
    "水": ("Venus",  "Mars",    "Moon"),
}

# 2. 埃及界主星 (Egyptian Terms — Chris Brennan《希腊占星学》标准表)
# 每个星座为 [(结束度数, 守护星), ...]
EGYPTIAN_TERMS = {
    0:  [(6, "Jupiter"), (12, "Venus"),   (20, "Mercury"), (25, "Mars"),    (30, "Saturn")],   # Aries
    1:  [(8, "Venus"),   (14, "Mercury"), (22, "Jupiter"), (27, "Saturn"),  (30, "Mars")],     # Taurus
    2:  [(6, "Mercury"), (12, "Jupiter"), (17, "Venus"),   (24, "Mars"),    (30, "Saturn")],   # Gemini
    3:  [(7, "Mars"),    (13, "Venus"),   (19, "Mercury"), (26, "Jupiter"), (30, "Saturn")],   # Cancer
    4:  [(6, "Jupiter"), (11, "Venus"),   (18, "Saturn"),  (24, "Mercury"), (30, "Mars")],     # Leo
    5:  [(7, "Mercury"), (17, "Venus"),   (21, "Jupiter"), (28, "Mars"),    (30, "Saturn")],   # Virgo
    6:  [(6, "Saturn"),  (14, "Mercury"), (21, "Jupiter"), (28, "Venus"),   (30, "Mars")],     # Libra
    7:  [(7, "Mars"),    (11, "Venus"),   (19, "Mercury"), (24, "Jupiter"), (30, "Saturn")],   # Scorpio
    8:  [(12, "Jupiter"),(17, "Venus"),   (21, "Mercury"), (26, "Saturn"),  (30, "Mars")],     # Sagittarius
    9:  [(7, "Mercury"), (14, "Jupiter"), (22, "Venus"),   (26, "Saturn"),  (30, "Mars")],     # Capricorn
    10: [(7, "Mercury"), (13, "Venus"),   (20, "Jupiter"), (25, "Mars"),    (30, "Saturn")],   # Aquarius
    11: [(12, "Venus"),  (16, "Jupiter"), (19, "Mercury"), (28, "Mars"),    (30, "Saturn")],   # Pisces
}

# 3. 迦勒底面主星 (Chaldean Decans/Faces, 每10°一换，从白羊0°火星开始循环)
CHALDEAN_ORDER = ["Mars", "Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter"]

# 4. Sue Tompkins《占星相位研究》五大主要相位定义
MAJOR_ASPECTS = [
    {"name": "Conjunction", "cn": "合相", "angle": 0,   "symbol": "☌", "nature": "major", "base_orb": 8.0, "score": 0.5},
    {"name": "Opposition",  "cn": "冲相", "angle": 180, "symbol": "☍", "nature": "hard",  "base_orb": 8.0, "score": -1.5},
    {"name": "Square",      "cn": "刑相", "angle": 90,  "symbol": "□", "nature": "hard",  "base_orb": 7.0, "score": -1.5},
    {"name": "Trine",       "cn": "拱相", "angle": 120, "symbol": "△", "nature": "soft",  "base_orb": 7.0, "score": 1.5},
    {"name": "Sextile",     "cn": "六合", "angle": 60,  "symbol": "⚹", "nature": "soft",  "base_orb": 5.0, "score": 1.0},
]

# 5. 法达星限 (Firdaria — Benjamin Dykes / Abu Ma'shar 正统波斯法达，总长 75 年循环)
# 注：依 Dykes《Traditional Astrology for Today》(pp.285-288) 考证，夜生盘南北交点排在火星之后(39-44岁)
FIRDARIA_DAY = [
    ("Sun", 10), ("Venus", 8), ("Mercury", 13), ("Moon", 9),
    ("Saturn", 11), ("Jupiter", 12), ("Mars", 7),
    ("NorthNode", 3), ("SouthNode", 2),
]
FIRDARIA_NIGHT = [
    ("Moon", 9), ("Saturn", 11), ("Jupiter", 12), ("Mars", 7),
    ("NorthNode", 3), ("SouthNode", 2),
    ("Sun", 10), ("Venus", 8), ("Mercury", 13),
]
FIRDARIA_NIGHT_BONATTI = [
    ("Moon", 9), ("Saturn", 11), ("Jupiter", 12), ("Mars", 7),
    ("Sun", 10), ("Venus", 8), ("Mercury", 13),
    ("NorthNode", 3), ("SouthNode", 2),
]
FIRDARIA_SUB_ORDER = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]

# 6. 十二宫主题含义（古典 + 现代双核）
HOUSE_THEMES = {
    1:  {"name": "命宫",   "type": "始宫(强)", "keywords": "自我、身体、人生主赛道、重大身份转折"},
    2:  {"name": "财帛宫", "type": "续宫(中)", "keywords": "正财、现金流、储蓄、个人资产与赚钱能力"},
    3:  {"name": "兄弟宫", "type": "果宫(弱)", "keywords": "沟通、学习、短途出行、合约与同辈关系"},
    4:  {"name": "田宅宫", "type": "始宫(强)", "keywords": "家庭、房产、根基、内心安全感与父母"},
    5:  {"name": "子女宫", "type": "续宫(中)", "keywords": "恋爱、享乐、投机投资、创意才华与子女"},
    6:  {"name": "奴仆宫", "type": "果宫(弱)", "keywords": "日常工作、健康作息、劳碌、下属与服务"},
    7:  {"name": "夫妻宫", "type": "始宫(强)", "keywords": "婚姻、伴侣、深度合伙、公开竞争与契约"},
    8:  {"name": "疾厄宫", "type": "续宫(中)", "keywords": "偏财/他人钱财、债务、税务、危机与蜕变"},
    9:  {"name": "迁移宫", "type": "果宫(弱)", "keywords": "远行、出国、高等教育、格局视野与法务"},
    10: {"name": "官禄宫", "type": "始宫(强)", "keywords": "事业高度、社会地位、名声、权威与成就"},
    11: {"name": "福德宫", "type": "续宫(中)", "keywords": "人脉圈层、贵人、团体收益、理想与大财库"},
    12: {"name": "玄秘宫", "type": "果宫(弱)", "keywords": "隐忧、暗耗、独处沉淀、潜意识与幕后布局"},
}

# 7. 中国及常见海外城市经纬度与标准时区 (lat, lon, tz_hours)
CITY_COORDS = {
    "北京": (39.90, 116.40, 8.0),   "天津": (39.13, 117.20, 8.0),
    "上海": (31.23, 121.47, 8.0),   "重庆": (29.56, 106.55, 8.0),
    "广州": (23.13, 113.26, 8.0),   "深圳": (22.54, 114.06, 8.0),
    "杭州": (30.27, 120.15, 8.0),   "南京": (32.06, 118.80, 8.0),
    "武汉": (30.59, 114.30, 8.0),   "成都": (30.57, 104.07, 8.0),
    "西安": (34.34, 108.94, 8.0),   "沈阳": (41.80, 123.43, 8.0),
    "长春": (43.82, 125.32, 8.0),   "哈尔滨": (45.80, 126.66, 8.0),
    "济南": (36.65, 117.00, 8.0),   "郑州": (34.75, 113.63, 8.0),
    "长沙": (28.23, 112.94, 8.0),   "湘潭": (27.83, 112.91, 8.0),
    "株洲": (27.83, 113.13, 8.0),   "衡阳": (26.89, 112.60, 8.0),
    "岳阳": (29.36, 113.13, 8.0),   "常德": (29.03, 111.69, 8.0),
    "南昌": (28.68, 115.86, 8.0),   "福州": (26.07, 119.30, 8.0),
    "合肥": (31.82, 117.28, 8.0),   "海口": (20.04, 110.33, 8.0),
    "南宁": (22.82, 108.33, 8.0),   "贵阳": (26.65, 106.71, 8.0),
    "昆明": (25.04, 102.71, 8.0),   "拉萨": (29.65, 91.13, 8.0),
    "兰州": (36.06, 103.82, 8.0),   "西宁": (36.62, 101.78, 8.0),
    "银川": (38.49, 106.27, 8.0),   "乌鲁木齐": (43.83, 87.62, 8.0),
    "呼和浩特": (40.84, 111.67, 8.0), "台北": (25.03, 121.50, 8.0),
    "香港": (22.32, 114.17, 8.0),   "澳门": (22.20, 113.54, 8.0),
    "苏州": (31.30, 120.58, 8.0),   "青岛": (36.07, 120.38, 8.0),
    "大连": (38.91, 121.62, 8.0),   "宁波": (29.87, 121.55, 8.0),
    "厦门": (24.48, 118.09, 8.0),   "太原": (37.87, 112.55, 8.0),
    "石家庄": (38.04, 114.51, 8.0), "无锡": (31.49, 120.31, 8.0),
    "温州": (28.00, 120.70, 8.0),   "佛山": (23.02, 113.12, 8.0),
    "东莞": (23.02, 113.75, 8.0),   "珠海": (22.27, 113.58, 8.0),
    "中山": (22.52, 113.39, 8.0),   "惠州": (23.11, 114.42, 8.0),
    "烟台": (37.46, 121.45, 8.0),   "桂林": (25.27, 110.29, 8.0),
    "三亚": (18.25, 109.51, 8.0),   "洛阳": (34.62, 112.45, 8.0),
    "徐州": (34.20, 117.28, 8.0),   "泉州": (24.87, 118.68, 8.0),
    "遵义": (27.73, 106.93, 8.0),   "安顺": (26.25, 105.95, 8.0),
    "毕节": (27.30, 105.29, 8.0),   "六盘水": (26.59, 104.83, 8.0),
    # 常见海外城市
    "东京": (35.68, 139.69, 9.0),   "新加坡": (1.35, 103.82, 8.0),
    "悉尼": (-33.87, 151.21, 10.0), "伦敦": (51.51, -0.13, 0.0),
    "纽约": (40.71, -74.01, -5.0),  "洛杉矶": (34.05, -118.24, -8.0),
    "多伦多": (43.65, -79.38, -5.0), "温哥华": (49.28, -123.12, -8.0),
    "巴黎": (48.86, 2.35, 1.0),     "柏林": (52.52, 13.40, 1.0),
}

# 海外城市对应的 IANA 标准时区（用于自动精确解算欧美澳历史夏令时 DST）
CITY_IANA_TZ = {
    "东京": "Asia/Tokyo",
    "新加坡": "Asia/Singapore",
    "悉尼": "Australia/Sydney",
    "伦敦": "Europe/London",
    "纽约": "America/New_York",
    "洛杉矶": "America/Los_Angeles",
    "多伦多": "America/Toronto",
    "温哥华": "America/Vancouver",
    "巴黎": "Europe/Paris",
    "柏林": "Europe/Berlin",
}
