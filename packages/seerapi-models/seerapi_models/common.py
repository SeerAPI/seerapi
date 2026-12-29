from collections.abc import Iterable
import inspect
from typing import (
    TYPE_CHECKING,
    Annotated,
    ClassVar,
    Generic,
    Literal,
    Self,
    TypeVar,
    cast,
    overload,
)

from pydantic import (
    AliasChoices,
    BaseModel,
    WithJsonSchema,
    computed_field,
    field_serializer,
)
from pydantic import (
    Field as PydanticField,
)
from sqlalchemy.orm import column_property, declared_attr
from sqlmodel import JSON, Column, Computed, Field, Numeric, Relationship
from sqlmodel._compat import SQLModelConfig

from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.utils import move_to_last

from .build_model import BaseGeneralModel, BaseResModel

if TYPE_CHECKING:
    from .items import (
        EnergyBeadORM,
        EquipBonusORM,
        GemORM,
        SkillStoneEffectORM,
        SuitBonusORM,
    )
    from .pet import SoulmarkORM
    from .pet.pet_effect import PetEffectORM, VariationEffectORM
    from .skill import SkillEffectType, SkillEffectTypeORM, SkillORM

BASE_DATA_URL = 'you_should_set_this_url.example.com'


TItem = TypeVar('TItem')
TResModel = TypeVar('TResModel', bound=BaseAPIResource)
_TResModelArg = TypeVar('_TResModelArg', bound=BaseAPIResource)


class Page(BaseModel, Generic[TItem]):
    """通用分页切片响应模型"""

    total: int = PydanticField(ge=0, description='应用筛选条件后的总记录数')
    offset: int = PydanticField(ge=0, description='当前页跳过的记录数')
    limit: int = PydanticField(ge=1, description='当前页最大返回条数')
    items: list[TItem] = PydanticField(description='当前页资源列表')

    @classmethod
    def schema_path(cls) -> str:
        return 'common/page/'

    @property
    def has_next(self) -> bool:
        """是否存在下一页"""
        return self.offset + self.limit < self.total

    @property
    def has_prev(self) -> bool:
        """是否存在上一页"""
        return self.offset > 0 and self.total > 0


class ResourceRef(BaseGeneralModel, Generic[TResModel]):
    """API资源类"""

    base_data_url: ClassVar[str] = BASE_DATA_URL

    id: int = Field(description='资源ID')
    url: str = Field(
        description='资源URL',
        schema_extra={'format': 'uri'},
    )

    @field_serializer('url', mode='plain')
    def _serialize_url(self, url: str) -> str:
        return url.replace(BASE_DATA_URL, self.base_data_url.removesuffix('/'))

    @classmethod
    def schema_path(cls) -> str:
        return 'common/resource_ref/'

    @classmethod
    def from_res_name(
        cls,
        id: int,
        resource_name: str,
        sub_path: str | None = None,
    ) -> Self:
        path_parts = filter(
            bool,
            [
                cls.base_data_url,
                resource_name,
                str(id),
                sub_path,
            ],
        )
        return cls(id=id, url='/'.join(cast(Iterable[str], path_parts)))

    @overload
    @classmethod
    def from_model(
        cls,
        model: _TResModelArg,
    ) -> 'ResourceRef[_TResModelArg]': ...

    @overload
    @classmethod
    def from_model(
        cls,
        model: type[_TResModelArg],
        *,
        id: int,
    ) -> 'ResourceRef[_TResModelArg]': ...

    @classmethod
    def from_model(
        cls,
        model: type[_TResModelArg] | _TResModelArg,
        *,
        id: int | None = None,
    ) -> 'ResourceRef[_TResModelArg]':
        model_type = model if inspect.isclass(model) else type(model)
        if not issubclass(model_type, BaseAPIResource) or inspect.isabstract(
            model_type
        ):
            raise TypeError('ResourceRef 只能引用具体的 API 资源')
        if not inspect.isclass(model):
            id = model.id
        if id is None:
            raise ValueError('id is required')

        obj = cls.from_res_name(id=id, resource_name=model.resource_name())
        return cast(ResourceRef[_TResModelArg], obj)


class EidEffectBase(BaseResModel, BaseGeneralModel):
    args_num: int = Field(
        description='效果需要的参数数量，该值是从使用该效果的资源中推测得出的'
    )

    @classmethod
    def schema_path(cls) -> str:
        return 'common/eid_effect/'

    @classmethod
    def resource_name(cls) -> str:
        return 'eid_effect'


class EidEffect(
    EidEffectBase,
    BaseAPIResource,
    summary='EID 资源',
    group=ResourceGroup.BATTLE_EFFECT,
):
    """赛尔号内部通用效果（EID）定义。

    魂印、特性、装备与能量珠效果在底层均通过 EID 描述，同一 EID 效果可视作判定逻辑一致的通用效果。
    """


