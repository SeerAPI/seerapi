"""API 映射与转换契约。"""

from seerapi_models.peak import PeakSeason, PeakSeasonORM

from ..registry import register


@register(PeakSeasonORM)
def convert_peak_season(source: PeakSeasonORM) -> 'PeakSeason':
    return PeakSeason(
        id=source.id,
        start_time=source.start_time,
        end_time=source.end_time,
    )
