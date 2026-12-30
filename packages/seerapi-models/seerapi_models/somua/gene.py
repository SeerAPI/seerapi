from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from seerapi_models.items import Item, ItemORM


class SomuaGeneBase(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='苏摩育成基因 ID（对应新版 SomuaGeneConfig.id，1~15）',
    )
    name: str = Field(
        description='苏摩基因名称（如可爱、正义、黑色、宝宝、突变、原始）'
    )
    rarity: int = Field(
        description='基因稀有度等级：0 为不可通过食物喂养获得的特殊基因，1 为常规颜色基因，3 为稀有特质基因'
    )
    sort: int = Field(
        description='喂养界面中对应食物的展示排序权重，数值越小越靠前；0 表示无对应食物、不在喂养列表展示'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_gene'


class SomuaGene(
    SomuaGeneBase,
    BaseAPIResource,
    summary='苏摩基因',
    group=ResourceGroup.SOMUA,
):
    """苏摩幼年与少年期养成所使用的基因定义及对应喂养食物关联。

    数据以新版 `SomuaGeneConfig` 为准（13=宝宝、14=突变、15=原始），与早期旧表 `dangoGene` 的 13~15 号顺序不同。
    """

    food_item: ResourceRef['Item'] | None = Field(
        default=None,
        description='喂养可获得该基因的食物道具；不可通过食物获得的基因（如突变、原始）为 null',
    )


class SomuaGeneORM(SomuaGeneBase, table=True):
    food_item_id: int | None = Field(default=None, foreign_key='item.id', index=True)
    food_item: Optional['ItemORM'] = Relationship()
