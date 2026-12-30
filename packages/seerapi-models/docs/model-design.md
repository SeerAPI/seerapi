# seerapi-models 模型设计参考

本文件是 [AGENTS.md](../AGENTS.md) 的细则与源码案例补充。新增模型、重构源数据结构、编写复杂字段描述或处理字段改名时按需查阅对应章节。

---

## 一、源数据重构模式（源码案例）

游戏客户端配置（parser 输出）面向运行时渲染与读取优化，常见多表分散、字段缩写晦涩、平铺数组或混杂历史字段。建模时按 API 消费方的查询心智重新组织结构：

### 1. 合并多源与提取共享值对象

| 模式 | 源码案例 | 说明 |
|---|---|---|
| 多表聚合为单一领域实体 | `Pet`（`pet/pet.py`） | 聚合基础信息、种族值、学习力、进化链、技能表、魂印、觉醒、巅峰池与素材路径 |
| 跨资源抽取共享值对象 | `SixAttributes`、`EidEffectInUse`、`SkillEffectInUse`（`common.py`） | 取代源数据中分散的 6 个数值列或空格拼接字符串，统一消费体验与运算逻辑 |
| 行存重整为结构化映射 | `Sign.subitems: dict[int, SignSubitem]`、`AutocardField.buffs_by_stage: dict[int, list[Buff]]` | ORM 用行表 + `stage`/`position` 存储，API 整理为按键索引的字典或有序列表 |

### 2. 多态资源选型

| 模式 | 适用条件 | 源码案例 | ORM 配套写法 |
|---|---|---|---|
| **单端点 + `type` 区分 + 专属字段可空** | 子类型专属字段少，消费方常统一遍历，不同子类型差异小 | `Autocard`（`autocard/card.py`）：`attack`/`health`/`awaken_card` 仅精灵卡有效 | 单张主表，专属列可空 |
| **汇总端点 + 细分强类型端点** | 子类型结构差异大，消费方常按子类型查询并期望无 `null` 的强类型 Schema | `Mintmark` + `AbilityMintmark` / `SkillMintmark` / `UniversalMintmark`；`Gem` + `GemGen1` / `GemGen2` | 主表 + 共享主键的 `*PartORM` 扩展表（外键指向主表 `id`） |
| **主体与独立视角拆分** | 附属实体有独立业务 ID 与高频单独查询场景 | `Achievement`（合成 `id`）与 `Title`（游戏内称号 `id`） | 主表 + 1:1 `TitlePartORM` 附属表，API 拆为两个独立端点 |

### 3. 内嵌对象 vs `ResourceRef` vs 裸 `int`

- **直接内嵌**：小字典 / 枚举型分类（`PetGender`、`PetVipBuff`、`PetMountType`、`SkillCategory`、`SkillHideEffect`、`MintmarkType`、`ResistanceCategory`、`AbnormalEffectCategory`、`SoulmarkTagCategory`、`PetSkinSeries`、`EquipType`），以及无独立生命周期的从属结构（`SkillInPet`、`FactorDesignDifficulty`、`EquipBonus`、`SignSubitem`）。
- **`ResourceRef['Xxx']`**：指向独立 `BaseAPIResource` 端点的跨资源关联，避免深层嵌套与循环引用。
- **保留裸 `int`**：仅当源数据缺失对应字典表或编码含义尚未明晰时使用（如 `PetSkin.category_id`、`EquipEffect.newse_id`、`GlossaryEntry.kind`），并在 `description` 中如实说明。

### 4. 源字段取舍示例

- **剔除**：纯客户端 UI 动画控制、声音编号、重复冗余列、可由其他字段直接推导的中间列。
- **保留原始值并诚实标注**：含义未明但疑似承载业务语义的字段暂留原始值，禁止猜测编造语义。例如 `GlossaryEntry.kind`（`术语类型，数值对应的类型尚不明确，这里暂时保留原始值`）、`PetSkin.category_id`（`皮肤稀有度编号；源数据未提供名称或说明`）。
- **保留历史数据并注明背景**：`PetClass`（docstring 明确提示为官方已停止维护的历史字段并举例说明边界）、`Activity`（注明包含已下架历史活动）、`Skill.friend_skill_effects`（注明旧版伙伴系统强化效果）。

---

## 二、字段描述与类 docstring 正反示例

所有 API 可见字段的 `description` 与类 docstring 会直接生成到 OpenAPI、Python SDK docstring 和 TypeScript JSDoc 中，是用户在 IDE 里悬停查看的唯一即时文档。统一使用纯 Markdown 与 JSON 字面量（`null`、`true`、`false`），不用 Python 字面量（`None`/`True`/`False`）或 HTML `<br>`。

