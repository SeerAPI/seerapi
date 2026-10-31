"""各类配置共用的 EID 效果定义与使用记录。"""

from sqlmodel import Session

from seerapi_models.common import EidEffectInUseORM, EidEffectORM


def build_eid_effect(
    session: Session, eid: int, args: list[int] | None
) -> EidEffectInUseORM:
    """在同一导入事务中共享 EID 定义，每次调用保留独立的参数记录。"""
    # 缓存跟随 Session 生命周期，避免不同导入事务复用已绑定的 ORM 对象。
    definitions: dict[int, EidEffectORM] = session.info.setdefault('eid_effects', {})
    args_num = len(args or [])
    if eid not in definitions:
        definitions[eid] = EidEffectORM(id=eid, args_num=args_num)
    else:
        # 同一 EID 的不同用法可能省略尾部参数，以最长实参列表描述定义容量。
        definitions[eid].args_num = max(definitions[eid].args_num, args_num)
    return EidEffectInUseORM(eid=eid, effect=definitions[eid], effect_args=args)
