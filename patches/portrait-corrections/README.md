# Temporary Seer portrait corrections / 临时立绘修正

This optional patch does not change the SeerAPI database or release workflow.

- [立绘错误报告及对照图索引](REPORT.md)
- [逐项证据与指纹](entries.md) · [结构化证据](evidence.json)
- [来源清单](manifest.json) · [按需导出脚本](build.py)
- [正式 Release 和 API 共用发布索引](PUBLICATION.md)

## Export and use / 导出与使用

Use Python 3.10+ with Pillow. Collect the source PNG files as documented in
[the report](REPORT.md), then export to an empty directory outside the checkout:

```sh
python patches/portrait-corrections/build.py --assets /path/to/official-portrait-audit --output /path/to/output
```

The output is a provider-neutral `seer-portrait-corrections` v1
`manifest.json`, 31 flat `portrait-<display-id>.png` assets, and `SHA256SUMS`.
The source manifest in Git is build input, not a downloadable patch source.
Neither PNG nor ZIP is committed. Use a new output directory to export a subset
with repeated `--id` arguments.

A compatible calculator can open the generated directory or fetch
`manifest.json` over HTTPS and resolve each PNG relative to it. The manifest
carries file and decoded-pixel hashes and the official input fingerprints.
Any HTTPS publisher can host the same layout. The calculator need not
call SeerAPI; applying a subset is a consumer operation.
