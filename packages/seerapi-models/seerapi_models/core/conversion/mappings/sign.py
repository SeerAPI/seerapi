"""API 映射与转换契约。"""

from seerapi_models.effect.sign import Sign, SignORM, SignSubitem, SignSubitemORM

from ..plans import ConversionPlan, Relation
from ..registry import register
from ..state import convert_many


@register(
    SignORM,
    ConversionPlan(
        relations=(Relation('subitems'),),
    ),
)
def convert_sign(source: SignORM) -> 'Sign':
    return Sign(
        icon_path=source.icon_path,
        id=source.id,
        name=source.name,
        desc=source.desc,
        sort=source.sort,
        is_show_num=source.is_show_num,
        num_des=source.num_des,
        subitems={
            item.subitem_id: item
            for item in convert_many(source.subitems, source, 'subitems')
        },
    )


@register(SignSubitemORM)
def convert_sign_subitem(source: SignSubitemORM) -> 'SignSubitem':
    return SignSubitem(
        sign_id=source.sign_id,
        swf_icon_path=source.swf_icon_path,
        icon_path=source.icon_path,
        subitem_id=source.subitem_id,
        name=source.name,
        desc=source.desc,
        icon_subid=source.icon_subid,
    )
