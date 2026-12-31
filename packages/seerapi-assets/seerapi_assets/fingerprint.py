"""二进制图片资源视觉指纹计算与抗噪声比对。

基于对 ``SeerAPI/seer-unity-assets`` 全量提交历史的实测：
- 纯 PNG/DEFLATE 重编码会导致原始文件 SHA-256 变化但解码像素完全一致；
- SpriteAtlas 周更重打包会导致 4×4 压缩块边界偏移，引发可见像素微弱漂移
  与 ``alpha=0`` 全透明区隐形 RGB 噪点；
- 偶发上游损坏 PNG 会在解码阶段抛出异常，不能误判为“上游已修复”。

因此采用「严格解码 + Alpha 预乘 RGBA 16×16 BOX 缩略图向量」作为视觉指纹，
同时保留可选的预乘像素 SHA-256 作为零差异快速通道。
"""

import base64
from dataclasses import dataclass
import hashlib
from io import BytesIO
from pathlib import Path
from typing import Any
import zlib

BOX16_SIDE = 16
BOX16_BYTE_LEN = BOX16_SIDE * BOX16_SIDE * 4


class CorruptAssetError(ValueError):
    """图片文件无法完整严格解码（截断、CRC 校验失败或非法图像流）。"""


class MissingPatchDependencyError(ImportError):
    """缺少视觉指纹所需的 Pillow 可选依赖。"""


@dataclass(frozen=True, slots=True)
class FingerprintTolerance:
    """判定两张图片是否视觉等价的容差阈值（基于 seer-unity-assets 实测区间校准）。"""

    max_size_delta: int = 4
    max_size_ratio_delta: float = 0.03
    max_mae: float = 1.75
    max_cell_diff: int = 32


DEFAULT_TOLERANCE = FingerprintTolerance()


@dataclass(frozen=True, slots=True)
class VisualFingerprint:
    """单张图片资源的确定性视觉指纹。"""

    size: tuple[int, int]
    box16: str
    pixel_sha256: str | None = None

    def __post_init__(self) -> None:
        width, height = self.size
        if (
            isinstance(width, bool)
            or isinstance(height, bool)
            or not isinstance(width, int)
            or not isinstance(height, int)
            or width <= 0
            or height <= 0
        ):
            raise ValueError(f'无效的图像尺寸：{self.size!r}')
        raw = decode_box16(self.box16)
        if len(raw) != BOX16_BYTE_LEN:
            raise ValueError(
                f'box16 解压后长度必须为 {BOX16_BYTE_LEN} 字节，实际为 {len(raw)}'
            )
        if self.pixel_sha256 is not None:
            if (
                not isinstance(self.pixel_sha256, str)
                or len(self.pixel_sha256) != 64
                or any(ch not in '0123456789abcdef' for ch in self.pixel_sha256)
            ):
                raise ValueError(f'无效的 pixel_sha256：{self.pixel_sha256!r}')

    def box16_bytes(self) -> bytes:
        return decode_box16(self.box16)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'size': [self.size[0], self.size[1]],
            'box16': self.box16,
        }
        if self.pixel_sha256 is not None:
            payload['pixel_sha256'] = self.pixel_sha256
        return payload

    @classmethod
    def from_dict(cls, data: Any) -> 'VisualFingerprint':
        if not isinstance(data, dict):
            raise ValueError('视觉指纹必须是 JSON 对象')
        allowed_keys = {'size', 'box16', 'pixel_sha256'}
        unknown_keys = set(data) - allowed_keys
        if unknown_keys:
            raise ValueError(f'视觉指纹包含未知字段：{sorted(unknown_keys)}')
        if 'size' not in data or 'box16' not in data:
            raise ValueError('视觉指纹缺少必填字段 size 或 box16')
        raw_size = data['size']
        if not isinstance(raw_size, list) or len(raw_size) != 2:
            raise ValueError(f'视觉指纹 size 必须是长度为 2 的整数列表：{raw_size!r}')
        box16 = data['box16']
        if not isinstance(box16, str) or not box16:
            raise ValueError('视觉指纹 box16 必须是非空字符串')
        pixel_sha256 = data.get('pixel_sha256')
        return cls(
            size=(raw_size[0], raw_size[1]),
            box16=box16,
            pixel_sha256=pixel_sha256,
        )


@dataclass(frozen=True, slots=True)
class FingerprintComparison:
    """两个视觉指纹比对的定量结果。"""

    matched: bool
    exact_pixel_match: bool
    mae: float
    max_cell_diff: int
    size_delta: tuple[int, int]
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            'matched': self.matched,
            'exact_pixel_match': self.exact_pixel_match,
            'mae': round(self.mae, 4),
            'max_cell_diff': self.max_cell_diff,
            'size_delta': [self.size_delta[0], self.size_delta[1]],
            'reason': self.reason,
        }


def encode_box16(raw_bytes: bytes) -> str:
    """将 16×16 预乘 RGBA 原始字节压缩并编码为 ASCII Base64。"""
    if len(raw_bytes) != BOX16_BYTE_LEN:
        raise ValueError(
            f'box16 原始字节长度必须为 {BOX16_BYTE_LEN}，实际为 {len(raw_bytes)}'
        )
    compressed = zlib.compress(raw_bytes, level=9)
    return base64.b64encode(compressed).decode('ascii')


def decode_box16(encoded: str) -> bytes:
    """解码并解压 Base64 + zlib 编码的 16×16 预乘 RGBA 向量。"""
    try:
        compressed = base64.b64decode(encoded.encode('ascii'), validate=True)
        raw = zlib.decompress(compressed)
    except Exception as exc:
        raise ValueError(f'无法解码 box16 视觉指纹：{exc}') from exc
    if len(raw) != BOX16_BYTE_LEN:
        raise ValueError(
            f'box16 解压后长度必须为 {BOX16_BYTE_LEN} 字节，实际为 {len(raw)}'
        )
    return raw


