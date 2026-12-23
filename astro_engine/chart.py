# -*- coding: utf-8 -*-
"""
西方占星核心门面 (AstroChart v1.0)
整合：天文排盘 + 古典尊贵与昼夜盘 + 四元素三模式 + 现代相位与格局 + 三重推运 (法达/小限/行运)
"""

from datetime import datetime
from .constants import SIGNS, PLANET_META, CLASSICAL_PLANETS, HOUSE_THEMES
from .ephemeris import compute_natal_positions
from .dignities import (
    evaluate_essential_dignity,
    evaluate_accidental_dignity,
    format_total_dignity_status,
    analyze_sect,
    analyze_elements_modalities,
)
from .aspects import compute_aspects, detect_aspect_patterns
from .predictive import evaluate_astro_year


class AstroChart:
    def __init__(
        self,
        year: int,
        month: int,
        day: int,
        hour: int,
        minute: int = 0,
        city: str = "贵阳",
        lat: float = None,
        lon: float = None,
        tz_hours: float = None,
    ):
        self.birth_dt = datetime(year, month, day, hour, minute)
        self.raw = compute_natal_positions(self.birth_dt, city=city, lat=lat, lon=lon, tz_hours=tz_hours)
        self.is_day_chart = self.raw["is_day_chart"]
        self.sect = analyze_sect(self.is_day_chart)

        # 古典先天 + 后天尊贵打分
        sun_lon = self.raw["planets"]["Sun"]["lon"]
        self.dignities = {}
        for p in CLASSICAL_PLANETS:
            pdata = self.raw["planets"][p]
            exact_deg = pdata["lon"] - pdata["sign_idx"] * 30.0
            ess = evaluate_essential_dignity(p, pdata["sign_idx"], exact_deg, self.is_day_chart, self.raw["planets"])
            acc = evaluate_accidental_dignity(p, pdata, sun_lon, self.raw["planets"])
            tot = ess["score"] + acc["score"]
            self.dignities[p] = {
                "planet_cn": PLANET_META[p]["cn"],
                "essential_score": ess["score"],
                "essential_tags": ess["tags"],
                "essential_status": ess["status"],
                "accidental_score": acc["score"],
                "accidental_tags": acc["tags"],
                "total_score": tot,
                "status": format_total_dignity_status(tot),
            }

        self.raw["dignities"] = self.dignities

        # 命主星 (Chart Ruler — 上升星座古典守护星)
        asc_sign = SIGNS[self.raw["asc"]["sign_idx"]]
        self.chart_ruler = asc_sign["ruler"]
        self.chart_ruler_cn = PLANET_META[self.chart_ruler]["cn"]

        # 四元素与三模式
        self.elements_modalities = analyze_elements_modalities(
            self.raw["planets"], self.raw["asc"]["sign_idx"], self.raw["mc"]["sign_idx"]
        )

        # 相位与格局
        self.aspects = compute_aspects(
            self.raw["planets"], self.raw["asc"]["lon"], self.raw["mc"]["lon"]
        )
        self.patterns = detect_aspect_patterns(self.aspects)

    def predict_year(self, target_year: int) -> dict:
        return evaluate_astro_year(self.raw, self.birth_dt, target_year)

    def to_dict(self) -> dict:
        return {
            "meta": {
                "local_time": self.raw["local_time"],
                "utc_time": self.raw["utc_time"],
                "is_china_dst": self.raw["is_china_dst"],
                "city": self.raw["city"],
                "lat": self.raw["lat"],
                "lon": self.raw["lon"],
                "is_day_chart": self.is_day_chart,
                "chart_ruler": self.chart_ruler,
                "chart_ruler_cn": self.chart_ruler_cn,
            },
            "sect": self.sect,
            "asc": self.raw["asc"],
            "mc": self.raw["mc"],
            "planets": self.raw["planets"],
            "lots": self.raw["lots"],
            "cusps_placidus": self.raw["cusps_placidus"],
            "cusps_whole": self.raw["cusps_whole"],
            "dignities": self.dignities,
            "elements_modalities": self.elements_modalities,
            "aspects": self.aspects,
            "patterns": self.patterns,
        }
