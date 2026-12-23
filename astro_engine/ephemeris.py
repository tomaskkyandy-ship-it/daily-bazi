# -*- coding: utf-8 -*-
"""
高精度天文星历与宫位计算模块 (NASA JPL DE421 via Skyfield)
- 数据文件 de421.bsp 存放于 %LOCALAPPDATA%\bazi_astro\，零污染云同步盘
- 回归黄道 (Tropical Zodiac, True-of-Date Ecliptic)，精度 < 0.01°
- 自动复用 bazi_engine 的 1986-1991 中国历史夏令时检测
- 同时计算 Whole Sign (古典整宫制) 与 Placidus (现代普拉西德制) 两套 12 宫宫头
"""

import math
import os
import zoneinfo
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from skyfield.api import Loader, wgs84

try:
    from bazi_engine.core.solar_time import is_in_china_dst, CITY_LONGITUDES, CITY_STANDARD_MERIDIANS
except ImportError:
    CITY_LONGITUDES = {"贵阳": 106.71}
    CITY_STANDARD_MERIDIANS = {"贵阳": 120.0}

    def is_in_china_dst(dt_local: datetime) -> bool:
        return False
from .constants import SIGNS, CITY_COORDS, CITY_IANA_TZ

_SKYFIELD_BODIES = {
    "Sun":     "sun",
    "Moon":    "moon",
    "Mercury": "mercury",
    "Venus":   "venus",
    "Mars":    "mars",
    "Jupiter": "jupiter barycenter",
    "Saturn":  "saturn barycenter",
    "Uranus":  "uranus barycenter",
    "Neptune": "neptune barycenter",
    "Pluto":   "pluto barycenter",
}


def _ephem_dir() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    path = os.path.join(base, "bazi_astro")
    os.makedirs(path, exist_ok=True)
    return path


@lru_cache(maxsize=1)
def _get_ephem():
    loader = Loader(_ephem_dir())
    ts = loader.timescale()
    eph = loader("de421.bsp")
    return ts, eph


def resolve_location_ex(city: str = "贵阳", lat: float = None, lon: float = None, tz_hours: float = None) -> tuple[float, float, float, str | None, bool]:
    """解析城市经纬度、标准时区偏移、IANA 时区及是否发生未知城市回退"""
    clean_city = (city or "贵阳").strip()
    if clean_city.endswith("市") and len(clean_city) > 2:
        clean_city = clean_city[:-1]
    if lat is not None and lon is not None:
        return float(lat), float(lon), float(tz_hours if tz_hours is not None else 8.0), None, False
    if clean_city in CITY_COORDS:
        c_lat, c_lon, c_tz = CITY_COORDS[clean_city]
        iana = CITY_IANA_TZ.get(clean_city) if tz_hours is None else None
        return c_lat, c_lon, float(tz_hours if tz_hours is not None else c_tz), iana, False
    if clean_city in CITY_LONGITUDES:
        c_lon = CITY_LONGITUDES[clean_city]
        c_mer = CITY_STANDARD_MERIDIANS.get(clean_city, 120.0)
        c_tz = round(c_mer / 15.0, 2)
        return 30.0, float(c_lon), float(tz_hours if tz_hours is not None else c_tz), CITY_IANA_TZ.get(clean_city), False
    return 26.65, 106.71, float(tz_hours if tz_hours is not None else 8.0), None, True


def resolve_location(city: str = "贵阳", lat: float = None, lon: float = None, tz_hours: float = None) -> tuple[float, float, float]:
    """解析城市经纬度与标准时区偏移"""
    c_lat, c_lon, c_tz, _, _ = resolve_location_ex(city, lat, lon, tz_hours)
    return c_lat, c_lon, c_tz