def _import_pillow() -> tuple[Any, Any]:
    try:
        from PIL import Image, ImageChops
    except ImportError as exc:
        raise MissingPatchDependencyError(
            '计算图片视觉指纹需要安装 Pillow，请安装可选依赖：'
            "pip install 'seerapi-assets[patch]'"
        ) from exc
    return Image, ImageChops


def _read_bytes(source: Path | bytes) -> bytes:
    if isinstance(source, bytes):
        return source
    return source.read_bytes()


def verify_image_strict(source: Path | bytes) -> None:
    """严格校验图片文件能否无损完整解码；失败时抛出 CorruptAssetError。"""
    compute_visual_fingerprint(source)


def compute_visual_fingerprint(source: Path | bytes) -> VisualFingerprint:
    """严格解码图片并计算 Premultiplied RGBA 16×16 BOX 视觉指纹。"""
    Image, ImageChops = _import_pillow()
    try:
        raw_bytes = _read_bytes(source)
    except OSError as exc:
        raise CorruptAssetError(f'无法读取图片文件：{exc}') from exc
    if not raw_bytes:
        raise CorruptAssetError('图片文件内容为空')

    # 第一遍：严格校验文件结构与块 CRC（例如 PNG 的 IEND / IDAT 完整性）。
    try:
        with Image.open(BytesIO(raw_bytes)) as probe:
            probe.verify()
    except Exception as exc:
        raise CorruptAssetError(f'图片文件校验失败：{exc}') from exc

    # 第二遍：完整解码像素并计算 Alpha 预乘后的 16×16 BOX 向量。
    try:
        with Image.open(BytesIO(raw_bytes)) as image:
            image.load()
            rgba = image.convert('RGBA')
            width, height = rgba.size
            red, green, blue, alpha = rgba.split()
            pm_channels = (
                ImageChops.multiply(red, alpha),
                ImageChops.multiply(green, alpha),
                ImageChops.multiply(blue, alpha),
                alpha,
            )
            premultiplied = Image.merge('RGBA', pm_channels)
            pixel_sha256 = hashlib.sha256(premultiplied.tobytes()).hexdigest()
            # 必须按单通道 L 分别做 BOX 区域平均再合并：
            # Pillow 对 RGBA 整图 resize 会再次按 alpha 加权并在末尾除以平均 alpha，
            # 在透明边缘仅偏移 1px 时会把极低 alpha 格子的 RGB 放大至 255。
            resized = Image.merge(
                'RGBA',
                tuple(
                    channel.resize((BOX16_SIDE, BOX16_SIDE), Image.Resampling.BOX)
                    for channel in pm_channels
                ),
            )
            box16_bytes = resized.tobytes()
    except Exception as exc:
        raise CorruptAssetError(f'图片像素解码失败：{exc}') from exc

    return VisualFingerprint(
        size=(width, height),
        box16=encode_box16(box16_bytes),
        pixel_sha256=pixel_sha256,
    )


def compare_fingerprints(
    expected: VisualFingerprint,
    actual: VisualFingerprint,
    *,
    tolerance: FingerprintTolerance = DEFAULT_TOLERANCE,
) -> FingerprintComparison:
    """比较预期基线指纹与当前上游指纹，区分压缩噪声与真实视觉变更。"""
    dw = abs(actual.size[0] - expected.size[0])
    dh = abs(actual.size[1] - expected.size[1])
    size_delta = (dw, dh)

    if (
        size_delta == (0, 0)
        and expected.pixel_sha256 is not None
        and actual.pixel_sha256 is not None
        and expected.pixel_sha256 == actual.pixel_sha256
    ):
        return FingerprintComparison(
            matched=True,
            exact_pixel_match=True,
            mae=0.0,
            max_cell_diff=0,
            size_delta=size_delta,
            reason='exact_pixel_match',
        )

    expected_bytes = expected.box16_bytes()
    actual_bytes = actual.box16_bytes()
    total_diff = 0
    max_diff = 0
    for exp_val, act_val in zip(expected_bytes, actual_bytes, strict=True):
        diff = abs(exp_val - act_val)
        total_diff += diff
        if diff > max_diff:
            max_diff = diff
    mae = total_diff / BOX16_BYTE_LEN

    if size_delta != (0, 0):
        ratio_w = dw / expected.size[0]
        ratio_h = dh / expected.size[1]
        if (
            max(dw, dh) > tolerance.max_size_delta
            or max(ratio_w, ratio_h) > tolerance.max_size_ratio_delta
        ):
            return FingerprintComparison(
                matched=False,
                exact_pixel_match=False,
                mae=mae,
                max_cell_diff=max_diff,
                size_delta=size_delta,
                reason='size_changed',
            )

    if mae > tolerance.max_mae:
        return FingerprintComparison(
            matched=False,
            exact_pixel_match=False,
            mae=mae,
            max_cell_diff=max_diff,
            size_delta=size_delta,
            reason='mae_exceeded',
        )

    if max_diff > tolerance.max_cell_diff:
        return FingerprintComparison(
            matched=False,
            exact_pixel_match=False,
            mae=mae,
            max_cell_diff=max_diff,
            size_delta=size_delta,
            reason='max_cell_diff_exceeded',
        )

    return FingerprintComparison(
        matched=True,
        exact_pixel_match=False,
        mae=mae,
        max_cell_diff=max_diff,
        size_delta=size_delta,
        reason='within_visual_tolerance',
    )
