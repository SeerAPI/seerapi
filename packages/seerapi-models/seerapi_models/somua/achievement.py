from sqlmodel import Field, Relationship

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField


class SomuaAchievementType(BaseResModel):
    """苏摩徽章成就 API 中内嵌的成就分类。"""

    id: int = Field(
        primary_key=True,
        description='苏摩成就分类编号：1=基因血统，2=世代传承，3=累计胜场，4=累计败场，5=无伤胜场，6=好感度，7=累计结合',
    )
    name: str = Field(description='苏摩成就分类名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_achievement_type'


class SomuaAchievementTypeORM(SomuaAchievementType, table=True):
    achievements: list['SomuaAchievementORM'] = Relationship(back_populates='type')


class SomuaAchievementBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.SOMUA_ACHIEVEMENT_ICON.template(),
        description='苏摩徽章图标相对路径',
    )

    id: int = Field(
        primary_key=True,
        description='苏摩徽章成就 ID（独立于赛尔号主成就系统）',
    )
    name: str = Field(description='苏摩徽章成就名称')
    desc: str = Field(description='苏摩徽章成就解锁条件描述')
    condition: int = Field(
        description='成就解锁条件目标值（具体度量维度由 type 决定，如胜场数、世代下限或好感度阈值）'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_achievement'


class SomuaAchievement(
    SomuaAchievementBase,
    BaseAPIResource,
    summary='苏摩成就',
    group=ResourceGroup.SOMUA,
):
    """苏摩个体可解锁并佩戴的专属徽章成就资源（独立于游戏主成就系统 `Achievement`）。"""

    type: SomuaAchievementType = Field(description='成就所属分类')


class SomuaAchievementORM(SomuaAchievementBase, table=True):
    type_id: int = Field(foreign_key='somua_achievement_type.id', index=True)
    type: 'SomuaAchievementTypeORM' = Relationship(back_populates='achievements')