def local_to_utc(dt_local: datetime, tz_hours: float = 8.0, auto_china_dst: bool = True, iana_tz: str = None) -> tuple[datetime, bool]:
    """本地钟表时间转 UTC（自动处理 1986–1991 中国历史夏令时及海外 IANA 夏令时）"""
    if iana_tz:
        try:
            zi = zoneinfo.ZoneInfo(iana_tz)
            aware = dt_local.replace(tzinfo=zi)
            utc_dt = aware.astimezone(timezone.utc).replace(tzinfo=None)
            dst_sec = aware.dst().total_seconds() if aware.dst() else 0.0
            return utc_dt, bool(dst_sec != 0.0)
        except Exception:
            pass
    dst_applied = False
    offset = tz_hours
    if auto_china_dst and abs(tz_hours - 8.0) < 0.01 and is_in_china_dst(dt_local):
        dst_applied = True
        offset += 1.0  # 夏令时拨快1小时，转 UTC 需多减 1 小时
    utc_dt = dt_local - timedelta(hours=offset)
    return utc_dt, dst_applied


def _norm360(deg: float) -> float:
    return deg % 360.0


def _julian_day(utc_dt: datetime) -> float:
    y = utc_dt.year
    m = utc_dt.month
    d = utc_dt.day + (utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0) / 24.0
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5


def _mean_obliquity_deg(jd: float) -> float:
    """IAU 黄赤交角 (度)"""
    t = (jd - 2451545.0) / 36525.0
    sec = 21.448 - 46.8150 * t - 0.00059 * t * t + 0.001813 * t * t * t
    return 23.0 + 26.0 / 60.0 + sec / 3600.0


def _gmst_deg(jd: float) -> float:
    """格林威治平恒星时 (度)"""
    t = (jd - 2451545.0) / 36525.0
    gmst = (
        280.46061837
        + 360.98564736629 * (jd - 2451545.0)
        + 0.000387933 * t * t
        - (t * t * t) / 38710000.0
    )
    return _norm360(gmst)


def _mean_north_node_lon(jd: float) -> float:
    """Jean Meeus 精密月球平北交点黄经 (度)"""
    t = (jd - 2451545.0) / 36525.0
    omega = (
        125.04452
        - 1934.136261 * t
        + 0.0020708 * t * t
        + (t * t * t) / 450000.0
    )
    return _norm360(omega)


def _calc_mc_asc(ramc_deg: float, eps_deg: float, lat_deg: float) -> tuple[float, float]:
    """由地方恒星时 RAMC、黄赤交角 eps、地理纬度 lat 精确计算 MC 与 ASC 黄经"""
    ramc = math.radians(ramc_deg)
    eps = math.radians(eps_deg)
    lat = math.radians(lat_deg)

    # MC: tan(MC) = tan(RAMC) / cos(eps)
    mc = math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps)))
    mc = _norm360(mc)

    # ASC: atan2(cos(RAMC), -(sin(RAMC)*cos(eps) + tan(lat)*sin(eps)))
    asc = math.degrees(
        math.atan2(
            math.cos(ramc),
            -(math.sin(ramc) * math.cos(eps) + math.tan(lat) * math.sin(eps)),
        )
    )
    asc = _norm360(asc)
    return mc, asc


def _placidus_cusp(ramc_deg: float, eps_deg: float, lat_deg: float, house_num: int) -> float:
    """
    Placidus 普拉西德制中间宫头精确迭代求解 (11, 12, 2, 3 宫；其余由对称轴给出)
    """
    eps = math.radians(eps_deg)
    lat = math.radians(lat_deg)
    tan_lat = math.tan(lat)

    # 宫位参数: (offset from RAMC in deg, fraction of semi-arc, is_nocturnal)
    cfg = {
        11: (30.0,  1.0 / 3.0, False),
        12: (60.0,  2.0 / 3.0, False),
        2:  (120.0, 2.0 / 3.0, True),
        3:  (150.0, 1.0 / 3.0, True),
    }
    offset, frac, is_noc = cfg[house_num]
    ra = math.radians(_norm360(ramc_deg + offset))

    for _ in range(25):
        # 由赤经近似求黄经，再求赤纬
        lon = math.atan2(math.sin(ra), math.cos(ra) * math.cos(eps))
        sin_dec = math.sin(lon) * math.sin(eps)
        dec = math.asin(max(-0.9999, min(0.9999, sin_dec)))
        val = max(-0.9999, min(0.9999, math.tan(dec) * tan_lat))
        ad = math.asin(val)  # 升差
        if not is_noc:
            sa = math.pi / 2.0 + ad  # 昼半弧
            ra_new = math.radians(ramc_deg) + frac * sa
        else:
            sa = math.pi / 2.0 - ad  # 夜半弧
            ra_new = math.radians(ramc_deg) + math.pi - frac * sa
        if abs(ra_new - ra) < 1e-7:
            ra = ra_new
            break
        ra = ra_new

    lon_deg = _norm360(math.degrees(math.atan2(math.sin(ra), math.cos(ra) * math.cos(eps))))
    return lon_deg


