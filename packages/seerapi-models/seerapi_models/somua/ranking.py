from sqlmodel import Field

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField


class SomuaRankingBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.SOMUA_RANK_ICON.template(),
        description='苏摩段位图标相对路径',
    )

    id: int = Field(
        primary_key=True,
        description='苏摩乱斗竞技场段位 ID（1 起，数值越大段位越高）',
    )
    name: str = Field(description='段位名称（如青铜I、钻石III、苏摩大师）')
    phase: int = Field(
        description='所属大段位编号（1=青铜，2=白银，3=黄金，4=铂金，5=钻石，6=苏摩大师）'
    )
    level: int | None = Field(
        default=None,
        description='大段位内的小段位序号（1~3）；无小段位划分的最高段位（如苏摩大师）为 null',
    )
    min_score: int = Field(
        description='达到该段位所需的最低积分门槛（起始段位青铜I 源配置为空串，规范化为 0）'
    )
    is_falling: bool = Field(
        description='在该段位战败时是否可能掉段；false 表示该段位不会掉段'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_ranking'


class SomuaRanking(
    SomuaRankingBase,
    BaseAPIResource,
    summary='苏摩段位',
    group=ResourceGroup.SOMUA,
):
    """苏摩乱斗竞技场段位资源，包含大/小段位划分、积分门槛、掉段规则及段位图标路径。"""


class SomuaRankingORM(SomuaRankingBase, table=True):
    pass