### 1. 主键与特殊来源字段

| 场景 | 推荐写法（源码范例） | 避免写法 |
|---|---|---|
| **SeerAPI 合成主键** | 字段：`成就ID，由 SeerAPI 生成，游戏内不存在该ID`<br>类 docstring：`游戏源数据中未提供全局成就 ID，本资源的 id 由 SeerAPI 按规则计算生成，公式为 (类型ID + 1) * 1000000 + 分支ID * 1000 + 成就ID。` | `成就ID`（用户会误以为可在游戏内直接查到该 ID） |
| **SeerAPI 计算生成子主键** | `子类型ID，由 SeerAPI 计算生成（游戏内不存在），公式为：系列ID * 1000 + 子类型ID` | `子类型ID` |
| **不连续 / 跳号主键** | `刻印类型编号（不连续）：0=能力，1=技能，3=全能` | `刻印类型ID`（用户按 `0..2` 遍历会踩空） |
| **特殊语义 / 固定主键** | `PeakPool` docstring：`id 等同于最大可携带数量 count`<br>`PeakSeason.id`：`该赛季的ID，固定为1` | 留空继承基类默认 `资源ID` |
| **易与素材编号混淆的主键** | `PetSkin.id`：`皮肤ID，注意该字段不是头像/立绘等所使用的资源ID`（并在 docstring 提示拼接素材路径请用 `resource_id`） | `皮肤ID` |
| **非主键推算 / 计算字段** | `EidEffect.args_num`：`效果需要的参数数量，从使用该效果的资源中推测得出`<br>`PeakPool.end_time`：`该池的结束时间，由 start_time 加上固定时长计算得出，游戏内没有准确数据` | `参数数量` / `结束时间` |

### 2. 一般字段「IDE 自解释」正反对比

| 维度 | 推荐写法 | 避免写法 |
|---|---|---|
| **业务语境** | `精灵名称`、`技能隐藏效果描述`、`关卡内的规则ID（仅在当前关卡内有效）` | `名称`、`描述`、`规则ID` |
| **`null` 语义** | `技能的学习等级，当该技能无法通过升级获得时为 null`<br>`表示该刻印仅能安装在这些精灵上，null 表示无精灵限制` | `学习等级`、`精灵列表` |
| **生效条件** | `卡牌攻击力，仅当该卡牌为精灵卡时有效，否则为 null`<br>`计数量词，仅在 is_show_num 为 true 时有效` | `攻击力`、`计数量词` |
| **顺序 / 基准 / 单位** | `该精灵在进化链中的位置，从 0 开始`<br>`战斗界面印记图标的显示顺序权重，数值越小越靠前`<br>`该对象描述的是否是百分比加成；为 true 时各项属性为百分比数值` | `进化链位置`、`排序权重`、`是否百分比` |
| **未知 / 历史源字段** | `术语类型，数值对应的类型尚不明确，暂时保留原始值`<br>`Unity 客户端历史格式的魂印描述文本（部分旧魂印专用，应优先使用 analyze_desc）` | 猜测含义或只写 `类型`、`描述2` |

### 3. 类 docstring 写法

- 第一句用一句话概括资源职责与核心内容（进入 OpenAPI Schema `description`）。
- 若存在全局注意点（合成主键公式、`id` 与 `resource_id` 区分、历史停更说明、汇总端点与细分端点的选择建议），另起一段以纯 Markdown 补充。
- 子类不会继承基类的 docstring；每个具体 `BaseAPIResource` 子类都必须写自己的 docstring（`test_api_resources.py` 强制校验）。

---

## 三、常见类型与 ORM 隐蔽约定

