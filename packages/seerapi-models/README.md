# seerapi-models

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![PyPI](https://img.shields.io/pypi/v/seerapi-models?logo=pypi&logoColor=white)](https://pypi.org/project/seerapi-models/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Free-Threaded](https://img.shields.io/badge/Free--Threaded-Beta-4B8BBE?logo=python&logoColor=white)](https://py-free-threading.github.io/)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![SQLModel](https://img.shields.io/badge/SQLModel-ORM-7E56C2)](https://sqlmodel.tiangolo.com/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

SeerAPI 数据模型/ORM 定义，用于前后端开发。

## 安装
使用 uv：

```bash
uv add seerapi-models
```
或者使用 pip：

```bash
pip install seerapi-models
```


## 使用

```python
from seerapi_models import Item, ItemORM, ItemCategory, ResourceRef

category_ref = ResourceRef.from_model(ItemCategory, id=1) # 定义物品分类字段引用
item = Item(
    id=1,
    name="Item 1",
    max=100,
    category=catgeory_ref
)

print(item.name)

assert isinstance(item.to_orm(), ItemORM) # 转换为 ORM 模型
```

## 许可证

本项目基于 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) 发布（源码可用，非 OSI 开源）。
