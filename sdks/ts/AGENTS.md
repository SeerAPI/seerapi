# sdks/ts

`@seerapi/client-v2`：SeerAPI 的 TypeScript SDK。两部分都是生成物——`src/client` 来自 OpenAPI（`@hey-api/openapi-ts`），`src/db` 来自 SQLite schema（`drizzle-kit pull`）。

## 阶段：V2 beta 预发布中（正式版未发布）

- 当前版本为 `200.0.0-beta3`（实时版本见 [package.json](package.json)）；仓库已打全量预发布标签 `v200.0.0b3`，暂无 `client-v2/*` 标签，且 `release-ts.yml` 对标签版本与 `package.json` 的 `version` 做严格相等校验（`200.0.0b3` ≠ `200.0.0-beta3`）。
- 仓库中已提交的 `src/db` 已同步至 V2 SQLite schema（`ac6069e`），`src/client` 仍是 v1 契约的产物；V2 OpenAPI 现已可通过根脚本 `scripts/export_openapi.py`（从 `seerapi-backend` 内存导出到 `output/v2/openapi.json`）与 `scripts/create_schema_db.py` 产出，CI、发布流水线与根 `pnpm run build:ts` 均基于 V2 契约构建。
- 发布由维护者人工决定，见根 [AGENTS.md](../../AGENTS.md)。

## 结构

- `src/client/`：完全由 `openapi-ts` 生成，不手改。
- `src/db/`：`drizzle-kit pull` 生成后，由包内 `scripts/fix-esm-imports.mjs` 补全相对导入的 `.js` 后缀。
- `openapi-ts.config.ts`：输入优先级 `OPENAPI_INPUT` → `../../output/v2/openapi.json` → 远端 `api-data` 仓库地址。
- `drizzle.config.ts`：数据库地址取 `DB_FILE_NAME`，默认 `file:../../schema-only.db`。
- `drizzle/`：`orm-sync` 的中间目录，`drizzle-kit pull` 先写到这里，再把 `*.ts` 移入 `src/db/`。
- `tsconfig.json`：NodeNext、`strict`、`verbatimModuleSyntax`；相对导入必须带 `.js`。

## 命令

```bash
pnpm install
pnpm -C sdks/ts run build   # clean → openapi-ts → orm-sync → tsc
pnpm -C sdks/ts run clean
```

依赖 Node 24 / pnpm 11（见根 `mise.toml`）。包是 ESM-only，`package.json` 的 `exports` 指向 `dist/`。

## 生成规则

- 接口形状只从 `seerapi-models` 来：先改模型 → 产出 OpenAPI / schema-only DB → 再跑 `build`。
- `src/client` 与 `src/db` 里的类型、SDK 方法、表定义都是生成结果；不要在生成文件里补丁。
- `src/db/index.ts` 是手写的薄封装（`createDb`），可以改。
- `orm-sync` 的流程是 `drizzle-kit pull` → 把 `drizzle/*.ts` 移到 `src/db/` → 补 `.js` 后缀；`drizzle/` 只作中间产物。提交前确认表差异符合预期。

完成标准：`tsc` 通过；`dist/` 里出现新资源的方法与类型；`src/db` 的表定义与 `schema-only.db` 实际结构一致。