def calc_placidus_houses(ramc_deg: float, eps_deg: float, lat_deg: float) -> tuple[list[float], float, float]:
    """返回 12 宫宫头列表 [H1..H12], ASC, MC"""
    mc, asc = _calc_mc_asc(ramc_deg, eps_deg, lat_deg)
    ic = _norm360(mc + 180.0)
    dsc = _norm360(asc + 180.0)

    # 极地地区回退到等宫制
    if abs(lat_deg) > 66.0:
        cusps = [_norm360(asc + i * 30.0) for i in range(12)]
        return cusps, asc, mc

    h11 = _placidus_cusp(ramc_deg, eps_deg, lat_deg, 11)
    h12 = _placidus_cusp(ramc_deg, eps_deg, lat_deg, 12)
    h2 = _placidus_cusp(ramc_deg, eps_deg, lat_deg, 2)
    h3 = _placidus_cusp(ramc_deg, eps_deg, lat_deg, 3)

    cusps = [
        asc,                 # 1
        h2,                  # 2
        h3,                  # 3
        ic,                  # 4
        _norm360(h11 + 180), # 5
        _norm360(h12 + 180), # 6
        dsc,                 # 7
        _norm360(h2 + 180),  # 8
        _norm360(h3 + 180),  # 9
        mc,                  # 10
        h11,                 # 11
        h12,                 # 12
    ]
    return cusps, asc, mc


def _house_of_lon_placidus(lon: float, cusps: list[float]) -> int:
    lon = _norm360(lon)
    for i in range(12):
        c1 = cusps[i]
        c2 = cusps[(i + 1) % 12]
        if c1 < c2:
            if c1 <= lon < c2:
                return i + 1
        else:
            if lon >= c1 or lon < c2:
                return i + 1
    return 1


