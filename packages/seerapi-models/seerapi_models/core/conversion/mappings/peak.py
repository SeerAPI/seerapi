"""API 映射与转换契约。"""

from seerapi_models.peak import PeakSeason, PeakSeasonORM

from ..registry import register

register(PeakSeasonORM, PeakSeason)
