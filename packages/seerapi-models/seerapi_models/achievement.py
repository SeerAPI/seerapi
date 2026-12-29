from enum import StrEnum
from typing import ClassVar, Optional

from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef, SixAttributes, SixAttributesORMBase
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField


class AchievementCategoryNameEnum(StrEnum):
    ability_achievement = 'ability_achievement'
    hide_achievement = 'hide_achievement'


class AbilityBonusMixin(SQLModel):
    """能力加成字段的混入类"""

    is_ability_bonus: bool = Field(description='是否是能力加成成就')
    ability_desc: str | None = Field(
        default=None, description='能力加成描述，无能力加成时为 null'
    )


class TitleInfoMixin(SQLModel):
    """称号信息字段的混入类"""

    name: str = Field(description='称号名称')
    original_name: str = Field(description='称号原始名称，包含分隔符')


class TitleAttrBonusORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'title_attr_bonus'  # pyright: ignore

    id: int | None = Field(
        default=None,
        primary_key=True,
        foreign_key='title_part.id',
        description='成就能力加成属性ID',
    )
    title_part: 'TitlePartORM' = Relationship(
        back_populates='attr_bonus',
    )


class BaseAchievement(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.ACHIEVEMENT_ICON.template(id='{proicon}'),
        description='成就图标相对路径',
    )
    point_icon_path: str | None = AssetPathField(
        template=asset_routes.ACHIEVEMENT_POINT.template(id='{point}'),
        description='成就点数图标相对路径',
    )
    swf_icon_path: str | None = AssetPathField(
        template='resource/achieve/icon/{proicon}.swf',
        platform='flash',
        description='成就图标 SWF 相对路径',
    )

    id: int = Field(
        primary_key=True,
        description='成就ID，由 SeerAPI 按规则计算生成（游戏内不存在），公式为：(类型ID + 1) * 1000000 + 分支ID * 1000 + 成就规则ID',
    )

    name: str = Field(description='成就名称')
    proicon: int = Field(description='成就图标资源编号，对应源配置的 proicon')
    point: int = Field(description='成就点数')
    desc: str = Field(description='成就描述')
    is_hide: bool = Field(
        description='是否是隐藏成就，隐藏成就在游戏成就列表中不会显示'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'achievement'


class AchievementRefsMixin(SQLModel):
    type: ResourceRef['AchievementType'] = Field(description='成就类型')
    branch: ResourceRef['AchievementBranch'] = Field(description='成就所属的分支')
    next_level_achievement: ResourceRef['Achievement'] | None = Field(
        default=None,
        description='下一级成就，非系列成就或已是最高级时为 null',
    )
    prev_level_achievement: ResourceRef['Achievement'] | None = Field(
        default=None,
        description='上一级成就，非系列成就或已是最低级时为 null',
    )
    attr_bonus: SixAttributes | None = Field(
        default=None,
        description='成就能力加成属性，仅在成就有能力加成且为数值加成时有效，否则为 null',
    )


class Achievement(
    BaseAchievement,
    BaseAPIResource,
    AchievementRefsMixin,
    AbilityBonusMixin,
    summary='成就',
    group=ResourceGroup.ACHIEVEMENT,
):
    """成就资源，同时包含具备能力加成的成就称号数据（可通过 `is_ability_bonus` 区分）。

    **注意**：游戏源数据中未提供全局成就 ID，本资源的 `id` 由 SeerAPI 按规则计算生成，公式为 `(类型ID + 1) * 1000000 + 分支ID * 1000 + 成就ID`。
    """

    title_id: int | None = Field(
        default=None, description='称号ID，该成就不附带称号时为 null'
    )
    title: str | None = Field(
        default=None, description='成就称号名称，该成就不附带称号时为 null'
    )
    original_title: str | None = Field(
        default=None,
        description='成就称号原始名称（包含分隔符），该成就不附带称号时为 null',
    )


class AchievementORM(BaseAchievement, AbilityBonusMixin, table=True):
    type_id: int = Field(foreign_key='achievement_type.id')
    type: 'AchievementTypeORM' = Relationship(
        back_populates='achievements',
        sa_relationship_kwargs={
            'primaryjoin': 'AchievementORM.type_id == AchievementTypeORM.id',
        },
    )
    branch_id: int = Field(foreign_key='achievement_branch.id')
    branch: 'AchievementBranchORM' = Relationship(
        back_populates='achievements',
        sa_relationship_kwargs={
            'primaryjoin': 'AchievementORM.branch_id == AchievementBranchORM.id',
        },
    )
    next_level_achievement_id: int | None = Field(
        default=None, foreign_key='achievement.id'
    )
    next_level_achievement: Optional['AchievementORM'] = Relationship(
        back_populates='prev_level_achievement',
        sa_relationship_kwargs={
            'foreign_keys': '[AchievementORM.next_level_achievement_id]',
            'primaryjoin': (
                'AchievementORM.next_level_achievement_id == AchievementORM.id'
            ),
            'remote_side': 'AchievementORM.id',
            'uselist': False,
        },
    )
    prev_level_achievement: Optional['AchievementORM'] = Relationship(
        back_populates='next_level_achievement',
        sa_relationship_kwargs={
            'uselist': False,
        },
    )
    # 成就可以没有称号；存在时至多关联一个称号。
    title_part: Optional['TitlePartORM'] = Relationship(
        back_populates='achievement',
        sa_relationship_kwargs={
            'uselist': False,
        },
    )


class BaseTitle(BaseAchievement, AbilityBonusMixin):
    icon_path: str | None = AssetPathField(
        template=asset_routes.TITLE_ICON.template(),
        description='称号图标相对路径',
    )
    achievement_icon_path: str | None = AssetPathField(
        template=asset_routes.ACHIEVEMENT_ICON.template(id='{proicon}'),
        description='所属成就图标相对路径',
    )
    swf_equipped_path: str | None = AssetPathField(
        template='resource/achieve/title/{id}.swf',
        platform='flash',
        description='称号穿戴时显示在玩家脚下的 SWF 相对路径（仅 Flash 端存在）',
    )

    id: int = Field(
        description='称号ID（游戏内称号编号；原数据重复的「战斗圣光斗士」由 SeerAPI 从 79 覆写为 10079）'
    )
    achievement_id: int = Field(
        description='所属成就ID，由 SeerAPI 按规则计算生成（游戏内不存在），公式为：(类型ID + 1) * 1000000 + 分支ID * 1000 + 成就规则ID'
    )
    achievement_name: str = Field(description='成就名称')
    name: str = Field(description='称号名称')
    original_name: str = Field(description='称号原始名称，包含分隔符')

    @classmethod
    def resource_name(cls) -> str:
        return 'title'


class Title(
    BaseTitle,
    BaseAPIResource,
    AchievementRefsMixin,
    summary='称号',
    group=ResourceGroup.ACHIEVEMENT,
):
    """成就称号资源，包含可佩戴成就称号及其能力加成信息。

    `id` 为游戏内的称号 ID，所属成就的合成 ID 见 `achievement_id`。
    """


class TitlePartORM(BaseResModel, TitleInfoMixin, table=True):
    """成就的可选附属记录；每个称号必须归属于唯一成就。"""

    icon_path: str | None = AssetPathField(
        template=asset_routes.TITLE_ICON.template(),
        description='称号图标相对路径',
    )

    swf_equipped_path: str | None = AssetPathField(
        template='resource/achieve/title/{id}.swf',
        platform='flash',
        description='称号穿戴时显示在玩家脚下的SWF资源路径',
    )

    ability_desc: str | None = Field(default=None, description='能力加成描述')

    achievement: 'AchievementORM' = Relationship(
        back_populates='title_part',
        sa_relationship_kwargs={
            'primaryjoin': 'TitlePartORM.achievement_id == AchievementORM.id',
            'uselist': False,
        },
    )
    achievement_id: int = Field(
        foreign_key='achievement.id', unique=True, nullable=False
    )
    attr_bonus: Optional['TitleAttrBonusORM'] = Relationship(
        back_populates='title_part',
        sa_relationship_kwargs={
            'uselist': False,
            'primaryjoin': 'TitlePartORM.id == TitleAttrBonusORM.id',
        },
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'title_part'


class BaseAchievementType(BaseResModel):
    name: str = Field(description='成就类型名称')
    point_total: int = Field(description='该类型下成就点数总和')

    @classmethod
    def resource_name(cls) -> str:
        return 'achievement_type'


class AchievementType(
    BaseAchievementType,
    BaseAPIResource,
    summary='成就类型',
    group=ResourceGroup.ACHIEVEMENT,
):
    """成就类型分类，汇总该分类下的成就点数总和、分支与成就列表。"""

    achievements: list[ResourceRef['Achievement']] = Field(description='该类型下的成就')
    branches: list[ResourceRef['AchievementBranch']] = Field(
        description='该类型下的成就分支'
    )


class AchievementTypeORM(BaseAchievementType, table=True):
    achievements: list['AchievementORM'] = Relationship(
        back_populates='type',
        sa_relationship_kwargs={'order_by': 'AchievementORM.id'},
    )
    branches: list['AchievementBranchORM'] = Relationship(
        back_populates='type',
        sa_relationship_kwargs={'order_by': 'AchievementBranchORM.id'},
    )


class BaseAchievementBranch(BaseResModel):
    name: str = Field(description='成就分支名称')
    point_total: int = Field(description='该分支下成就点数总和')
    is_series: bool = Field(
        description='该分支下的成就是否为系列成就；为 false 时分支内成就彼此独立'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'achievement_branch'


class AchievementBranch(
    BaseAchievementBranch,
    BaseAPIResource,
    summary='成就分支',
    group=ResourceGroup.ACHIEVEMENT,
):
    """成就分支资源，用于组织游戏内成就的二级嵌套结构。

    当 `is_series` 为 `true` 时，该分支存放同一系列的递增成就；为 `false` 时仅作为普通分组使用。
    """

    achievements: list[ResourceRef['Achievement']] = Field(description='该分支下的成就')
    type: ResourceRef['AchievementType'] = Field(description='成就所属的类型')


class AchievementBranchORM(BaseAchievementBranch, table=True):
    achievements: list['AchievementORM'] = Relationship(
        back_populates='branch',
        sa_relationship_kwargs={'order_by': 'AchievementORM.id'},
    )
    type_id: int = Field(foreign_key='achievement_type.id')
    type: 'AchievementTypeORM' = Relationship(back_populates='branches')
