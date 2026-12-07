# Temporary Seer portrait corrections / 临时立绘修正

This optional supplement does not change the SeerAPI database, defaults, or
release workflow. It uses the calculator's existing portrait ZIP v3 contract.

- [立绘错误报告](REPORT.md)
- [逐项证据与指纹](entries.md) · [结构化记录](evidence.json)
- [对照图索引与复现步骤](REPORT.md)
- [修正规则](manifest.json) · [按需打包脚本](build.py)

## Build and import / 打包与导入

Use Python 3.10+ with Pillow. Collect the original source PNG files in the
layout documented in [the report](REPORT.md), then build outside the checkout:

```sh
python patches/portrait-corrections/build.py --assets /path/to/official-portrait-audit --output /path/to/output
```

The script emits a ZIP and a SHA256 sidecar. Verify the sidecar, then use
**数据管理 → 导入立绘补充包** in a calculator version supporting portrait
patch v3. No extraction is needed. The existing import installs the complete
package; `--id` can build a package for selected display IDs, but this does
not make repeated imports additive. For remote import, a future calculator
can fetch the same ZIP and checksum from a separately hosted immutable
release asset. This PR provides no official API endpoint or download hosting.
