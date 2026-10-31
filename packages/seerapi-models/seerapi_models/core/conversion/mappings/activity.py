"""API 映射与转换契约。"""

from seerapi_models.activity import Activity, ActivityORM

from ..registry import register


@register(ActivityORM)
def convert_activity(source: ActivityORM) -> 'Activity':
    return Activity(
        id=source.id,
        name=source.name,
        start_time=source.start_time,
        end_time=source.end_time,
        is_show=source.is_show,
        sort_order=source.sort_order,
        type_id=source.type_id,
    )
