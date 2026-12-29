"""离线端到端集成测试：通过 ASGITransport 直连真实 seerapi-backend 与 assets-backend。"""

import asyncio
from pathlib import Path

import httpx2
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

seerapi_backend_app = pytest.importorskip('seerapi_backend.app')
assets_backend_app = pytest.importorskip('seerapi_assets_backend.app')
pytest.importorskip('aiosqlite')

from seerapi2 import NotFoundError, Page, SeerAPI, ValidationError
from seerapi_models import (
    ApiMetadataORM,
    AvatarHeadORM,
    BaseStatORM,
    BuffORM,
    ElementTypeORM,
    PetGenderORM,
    PetMountTypeORM,
    PetORM,
    PetVipBuffORM,
    TypeCombinationORM,
    YieldingEvORM,
    populate_asset_paths,
)


def test_end_to_end_with_real_backends(tmp_path: Path):
    # 在临时资源根目录准备真实图片文件（按 seerapi-assets 源路径约定）
    ui_root = tmp_path / 'newseer' / 'assets' / 'art' / 'ui'
    assets_root = ui_root / 'assets'
    files_to_create = {
        assets_root / 'pet' / 'head' / '1.png': b'\x89PNG-PET-HEAD-1',
        assets_root / 'pet' / 'body' / '1.png': b'\x89PNG-PET-BODY-1',
        ui_root / 'common' / 'sex_male.png': b'\x89PNG-SEX-MALE',
        assets_root / 'avatar' / 'head' / '42.png': b'\x89PNG-AVATAR-42',
        assets_root / 'battleeffect' / 'buff' / '10.png': b'\x89PNG-BUFF-10',
        assets_root / 'battleeffect' / 'buff' / '20.png': b'\x89PNG-BUFF-20',
    }
    for file_path, content in files_to_create.items():
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(content)

    async def scenario():
        engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        session_factory = async_sessionmaker(engine, expire_on_commit=False)

        async with engine.begin() as conn:
            await conn.run_sync(SQLModel.metadata.create_all)

        async with session_factory() as session:
            meta = ApiMetadataORM(
                api_url='http://api.test/v2',
                api_version='2',
                generator_name='pytest',
                generator_version='1.0',
            )
            elem = ElementTypeORM(id=1, name='草', name_en='grass')
            combo = TypeCombinationORM(
                id=1,
                name='草',
                name_en='grass',
                primary_id=1,
                secondary_id=None,
            )
            gender = PetGenderORM(id=1, name='雄性', description='雄性')
            vipbuff = PetVipBuffORM(id=0, name='无加成', description='无加成')
            mount_type = PetMountTypeORM(id=0, name='不可骑乘', description='不可骑乘')
            pet = PetORM(
                id=1,
                name='布布种子',
                type_id=1,
                gender_id=1,
                vipbuff_id=0,
                mount_type_id=0,
                base_stats=BaseStatORM(
                    id=1, atk=50, def_=50, sp_atk=50, sp_def=50, spd=50, hp=50
                ),
                yielding_ev=YieldingEvORM(
                    id=1, atk=0, def_=0, sp_atk=1, sp_def=0, spd=0, hp=0
                ),
                yielding_exp=60,
                catch_rate=45,
                evolving_lv=16,
                evolution_chain_index=0,
                releaseable=True,
                fusion_master=False,
                fusion_sub=False,
                has_resistance=True,
                resource_id=1,
            )
            avatar = AvatarHeadORM(id=1, name='测试头像', desc='desc', icon_id=42)
            avatar2 = AvatarHeadORM(id=2, name='测试头像2', desc='desc2', icon_id=42)
            buff = BuffORM(
                id=1,
                desc='测试回血效果',
                tag='heal',
                buff_type=0,
                icons=[10, 20],
            )
            for obj in (elem, combo, gender, pet, avatar, avatar2, buff):
                populate_asset_paths(obj)
            session.add_all(
                [
                    meta,
                    elem,
                    combo,
                    gender,
                    vipbuff,
                    mount_type,
                    pet,
                    avatar,
                    avatar2,
                    buff,
                ]
            )
            await session.commit()

        api_app = seerapi_backend_app.create_app(
            session_factory,
            asset_base_urls={'unity': 'http://assets.test'},
        )
        assets_app = assets_backend_app.create_app(tmp_path)

        try:
            async with SeerAPI(
                base_url='http://api.test/v2',
                asset_base_urls={'unity': 'http://assets.test'},
                cache=False,
                transport=httpx2.ASGITransport(app=api_app),
                asset_transport=httpx2.ASGITransport(app=assets_app),
            ) as client:
                # 1. 元数据
                api_meta = await client.metadata.get()
                assert api_meta.api_version == '2'

                # 2. 获取精灵并顺着对象直接拉取头像与内嵌性别图标（走真实 assets-backend）
                fetched_pet = await client.pet.get(1)
                assert fetched_pet.name == '布布种子'
                head = await fetched_pet.assets.head.fetch()
                assert head is not None
                assert head.content == b'\x89PNG-PET-HEAD-1'
                assert head.content_type == 'image/png'

                gender_icon = await fetched_pet.gender.assets.icon.fetch()
                assert gender_icon is not None
                assert gender_icon.content == b'\x89PNG-SEX-MALE'

                # 3. 列表筛选（返回 Page[B.Pet]）与 ResourceRef 解析
                pets = await client.pet.list(name='布布', type_id=1)
                assert isinstance(pets, Page)
                assert pets.total == 1
                assert pets.offset == 0
                assert pets.limit == 20
                assert pets.has_next is False
                assert pets.has_prev is False
                assert [p.id for p in pets.items] == [1]
                # 确认 Page.items 内的 BoundModel 已自动绑定 AssetClient
                list_head = await pets.items[0].assets.head.fetch()
                assert list_head is not None
                assert list_head.content == b'\x89PNG-PET-HEAD-1'
                resolved_combo = await client.resolve(fetched_pet.type)
                assert resolved_combo.name == '草'

                # 4. AvatarHead：既有服务端填好的 icon_url，也可直接通过 .assets.icon 拉图
                fetched_avatar = await client.avatar_head.get(1)
                assert (
                    fetched_avatar.icon_url
                    == 'http://assets.test/decoration/head/42.png'
                )
                avatar_img = await fetched_avatar.assets.icon.fetch()
                assert avatar_img is not None
                assert avatar_img.content == b'\x89PNG-AVATAR-42'

                # 4.1 列表正序、倒序、分页切片与 iter（真实后端执行）
                avatars_asc = await client.avatar_head.list(limit=1)
                assert avatars_asc.total == 2
                assert avatars_asc.has_next is True
                assert avatars_asc.has_prev is False
                assert [a.id for a in avatars_asc.items] == [1]
                avatars_desc = await client.avatar_head.list(order='desc')
                assert avatars_desc.total == 2
                assert avatars_desc.has_next is False
                assert [a.id for a in avatars_desc.items] == [2, 1]
                iter_ids = [a.id async for a in client.avatar_head.iter(page_size=1)]
                assert iter_ids == [1, 2]
                many_avatars = await client.avatar_head.get_many([2, 1, 2])
                assert [a.id for a in many_avatars] == [1, 2]

                # 5. Buff 多值资产并发拉取
                fetched_buff = await client.buff.get(1)
                buff_imgs = await fetched_buff.assets.icons.fetch_all()
                assert [img.content for img in buff_imgs] == [
                    b'\x89PNG-BUFF-10',
                    b'\x89PNG-BUFF-20',
                ]

                # 6. 真实后端 404 / 422 校验
                with pytest.raises(NotFoundError):
                    await client.pet.get(999999)
                with pytest.raises(ValidationError):
                    await client.skill.list(min_power=200, max_power=100)
        finally:
            await engine.dispose()

    asyncio.run(scenario())
