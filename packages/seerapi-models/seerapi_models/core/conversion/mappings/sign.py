"""API 映射与转换契约。"""

from seerapi_models.effect.sign import Sign, SignORM, SignSubitem, SignSubitemORM

from ..plans import ConversionPlan, Relation
from ..registry import register
from ..state import convert_many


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


register(
    SignORM, plan=ConversionPlan(relations=(Relation('subitems'),)), build=convert_sign
)


register(SignSubitemORM, SignSubitem)