- **集合必填校验**：`test_api_array_fields.py` 强制要求所有 API 模型（含内嵌模型）的非空集合字段（`list`/`dict`/`tuple`/`set`）不设置 `default` 或 `default_factory`，使其在 OpenAPI Schema 中为必填。多值 `AssetPathField(..., multiple=True)` 在基类/ORM 侧可带 `default_factory=list`，`_APIResourceMeta` 会自动在 API 侧去除默认值。
- **集合可空边界**：0 条记录默认返回 `[]` / `{}`；仅当 `null` 与 `[]` 存在语义区分（如 `null` 表示“无限制 / 适用于全部 / 该子类型不适用”）时才声明 `list[T] | None`。
- **单值 `AssetPathField` 的 `str | None` 原因**：单值资源路径因共享基类同时服务于 ORM 构造（入库前 `populate_asset_paths` 尚未渲染模板）而带 `default=None` 并标注 `str | None`，但 `populate_asset_paths` 仅按模板渲染字符串、不检查磁盘素材是否存在。因此字段描述**不得**泛写“无对应图标/素材时为 null”，仅在分析器确有显式赋 `None` 规则时才写清具体的 `null` 业务条件（如 `ItemBase.icon_path` 写“未开放的分类为 null”，`NicknameBackgroundBase.icon_path` 写“无昵称框时为 null”）。
- **大整数防溢出**：可能超过 32 位有符号整型上限的计数字段（如 `ItemBase.max`）必须显式指定 `sa_type=BigInteger`。
- **Python 关键字字段**：属性名加尾随下划线，并用 `sa_column_kwargs` + `schema_extra` 保持数据库列名与 JSON 键名一致（如 `SixAttributesBase.def_`、`Soulmark.from_` 使用 `serialization_alias` 与 `validation_alias=AliasChoices(...)`）。
- **ORM 内部代理主键与排序列**：
  - 仅用于数据库关联、不向 API 暴露的自增代理主键，在共享基类或 ORM 上用 `id: int | None = Field(default=None, primary_key=True, exclude=True)`（见 `FactorDesignTaskORM`、`AutocardFieldBuffORM`）。
  - 列表顺序在 ORM 侧通过 `position: int` 列与 `Relationship(..., sa_relationship_kwargs={'order_by': '...position'})` 保证，不在 API 模型中泄露无意义的内部行号。
- **ORM 专属列描述**：纯外键列（`*_id`）与链接表列不强制写 `description`；仅当存在非直觉编码或哨兵值（如 `vipbuff_id: 0 表示无加成`、`resistance_id: 2 表示无抗性类型`）时补充说明。

---

## 四、字段命名规范与改名流程

字段名要让人不看类型就能判断业务语义与基数（适用于 API 模型、ORM 模型、mixin 与内嵌模型）。

### 1. 与源数据命名的关系与基数规则

- **语义清晰优先**：不机械照搬、也不为改而改。源字段名本身准确、符合领域惯例且满足基数规则时可直接沿用；若含糊、缩写晦涩、类型/基数不符或名不副实（如源数据用 `name` 存精灵列表），必须按领域语义重命名。
- **单值 / 集合**：单值用单数（`skill`、`effect`、`pet`）；`list` / `set` / 同质 `tuple` 用复数（`skills`、`effects`、`pets`、`tags`、`types`、`branches`、`subitems`）。
- **字典**：用复数名词或 `值_by_键`（如 `buffs_by_stage`），明确键值关系。
- **反向关系 / 使用记录**：用复数（`PetORM.soulmarks`、`SkillORM.factors`、`skill_effects_in_use`、`usages`）。
- **标量计数 / 布尔**：计数用单数中心词（`use_count`、`ticket_num`）；布尔字段用 `is_*` / `has_*`。
- **API / ORM 同基数**：同一条关系在 API 与 ORM 侧尽量同名同基数（ORM 链接表可用 `skill_links`，API 用语义复数）。

### 2. 同名字段跨模型保持同基数

跨模型使用同一概念时，单值与集合始终区分单复数，避免同名字段在一个模型中是单值、在另一个模型中是列表：

`skill` / `skills` · `pet` / `pets` · `tag` / `tags` · `type` / `types` · `param` / `params` · `achievement` / `achievements` · `branch` / `branches`

### 3. 改名字段标准流程

改名 API 字段属于破坏性变更；不要在无关任务中顺手改名存量字段。确需改名时按以下顺序执行：

1. 同步修改 API 与 ORM 关系名（保留原表名与外键列名；若修改标量列名导致 SQLite 列名变化，须同步修改 `solaris` 分析器并重新生成快照）。
2. 更新 `back_populates`、`Relation(...)`、`order_by`、转换函数构造参数、`solaris` 分析器与测试。
3. 重新生成转换类型存根：`uv run python packages/seerapi-models/scripts/generate_conversion_types.py`。
4. 运行 `seerapi-models` 测试与 `ruff`；如涉及 `solaris` 测试，先确认失败是否与本次改动相关。
5. V2 正式发布后的破坏性改名按 [版本控制](../../../docs/版本控制.md) 处理。不手改 `core/conversion/__init__.pyi` 或各语言 SDK 生成物。