def _house_of_lon_whole(lon: float, asc_sign_idx: int) -> int:
    sign_idx = int(_norm360(lon) // 30)
    return ((sign_idx - asc_sign_idx) % 12) + 1


def format_sign_deg(lon: float) -> dict:
    lon = _norm360(lon)
    sign_idx = min(11, int(lon // 30))
    deg = lon - sign_idx * 30.0
    d_int = int(deg)
    m_int = int((deg - d_int) * 60)
    s = SIGNS[sign_idx]
    return {
        "lon": round(lon, 4),
        "sign_idx": sign_idx,
        "sign_cn": s["cn"],
        "sign_short": s["short"],
        "sign_symbol": s["symbol"],
        "deg_in_sign": round(min(29.9999, deg), 4),
        "text": f"{s['cn']} {d_int:02d}°{m_int:02d}'",
    }


def _guard_de421_utc(utc_dt: datetime) -> None:
    if utc_dt < datetime(1899, 8, 1) or utc_dt > datetime(2053, 10, 1):
        raise ValueError(f"当前 DE421 星历支持公历 1900–2053 年区间（请求 UTC: {utc_dt:%Y-%m-%d}）")


def compute_planet_longitudes_utc(utc_dt: datetime, bodies: list[str] = None) -> dict:
    """
    计算指定 UTC 时刻的行星回归黄道经度与瞬时日速度（采用 ±30 分钟中心差分消除顺逆行留点相位滞后）
    """
    _guard_de421_utc(utc_dt)
    ts, eph = _get_ephem()
    earth = eph["earth"]
    t0 = ts.utc(utc_dt.year, utc_dt.month, utc_dt.day, utc_dt.hour, utc_dt.minute, utc_dt.second)
    dt_m = utc_dt - timedelta(minutes=30)
    dt_p = utc_dt + timedelta(minutes=30)
    tm = ts.utc(dt_m.year, dt_m.month, dt_m.day, dt_m.hour, dt_m.minute, dt_m.second)
    tp = ts.utc(dt_p.year, dt_p.month, dt_p.day, dt_p.hour, dt_p.minute, dt_p.second)

    target_bodies = bodies or list(_SKYFIELD_BODIES.keys())
    out = {}
    for name in target_bodies:
        if name not in _SKYFIELD_BODIES:
            continue
        body = eph[_SKYFIELD_BODIES[name]]
        _, lon0, _ = earth.at(t0).observe(body).apparent().ecliptic_latlon(epoch="date")
        _, lon_m, _ = earth.at(tm).observe(body).apparent().ecliptic_latlon(epoch="date")
        _, lon_p, _ = earth.at(tp).observe(body).apparent().ecliptic_latlon(epoch="date")
        l0 = float(_norm360(lon0.degrees))
        lm = float(_norm360(lon_m.degrees))
        lp = float(_norm360(lon_p.degrees))
        diff = float((lp - lm + 180.0) % 360.0 - 180.0)
        speed_day = diff * 24.0  # 1小时跨度 * 24 = 瞬时每日速度
        out[name] = {
            "lon": round(l0, 4),
            "exact_lon": l0,
            "speed": round(speed_day, 4),
            "retrograde": bool(speed_day < 0),
        }
    return out


def compute_year_planet_series_utc(target_year: int, bodies: list[str], step_days: int = 10) -> list[tuple[datetime, dict]]:
    """向量化批量计算某年外行星黄经序列（默认每 10 天一采样，耗时 < 3ms，彻底消除木土行运漏检）"""
    start_dt = max(datetime(1899, 8, 2, 4, 0), datetime(target_year, 1, 1, 4, 0))
    end_dt = min(datetime(2053, 10, 1, 4, 0), datetime(target_year, 12, 31, 4, 0))
    if start_dt > end_dt:
        return []
    dts = []
    cur = start_dt
    while cur <= end_dt:
        dts.append(cur)
        cur += timedelta(days=step_days)
    if dts[-1].month != 12 or dts[-1].day < 25:
        if end_dt not in dts:
            dts.append(end_dt)

    ts, eph = _get_ephem()
    earth = eph["earth"]
    t_vec = ts.utc(
        [d.year for d in dts],
        [d.month for d in dts],
        [d.day for d in dts],
        [d.hour for d in dts],
    )
    body_lons = {}
    for name in bodies:
        if name not in _SKYFIELD_BODIES:
            continue
        _, lons, _ = earth.at(t_vec).observe(eph[_SKYFIELD_BODIES[name]]).apparent().ecliptic_latlon(epoch="date")
        body_lons[name] = [float(_norm360(x)) for x in lons.degrees]

    series = []
    for idx, d in enumerate(dts):
        snap = {name: {"lon": body_lons[name][idx]} for name in body_lons}
        series.append((d, snap))
    return series


def compute_natal_positions(
    dt_local: datetime,
    city: str = "贵阳",
    lat: float = None,
    lon: float = None,
    tz_hours: float = None,
) -> dict:
    """
    计算完整本命星盘原始天文数据（真恒星时 GAST + 真黄赤交角章动 + 真实太阳地平高度昼夜判定）
    """
    lat_val, lon_val, tz_val, iana_tz, fallback_used = resolve_location_ex(city, lat, lon, tz_hours)
    utc_dt, dst_applied = local_to_utc(dt_local, tz_val, auto_china_dst=True, iana_tz=iana_tz)
    _guard_de421_utc(utc_dt)
    jd = _julian_day(utc_dt)

    ts, eph = _get_ephem()
    t0 = ts.utc(utc_dt.year, utc_dt.month, utc_dt.day, utc_dt.hour, utc_dt.minute, utc_dt.second)
    _, deps_rad = t0._nutation_angles_radians
    eps = _mean_obliquity_deg(jd) + math.degrees(float(deps_rad))
    gast_deg = _norm360(float(t0.gast) * 15.0)
    ramc = _norm360(gast_deg + lon_val)

    cusps_placidus, asc_lon, mc_lon = calc_placidus_houses(ramc, eps, lat_val)
    asc_info = format_sign_deg(asc_lon)
    mc_info = format_sign_deg(mc_lon)
    asc_sign_idx = asc_info["sign_idx"]
    cusps_whole = [_norm360(asc_sign_idx * 30.0 + i * 30.0) for i in range(12)]

    raw_planets = compute_planet_longitudes_utc(utc_dt)

    # 加入南北交点（平交点）
    nn_lon = _mean_north_node_lon(jd)
    sn_lon = _norm360(nn_lon + 180.0)
    raw_planets["NorthNode"] = {"lon": round(nn_lon, 4), "exact_lon": nn_lon, "speed": -0.053, "retrograde": True}
    raw_planets["SouthNode"] = {"lon": round(sn_lon, 4), "exact_lon": sn_lon, "speed": -0.053, "retrograde": True}

    # 判定昼夜盘 (Sect): 以观测地太阳真实几何地平高度角 >= 0° 为准（兼容极地与贴地平线边界）
    observer = eph["earth"] + wgs84.latlon(lat_val, lon_val)
    sun_alt, _, _ = observer.at(t0).observe(eph["sun"]).apparent().altaz()
    is_day_chart = bool(float(sun_alt.degrees) >= 0.0)

    # 组装每颗星完整信息（使用未舍入 exact_lon 判定宫位与界/面边界）
    planets = {}
    for p_name, p_raw in raw_planets.items():
        exact_lon = p_raw.get("exact_lon", p_raw["lon"])
        info = format_sign_deg(exact_lon)
        info["speed"] = p_raw["speed"]
        info["retrograde"] = p_raw["retrograde"]
        info["house_placidus"] = _house_of_lon_placidus(exact_lon, cusps_placidus)
        info["house_whole"] = _house_of_lon_whole(exact_lon, asc_sign_idx)
        planets[p_name] = info

    # 计算希腊点：福点 (Lot of Fortune) 与 精神点 (Lot of Spirit)
    sun_lon = raw_planets["Sun"]["exact_lon"]
    moon_lon = raw_planets["Moon"]["exact_lon"]
    if is_day_chart:
        fortune_lon = _norm360(asc_lon + moon_lon - sun_lon)
        spirit_lon = _norm360(asc_lon + sun_lon - moon_lon)
    else:
        fortune_lon = _norm360(asc_lon + sun_lon - moon_lon)
        spirit_lon = _norm360(asc_lon + moon_lon - sun_lon)

    fortune_info = format_sign_deg(fortune_lon)
    fortune_info["house_placidus"] = _house_of_lon_placidus(fortune_lon, cusps_placidus)
    fortune_info["house_whole"] = _house_of_lon_whole(fortune_lon, asc_sign_idx)

    spirit_info = format_sign_deg(spirit_lon)
    spirit_info["house_placidus"] = _house_of_lon_placidus(spirit_lon, cusps_placidus)
    spirit_info["house_whole"] = _house_of_lon_whole(spirit_lon, asc_sign_idx)

    resolved_city = f"{city}(未收录·默认贵阳)" if fallback_used else city
    return {
        "local_time": dt_local.strftime("%Y-%m-%d %H:%M"),
        "utc_time": utc_dt.strftime("%Y-%m-%d %H:%M"),
        "is_china_dst": dst_applied,
        "city": resolved_city,
        "location_fallback": fallback_used,
        "lat": lat_val,
        "lon": lon_val,
        "tz_hours": tz_val,
        "jd": round(jd, 6),
        "is_day_chart": is_day_chart,
        "sun_altitude_deg": round(float(sun_alt.degrees), 3),
        "asc": asc_info,
        "mc": mc_info,
        "cusps_placidus": [format_sign_deg(c) for c in cusps_placidus],
        "cusps_whole": [format_sign_deg(c) for c in cusps_whole],
        "planets": planets,
        "lots": {
            "Fortune": fortune_info,
            "Spirit": spirit_info,
        },
    }
