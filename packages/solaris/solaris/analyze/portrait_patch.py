"""可选的立绘获取规则。调用方提供当前官方指纹，不读写资源。"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, model_validator

BundleHash = Annotated[str, Field(pattern=r'^[a-f0-9]{32}$')]
Sha256 = Annotated[str, Field(pattern=r'^[a-f0-9]{64}$')]


class PortraitEvidence(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)

    pixels_sha256: Sha256
    bundle_hash: BundleHash
    model_hashes: tuple[BundleHash, BundleHash, BundleHash]


class PortraitSource(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)

    source: Literal['unity', 'h5_fight']
    resource_id: PositiveInt
    png_sha256: Sha256
    pixels_sha256: Sha256

    def matches(self, png_sha256: str, pixels_sha256: str) -> bool:
        return (png_sha256, pixels_sha256) == (self.png_sha256, self.pixels_sha256)


class PortraitRule(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)

    display_id: PositiveInt
    original: PortraitEvidence
    candidate: PortraitSource


class PortraitPatch(BaseModel):
    """通过 model_validate_json 显式解析；不注册为全局热修复。"""

    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)

    rules: tuple[PortraitRule, ...]

    @model_validator(mode='after')
    def check_ids(self) -> 'PortraitPatch':
        if len({rule.display_id for rule in self.rules}) != len(self.rules):
            raise ValueError('重复的立绘展示 ID')
        return self

    def resolve(
        self, display_id: int, evidence: PortraitEvidence | None
    ) -> PortraitSource | None:
        """只匹配一次；调用方校验候选图片失败时仍应使用默认资源。"""
        for rule in self.rules:
            if rule.display_id == display_id and rule.original == evidence:
                return rule.candidate
        return None
