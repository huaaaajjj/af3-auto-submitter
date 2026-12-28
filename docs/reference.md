# 文件、数据与验证

[返回 README](../README.md) · [图文使用指南](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/) · [版本记录](https://github.com/huaaaajjj/af3-auto-submitter/releases)

本文记录 [v5.0.20 脚本](../af3-auto-submitter.user.js) 的文件格式、匹配规则和本地限制。下文区分脚本的本地限制和官网的导入限制。官网会单独校验上传内容和账号额度。

## 批次文件

脚本以 UTF-8 读取 FASTA，忽略空行，去除序列行内空白，校验 20 种标准氨基酸的 ASCII 字母后转大写。每个标题下的每个非空序列行各自生成一条 `proteinChain`，`count` 为 `1`。每链最多 2700 个残基，一个任务合计最多 3000 个。少于 4 个残基的链会在生成前单独提醒：取消则不写文件，继续则保留原序列和 JSON。遇到非法记录会报告行号并停止生成。

| 文件 | 内容与用途 |
| --- | --- |
| `<文件名>_part001.fasta` | 最多 30 个任务。保留原始标题，每条链独占一行 |
| `<文件名>_part001.json` | 官网任务数组，`dialect` 为 `alphafoldserver`，`version` 为 `1`，`modelSeeds` 为空数组 |
| `manifest.json` | 来源、文件校验值、原始标题、实际任务名、链长、导入尝试、账号和预测状态 |
| `results/` | 生成批次时创建的空目录。请自行放入官网下载的结果 ZIP |

实际任务名由原标题生成。脚本合并连续空白，将不支持的字符替换为下划线，长度限制为 100 个字符。同一输入内重名时加序号。官网搜索请使用实际任务名。单个输入文件、每个分批文件和清单各自最多 50 MiB，一次最多 10,000 批。[EMBL-EBI 官方教程](https://www.ebi.ac.uk/training/online/courses/alphafold/alphafold-3-and-alphafold-server/alphafold-server-your-gateway-to-alphafold-3/advanced-features-of-alphafold-server/)还说明：单个 JSON 文件最多导入 100 个任务，History 最多保存 500 个草稿。本脚本每批最多 30 个任务；账号的草稿总数由官网在导入时校验。

### 进度记录

清单格式为 `af3-fasta-batches`，格式版本为 `1`。新清单使用 `settings.sequenceFormat` 值 `protein-lines`。较早版本保存的分链结果从原 JSON 读取，避免把旧 FASTA 的换行重新解析为多条链。

| 字段 | 说明 |
| --- | --- |
| `generationComplete` | 本地分批输入已全部写入 |
| `revision` | 每次保存清单前校验磁盘版本，发现其他页面已修改时停止写入 |
| `batches[].attempts[]` | 每次导入的账号、时间、阶段、保存标记和结果。`saveClickedAt` 在点击保存前写入，核实结果要看历史和确认记录 |
| `batches[].jobs[]` | `header` 为原标题，`name` 为实际任务名。每项还包含链长、任务 ID、导入与预测状态，以及各阶段时间 |
| `batches[].accountHistory[]` | 其他账号的历史记录。`batches[]` 主记录保存该批最近使用的账号，摘要按主记录计数 |
| `lastHistoryCheck` | 最近核对的账号、时间、筛选范围和匹配情况 |
| `importComplete` | 所有任务都已核实导入 |
| `predictionComplete` | 所有任务都已核实完成 |
| `predictionFinished` | 所有任务均已完成或失败 |

`importedAt`、`submittedAt`、`completedAt` 分别对应导入、提交和完成。含 `accountHistory` 的目录请用 v5.0.13 或更新版本打开。恢复时校验清单和分批文件。当前页面关闭后需要重新选择目录并授权。请避免在多个页面或浏览器中同时处理同一目录。

## 历史核对与结果选择

- **核对范围**　清空 `Search History`。核对保留当前有效状态并排除 `Examples`，当没有有效选择时使用所有可用的非示例状态。读取历史和按日期查找时会将官网每页数量设为 100，结束后保留此设置。扫描期间改账号、排序、筛选或页大小可能中止操作。
- **同名任务**　脚本结合导入账号、已保存的任务 ID 和本次草稿保存证据核对历史。缺少可靠依据时保留待核对状态。没有脚本导入记录的同名任务需要在官网自行核对。核对历史时，缺少身份依据的 `In progress` 任务会保留原记录，不影响其他可核实任务的更新；待官网显示结果后可重新核对。
- **短链草稿**　提交时，脚本根据已打开的批次清单识别当前账号下匹配的草稿。若任一蛋白链少于 4 个残基，脚本保留该草稿、不发起预测、不占用本次提交数量，并在汇总和日志中记录任务名及原因。没有打开清单时，无法从 History 列表判断链长。
- **提交前检查**　脚本等到预览和确认按钮就绪后再提交。草稿名称与预览不符、预览显示剩余额度为 0，或重跑时目标行发生变化，脚本都会停止。
- **提交确认**　每次仅点击一次官网提交按钮。脚本等待新的 `Job successfully launched.` 通知，最多等待 60 秒。草稿还要等目标行移出列表。成功后列表未刷新时保留成功计数并停止。页面重载会清空本页锁定，请先核对历史。
- **日期查找**　按官网 `Modified` 日期筛选，包含起止两天。日期无法识别的行不进入结果。脚本确认按修改时间从新到旧排列时，可在越过起始日期后结束扫描。其他排序需要遍历全部分页。
- **批次选择**　按打开的清单、当前账号、已确认导入的任务名和 ID 关联查找结果。同一天可包含多个批次，同一批次也可能分布在多天。批号来自 `batches[].index`。
- **官网勾选**　应用选择会先清空官网原勾选，再核对目标身份和数量。无法取得唯一 ID 时，脚本需跨页排查同名且修改时间相同的行。若中途停止或出错，可能只勾选了部分任务。逐个下载队列仅在当前页面有效。

## ZIP 与 CSV

### 清单关联和排序

脚本递归扫描所选目录。预览只显示前 60 个目录或 ZIP 路径，超出部分仍计入总数。确认读取后，脚本在本地解析 ZIP 内的任务请求、汇总置信度和可用的详细数据 JSON。

1. 优先读取所选目录自己的有效 `manifest.json`。如果没有清单，而且所选目录位于本页已打开批次的 `results/` 中（含该目录本身），则只读使用原批次清单。独立文件夹不借用无关清单。
2. 优先将请求里的任务名与清单中的 `name` 精确匹配。没有精确匹配时，移除结果内部任务目录名末尾的 `_数字`，将目录名与原始标题分别转小写并去掉非英文字母、非数字字符。只能接受唯一候选。
3. 同一 `job` 在不同 ZIP 中有互相冲突的任务名、序列、链类型或展开后的链数，或有多个匹配候选时，脚本停止生成报告。不同子目录中的同名 ZIP 可由相对路径 `source_zip` 区分。
4. 汇总表先按清单顺序列出匹配任务，随后按 `job` 排列其余结果。无清单时按 `job` 排序。`in_fasta` 的 `yes` / `no` 只表示本地清单匹配情况，无清单时留空。提取操作不会修改预测记录。

### 怎样读表

| 文件 | 位置与内容 |
| --- | --- |
| `all_scores.csv` | 所选目录根。每个 `job` 取 `ranking_score` 最高的模型，同分时依次按 ZIP 相对路径和包内汇总 JSON 路径的字典序取第一条 |
| `all_scores_all_models.csv` | 所选目录根。按任务和模型编号排列全部记录，保留重复模型和来源路径 |
| `all_scores_missing.csv` | 所选目录根。列出未匹配的清单任务。无清单或无缺失时都只有表头 |
| `*_scores_best.csv` | 对应 ZIP 旁。包内各任务的最佳模型，按分数降序 |
| `*_scores_pairs.csv` | 对应 ZIP 旁。各模型的有向链对指标，排除同一条链与自身的组合 |

`all_scores.csv`、`all_scores_all_models.csv` 和 `*_scores_best.csv` 都包含分数及按链字段。`n_chains` 和 `chain_ids` 来自汇总置信度 JSON，ID 列表保持原顺序；按链列名使用这些 ID，不假定只有 `A`、`B`。

| 字段 | 来源与解释 |
| --- | --- |
| `n_chains`、`chain_ids` | 汇总 JSON 的实际链数及链 ID；ID 用分号连接 |
| `iptm`、`ptm`、`ranking_score`、`fraction_disordered`、`has_clash` | 官网结果 JSON 中的模型级字段 |
| `chain_sequence_ID`、`chain_length_ID` | 每条输出链的序列字符串及整数链长（字符数），按 ID 对齐已知请求链。配体、离子、额外糖链或缺少请求时，对应字段留空 |
| `chain_iptm_*`、`chain_ptm_*` | 按链 ID 展开的每链字段 |
| `pair_iptm_*`、`pair_pae_min_*` | 按链 ID 展开的有向链对非对角项 |
| `interface_iptm` | 仅双链时取原 JSON 的 `chain_pair_iptm[0][1]`；单链或三链及以上留空。多链接口使用官网 `iptm` 和有向 `pair_*`，不另造聚合值 |
| `n_tokens`、`n_atoms`、`plddt_mean`、`plddt_min`、`pae_inter_min`、`pae_inter_mean` | 详细数据中的 token 数、原子数、原子 pLDDT 及跨链 token PAE 统计。缺详细数据时留空 |
| `long_peptide`、`long_peptide_len`、`short_peptide`、`short_peptide_len` | 仅单/双链兼容，按请求展开后第 1、2 条链取值，不按长度重排，不判定生物学角色。三链及以上全部留空 |
| `receptor_len`、`peptide`、`peptide_len` | 汇总表中的旧字段别名，分别对应 `long_peptide_len`、`short_peptide`、`short_peptide_len`；三链及以上全部留空 |

任务请求必须是 AlphaFold Server 的单任务数组。每个实体需且仅需一个 `proteinChain`、`rnaSequence`、`dnaSequence`、`ion` 或 `ligand` 对象。`count` 缺省为 `1`，显式 `null` 无效；须为正安全整数，跨所有类型展开后最多 100 条链。三类序列必须是最多 100,000 字符的字符串；配体和离子没有序列。按请求顺序连续生成官网 mmCIF 链 ID：第 1、26、27、28、100 条链分别为 `A`、`Z`、`AA`、`BA`、`VC`，不是 Excel 的列号规则。

序列按生成的 ID 对齐汇总 JSON，而不是照汇总数组的下标分配。请求存在时，所有展开的请求链 ID 必须出现在汇总中，否则停止提取，不写报告。服务端可生成不在顶层请求中的额外链（例如糖链）；这些链仍保留官网分数及链对指标，但序列和链长留空。缺少请求仍导出指标，序列和 `chain_length_ID` 留空。缺失链长不以 `0` 代替；仅旧单/双链兼容字段的缺失序列长度可能保留 `0`。

CSV 使用带 BOM 的 UTF-8 和 CRLF 换行。缺失值留空。文本中的逗号、引号和换行会转义。可能被电子表格当作公式的文本前会加单引号。原始序列可能出现在报告中，分享前请检查内容。

### 读取与耗时

脚本按文件在 ZIP 中的位置顺序解析，用最多 32 MiB 的读取窗口复用相邻数据。小包可直接复用文件尾部，单个条目超过窗口时分块读取。详细 JSON 逐条计算，汇总时按原有文件名顺序排列，压缩包内的存放顺序不影响同分选择或链对表顺序。

每包完成后，`DEBUG` 日志列出总耗时、文件读取次数和耗时、解压和校验耗时、JSON 解码和解析耗时、统计耗时，以及解析时是否检测到页面在后台。读取次数按脚本发起的文件分段读取计数。总耗时还包括目录检查和任务调度等开销，可能大于各项之和。

勾选「跳过已解析的 ZIP」后，确认写入时会在所选目录保存 `.af3-zip-parse-cache.json`（最多 128 MiB）。以后勾选该项并选同一目录时，按 ZIP 的相对路径、大小和修改时间复用已解析记录；新包、变动的包或无法复用缓存的包照常解析。汇总仍使用现有 ZIP 和当前清单，删除 ZIP 后旧记录不会计入。此前未启用缓存导出的 CSV 不作为缓存。取消勾选可强制重解析。如果替换 ZIP 时保留了原大小和修改时间，请删除缓存后再勾选，以免后续复用旧记录。缓存留在本地，可能含原始序列，分享目录前请检查。

v5.0.20 将 ZIP 解析缓存格式升级为版本 `2`。启用缓存时，升级后的首次成功提取并确认写入会一次性重建旧缓存；`chain_ids` 与 `n_chains` 不符，或每链序列/链长字段无效的缓存记录会重新解析对应 ZIP。已有 CSV 和 ZIP 不会被删除，CSV 仍按确认的路径覆盖；该缓存选项仍需主动勾选。

### 支持范围与上限

目录读写需要 File System Access 和 Web Locks。解压 DEFLATE 条目时，脚本在内存中补上 gzip 头尾，通过浏览器的 `DecompressionStream('gzip')` 同时解压和校验 CRC。仅支持普通单卷、非 ZIP64、未加密的 stored 或 deflate ZIP。

| 检查项 | 每次提取的上限 |
| --- | --- |
| 目录扫描 | 1,000 个目录、100,000 个条目、32 层子目录、1,000 个 ZIP |
| 单个 ZIP | 小于 4 GiB，中央目录最多 32 MiB |
| 读取的 JSON | 单个文件及其压缩数据各最多 128 MiB，每个 ZIP 内相关 JSON 解压后合计最多 2 GiB |
| 记录与输出 | 100,000 条模型记录、1,000,000 条有向链对记录，全部 CSV 合计最多 128 MiB |

脚本只校验解析的 JSON 条目的长度和 CRC。读取窗口即使覆盖 CIF、MSA 等其他文件，也不会解压或校验这些文件。所有输入解析成功后才请求写入确认。文件逐个保存，中途停止或写入失败时，已经完成的 CSV 会保留。

## 本地验证与发布

安装和测试以 `af3-auto-submitter.user.js` 为准。`af3-auto-submitter.meta.js` 仅含更新元数据。`af3-auto-submitter.js` 和 `af3-auto-submitter.dev.user.js` 是内容相同的旧地址兼容副本。正式更新由本仓库 `main` 分支提供，发布时使用对应的版本标签和 [GitHub Release](https://github.com/huaaaajjj/af3-auto-submitter/releases)。

在仓库根目录执行以下命令检查语法、发行文件、指标计算和改动格式。

```sh
node --check af3-auto-submitter.user.js
python -I -X utf8 test_release.py
node test_score_core.mjs
git diff --check
```

完整浏览器回归使用本地模拟页面和隔离的浏览器配置，不需要官网账号或预测额度。需要 Edge、Chrome 或 Chromium，可用 `AF_TEST_BROWSER` 指定浏览器可执行文件。部分场景包含真实超时等待，整套测试需要数分钟。

```sh
python -I -X utf8 test_submission.py
python -I -X utf8 test_download.py
python -I -X utf8 test_fasta.py
python -I -X utf8 test_select_batch.py
python -I -X utf8 test_score_extraction.py
```

图文指南中的新版面板截图来自本地模拟页面。历史案例截图对应当时的实际操作，完成数量以案例中标出的核对结果为准。