class EidEffectORM(EidEffectBase, table=True):
    usages: list['EidEffectInUseORM'] = Relationship(back_populates='effect')


class EidEffectInUseBase(BaseGeneralModel):
    __tablename__: ClassVar[str] = 'eid_effect_in_use'  # pyright: ignore

    effect_args: list[int] | None = Field(
        default=None,
        description='效果参数，当效果参数为空时，该字段为null',
        sa_type=JSON,
    )

    @classmethod
    def schema_path(cls) -> str:
        return 'common/eid_effect_in_use/'


class EidEffectInUse(EidEffectInUseBase):
    """单次引用的 EID 效果实例，包含目标 EID 引用与实际传入参数。"""

    effect: 'ResourceRef[EidEffect]' = Field(description='效果引用')


class EidEffectInUseORM(EidEffectInUseBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    eid: int = Field(foreign_key='eid_effect.id')
    effect: 'EidEffectORM' = Relationship(back_populates='usages')
    # 特性，魂印，装备效果，etc...
    energy_bead: 'EnergyBeadORM' = Relationship(back_populates='effect_in_use')
    soulmark: 'SoulmarkORM' = Relationship(back_populates='effect_in_use')
    pet_effect: 'PetEffectORM' = Relationship(back_populates='effect_in_use')
    variation_effect: 'VariationEffectORM' = Relationship(
        back_populates='effect_in_use'
    )
    equip_bonus: 'EquipBonusORM' = Relationship(back_populates='effect_in_use')
    suit_bonus: 'SuitBonusORM' = Relationship(back_populates='effect_in_use')


AttrValue = Annotated[int | float, WithJsonSchema({'type': 'number'})]


class SixAttributesBase(BaseGeneralModel):
    """六维属性类"""

    atk: AttrValue = Field(sa_type=Numeric, description='攻击')
    def_: AttrValue = Field(
        sa_type=Numeric,
        sa_column_kwargs={'name': 'def', 'nullable': False},
        description='防御',
        schema_extra={
            'serialization_alias': 'def',
            'validation_alias': AliasChoices('def', 'def_'),
        },
    )
    sp_atk: AttrValue = Field(sa_type=Numeric, description='特攻')
    sp_def: AttrValue = Field(sa_type=Numeric, description='特防')
    spd: AttrValue = Field(sa_type=Numeric, description='速度')
    hp: AttrValue = Field(sa_type=Numeric, description='体力')

    percent: bool = Field(
        default=False,
        description='该对象描述的是否是百分比加成，如果为true，属性值为百分比值',
    )

    @classmethod
    def schema_path(cls) -> str:
        return 'common/six_attributes/'

    @classmethod
    def from_string(
        cls, value: str, *, hp_first: bool = False, percent: bool = False
    ) -> Self:
        """从字符串创建六维属性对象"""
        attributes = value.split(' ')
        if len(attributes) < 6:
            raise ValueError('无效的属性字符串')
        attributes = [int(attribute) for attribute in attributes[0:6]]
        return cls.from_list(attributes, hp_first=hp_first, percent=percent)

    @classmethod
    def from_list(
        cls, attributes: list[int], *, hp_first: bool = False, percent: bool = False
    ) -> Self:
        if len(attributes) < 6:
            raise ValueError('无效的属性列表')
        if hp_first:
            move_to_last(attributes, 0)
        return cls(
            atk=attributes[0],
            def_=attributes[1],
            sp_atk=attributes[2],
            sp_def=attributes[3],
            spd=attributes[4],
            hp=attributes[5],
            percent=percent,
        )


class SixAttributes(SixAttributesBase, BaseGeneralModel):
    """六维属性数值模型，包含攻击、防御、特攻、特防、速度、体力及自动汇总的总值 `total`。"""

    @computed_field
    @property
    def total(self) -> float:
        """总属性值"""
        return self.atk + self.def_ + self.sp_atk + self.sp_def + self.spd + self.hp

    def _calc_number(
        self,
        other: 'SixAttributesBase',
        *,
        operator: Literal['add', 'sub', 'percent_mul', 'percent_div'],
        swap: bool = False,
    ) -> Self:
        """逐属性计算，swap=True 时交换 self 和 other 的运算位置"""
        keys = ['atk', 'def_', 'sp_atk', 'sp_def', 'spd', 'hp']
        values: list[int | float] = []
        for key in keys:
            if swap:
                left, right = getattr(other, key), getattr(self, key)
            else:
                left, right = getattr(self, key), getattr(other, key)

            if operator == 'add':
                val = left + right
            elif operator == 'sub':
                val = left - right
            elif operator == 'percent_mul':
                val = left * (1 + right / 100)
            elif operator == 'percent_div':
                val = left * (1 - right / 100)

            values.append(val)

        return type(self)(
            atk=values[0],
            def_=values[1],
            sp_atk=values[2],
            sp_def=values[3],
            spd=values[4],
            hp=values[5],
        )

    def __add__(self, other) -> Self:
        """两个六维属性相加"""
        if not isinstance(other, SixAttributesBase):
            raise TypeError(f'Cannot add {type(self)} and {type(other)}')

        if self.percent and other.percent:
            obj = self._calc_number(other, operator='add')
            obj.percent = True
            return obj
        elif self.percent or other.percent:
            if self.percent:
                obj = self._calc_number(other, operator='percent_mul', swap=True)
            else:
                obj = self._calc_number(other, operator='percent_mul')
            obj.percent = False
            return obj
        else:
            return self._calc_number(other, operator='add')

    def __sub__(self, other) -> Self:
        """两个六维属性相减"""
        if not isinstance(other, SixAttributesBase):
            raise TypeError(f'Cannot sub {type(self)} and {type(other)}')

        if self.percent and other.percent:
            obj = self._calc_number(other, operator='sub')
            obj.percent = True
            return obj
        elif self.percent or other.percent:
            if self.percent:
                obj = self._calc_number(other, operator='percent_div', swap=True)
            else:
                obj = self._calc_number(other, operator='percent_div')
            obj.percent = False
            return obj
        else:
            return self._calc_number(other, operator='sub')

    def round(self, ndigits: int | None = None) -> Self:
        return type(self)(
            atk=round(self.atk, ndigits),
            def_=round(self.def_, ndigits),
            sp_atk=round(self.sp_atk, ndigits),
            sp_def=round(self.sp_def, ndigits),
            spd=round(self.spd, ndigits),
            hp=round(self.hp, ndigits),
            percent=self.percent,
        )


class SixAttributesORMBase(SixAttributesBase):
    model_config = SQLModelConfig(ignored_types=(declared_attr,))

    @declared_attr
    def total(self):  # type: ignore
        return column_property(
            Column(
                Numeric,
                Computed('atk + def + sp_atk + sp_def + spd + hp'),
                nullable=False,
            )
        )


class SkillEffectInUseBase(BaseGeneralModel):
    """描述一条“使用中的”技能效果"""

    info: str = Field(description='技能效果描述')
    analyze_info: str = Field(description='新版 Unity 端采用的格式化技能效果描述文本')
    args: list[int | float] | list[int] | list[float] = Field(
        description='技能效果参数列表',
        sa_type=JSON,
    )

    @classmethod
    def schema_path(cls) -> str:
        return 'common/skill_effect_in_use/'


class SkillEffectInUse(SkillEffectInUseBase):
    """单次生效的技能效果实例，包含效果类型引用、格式化描述文本及参数列表。"""

    effect: 'ResourceRef[SkillEffectType]' = Field(description='技能效果类型引用')


class SkillEffectInUseORM(SkillEffectInUseBase, table=True):
    __tablename__: ClassVar[str] = 'skill_effect_in_use'  # pyright: ignore

    id: int | None = Field(default=None, primary_key=True)
    effect_id: int = Field(foreign_key='skill_effect_type.id')
    effect: 'SkillEffectTypeORM' = Relationship(back_populates='usages')
    skills: list['SkillORM'] = Relationship(
        back_populates='skill_effects',
        sa_relationship_kwargs={
            'secondary': 'skilleffectlink',
            'order_by': 'SkillORM.id',
        },
    )
    friend_skills: list['SkillORM'] = Relationship(
        back_populates='friend_skill_effects',
        sa_relationship_kwargs={
            'secondary': 'skillfriendskilleffectlink',
            'order_by': 'SkillORM.id',
        },
    )
    gems: list['GemORM'] = Relationship(
        back_populates='skill_effects_in_use',
        sa_relationship_kwargs={
            'secondary': 'gemeffectlink',
        },
    )
    skill_stone_effects: list['SkillStoneEffectORM'] = Relationship(
        back_populates='effects',
        sa_relationship_kwargs={
            'secondary': 'skillstoneeffectlink',
        },
    )


__all__ = [
    'EidEffect',
    'EidEffectInUse',
    'EidEffectInUseBase',
    'EidEffectInUseORM',
    'EidEffectORM',
    'Page',
    'ResourceRef',
    'SixAttributes',
    'SixAttributesBase',
    'SixAttributesORMBase',
    'SkillEffectInUse',
    'SkillEffectInUseBase',
    'SkillEffectInUseORM',
]
