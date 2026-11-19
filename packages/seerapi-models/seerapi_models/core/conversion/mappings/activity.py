"""API 映射与转换契约。"""

from seerapi_models.activity import Activity, ActivityORM

from ..registry import register

register(ActivityORM, Activity)
