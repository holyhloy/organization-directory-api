from math import radians, sin, cos, sqrt, asin

EARTH_RADIUS_M = 6371000.0  # в метрах

def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Возвращает расстояние в метрах между двумя точками (lat, lon) по Haversine.
    """
    lat1_r, lon1_r, lat2_r, lon2_r = map(radians, (lat1, lon1, lat2, lon2))
    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r
    a = sin(dlat / 2) ** 2 + cos(lat1_r) * cos(lat2_r) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return EARTH_RADIUS_M * c


def bbox_for_radius(lat: float, lng: float, radius_m: float) -> tuple[float, float, float, float]:
    """
    Возвращает bbox (min_lat, min_lng, max_lat, max_lng) вокруг точки (lat,lng) для радиуса radius_m.
    Приближённый (не использует ellipsoid), но хорош для предварительной фильтрации.
    """
    # 1 градус широты примерно 111320 метров
    lat_deg = radius_m / 111320.0
    # 1 градус долготы зависит от широты
    from math import cos, radians
    lng_deg = radius_m / (111320.0 * max(0.000001, abs(cos(radians(lat)))))

    return (lat - lat_deg, lng - lng_deg, lat + lat_deg, lng + lng_deg)
