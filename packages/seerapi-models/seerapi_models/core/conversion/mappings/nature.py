"""API 映射与转换契约。"""

from seerapi_models.pet.nature import Nature, NatureORM

from ..plans import ConversionPlan, Relation
from ..registry import register
from ..state import convert_model


def convert_nature(source: NatureORM) -> 'Nature':
    return Nature(
        id=source.id,
        name=source.name,
        des=source.des,
        des2=source.des2,
        attributes=convert_model(source.attributes, source, 'attributes'),
    )


register(
    NatureORM,
    plan=ConversionPlan(relations=(Relation('attributes'),)),
    build=convert_nature,
)
