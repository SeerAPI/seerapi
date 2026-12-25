# SeerAPI CLI 示例 (V2)

以下示例假设已安装 `seerapi2`。所有输出为 stdout 上的紧凑 JSON。

## 1. 离线发现资源与筛选参数

```bash
seerapi2 resources
seerapi2 describe pet --fields id,name,head_path,base_stats
```

`describe` 完全离线，返回：
- `filters`：该资源支持的所有业务筛选参数名、类型、约束与说明；
- `assets`：该资源的二进制资源字段与所属平台（`unity` / `flash`）；
- `schema`：实例字段 JSON Schema。

## 2. 按 ID 查询并附带二进制资源完整 URL

```bash
seerapi2 get pet 1 --fields id,name,head_path --with-asset-urls
```

## 3. 使用 V2 业务筛选查询列表

```bash
# 按属性组合、威力区间与必中条件筛选技能
seerapi2 list skill -f type_id=3 -f min_power=100 -f max_power=160 -f must_hit=true --limit 10 --fields id,name,power

# 按多个 ID 精确拉取精灵
seerapi2 list pet --ids 1,2,3 --fields id,name

# 按名称子串搜索并按 ID 倒序取最新 10 条
seerapi2 list pet -f name="布布" --order desc --limit 10 --fields id,name
```

V2 `list` 单页查询返回分页对象 `{"total", "offset", "limit", "items"}`（其中 `total` 为筛选后的总匹配条数）；支持 `--order asc|desc` 指定按 ID 排序方向，翻页使用 `--offset` 与 `--limit`（1–100）。启用 `--all --max-items 50` 自动聚合多页时输出 JSON 数组。

## 4. 资源名或筛选名纠错

```bash
seerapi2 get pets 1
# stderr (exit code 2):
# {"error":"unknown resource","resource":"pets","hint":"run seerapi2 resources","did_you_mean":["pet"]}

seerapi2 list skill -f min_pow=100
# stderr (exit code 2):
# {"error":"unknown filter","resource":"skill","filter":"min_pow","available_filters":[...],"did_you_mean":["min_power"],...}
```

## 5. 二进制资源解析与下载

```bash
seerapi2 --unity-asset-url https://assets.example.com asset url pet/1/head.png
seerapi2 --unity-asset-url https://assets.example.com asset download pet/1/head.png -o ./1.png
```

## 6. 查询快照元数据

```bash
seerapi2 metadata
```
