# AF3 Auto Submitter

在 [AlphaFold Server](https://alphafoldserver.com/) 上分批导入 FASTA、提交草稿、重跑失败任务，并把下载的结果 ZIP 汇总为 CSV。脚本通过 Tampermonkey 运行，面板支持中文、英文、日文、韩文、西班牙文和法文。

**[安装或更新 v5.0.20](https://raw.githubusercontent.com/huaaaajjj/af3-auto-submitter/main/af3-auto-submitter.user.js)** · [图文使用指南](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/) · [版本记录](https://github.com/huaaaajjj/af3-auto-submitter/releases) · [反馈问题](https://github.com/huaaaajjj/af3-auto-submitter/issues)

本项目基于 [Jiang Siyuan 的 AF3 Auto Submitter](https://github.com/siyuanj/af3-auto-submitter) 开发。感谢原作者开放源码，详见[致谢](#致谢)。

## 从哪一步开始

| 你手上已有 | 下一步 |
| --- | --- |
| 一个 FASTA 文件 | [先在本地生成批次](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/#fasta)，检查任务数和链数 |
| 以前生成的 `af3_…` 目录 | [打开已有批次文件夹](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/#resume)，核对官网历史后继续 |
| 官网草稿或失败任务 | [筛选目标任务并确认提交](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/#submit)，可以跳过 FASTA 步骤 |
| 已完成的预测 | [按日期查找并勾选](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/#downloads)，手动点击官网 `Download` |
| 一个或多个结果 ZIP | [选择文件夹提取 CSV](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/#csv)，无需解压、重新打包或安装 Python |

## 安装与更新

1. 在桌面版 Edge 或 Chrome 中安装 [Tampermonkey](https://www.tampermonkey.net/)，按浏览器提示允许用户脚本运行。
2. 点击[安装正式版](https://raw.githubusercontent.com/huaaaajjj/af3-auto-submitter/main/af3-auto-submitter.user.js)，在 Tampermonkey 中确认。只启用一份 AF3 脚本。
3. 打开 [AlphaFold Server](https://alphafoldserver.com/)，登录并刷新。保留官网英文界面，关闭自动翻译。看到「AF3 自动助手 v5.0.20」后，核对顶部邮箱和官网剩余额度。

**从旧版升级时先备份脚本和脚本数据。** 请保留原条目。如果安装器显示「新安装」，可把完整新版源码粘贴到原脚本编辑器并保存。新建条目可能无法读取原来的账号、备注和额度记录。[查看权限与升级说明](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/#install)

## 第一次使用

### 1. 用示例检查格式

选择 [example.fasta](example.fasta) 或将下方内容保存为 UTF-8 纯文本。示例只用于检查格式，完成本地生成后就可以停下。

```fasta
>protein_A
ACDEFGHIKLMNPQRSTVWY
>protein_B
GAVLIPFYWSTCMNQDEKRH
```

每个 `>名称` 开始一个任务，标题下每个非空序列行代表一条蛋白链。示例会生成 **2 个单链任务**。如果把两行序列放在同一标题下，就会得到 **1 个双链任务**。同一条长链请写在一行，避免折行后被拆成多条链。

脚本会在生成前检查 AlphaFold Server 的蛋白链下限：少于 4 个氨基酸的链会弹出提醒。选择取消不会写入文件；选择继续会保留 JSON。提交预测时，请打开对应批次目录并使用导入时的账号；脚本会跳过清单中匹配的含短链草稿，并在汇总和日志中说明原因。每链最多 2700 个残基，每个任务合计最多 3000 个残基；每批最多 30 个任务。

### 2. 生成批次，按需保存草稿

1. 在「FASTA 分批导入」选择文件，点击 **生成并选择保存目录**，授权一个父目录。脚本在本地创建 `af3_…/` 子目录，每批最多 30 个任务。用上面的示例应看到「生成 2，已导入 0」。
2. 准备上传自己的任务时，确认账号、关闭官网弹窗并清空 `Search History`。点 **导入下一批为草稿**，核对批次号和数量再确认。此时序列会发给官网校验，保存草稿不会启动预测。
3. 等待官网列表刷新，点 **核对官网历史 / 更新记录**。检查该批是否显示「已确认导入」。保留整个批次目录，后续可用里面的 `manifest.json` 恢复进度。

> [!IMPORTANT]
> 从批次右侧的「⋯」选择 **导入此批次** 时，首次导入会直接上传到当前账号。若提示「需核对历史」或保存超时，请先核对官网记录，避免重复上传。

### 3. 提交前检查任务范围

用官网 `Search History` 把列表缩小到目标任务。**官网复选框只用于下载，不能限制提交范围。** 首次建议将「本次数量」改成 `1`，检查账号和额度，再选择对应按钮。

| 面板操作 | v5.0.20 自动选择的 History 标签 |
| --- | --- |
| 导入草稿、提交草稿 | `Saved draft` |
| 重跑失败任务 | `Failed` |
| 查找任务、选择当前批次、应用到官网勾选、下一任务 | `Completed` |
| 核对官网历史 / 更新记录 | 保留有效状态，排除 `Examples`。无有效选择时选中所有可用的非示例状态 |

**确认运行摘要后，提交或重跑会消耗官网额度。** 「已提交」表示官网接受了请求。等官网显示 `Completed`，清空搜索，将 `Completed` 纳入核对范围，再更新记录。停止操作无法撤回已经发送的请求。

### 4. 下载结果并汇总

在「下载任务」按官网 `Modified` 日期查找，起止当天都包含在内。选好任务和下载方式，点 **应用到官网勾选**，复核后手动点击官网 **Download**。分开下载时，每保存一个 ZIP 再点「下一任务」。

把 ZIP 集中放进 `results/` 或独立文件夹，子目录也会扫描。点 **选择 ZIP 文件夹 / 提取 CSV…**，先确认扫描范围，再确认输出和覆盖路径。在所选目录中打开 `all_scores.csv` 查看每个任务的最佳模型，或打开 `all_scores_all_models.csv` 查看全部模型。

`all_scores.csv`、`all_scores_all_models.csv` 和 `*_scores_best.csv` 都按结果 JSON 的链 ID 导出 `chain_sequence_ID` 与 `chain_length_ID`。请求中的 `count` 按原顺序展开为独立链；配体、离子、额外糖链或缺少请求时，对应字段留空。`long_peptide` / `short_peptide` 等旧字段仅兼容单/双链，三链及以上留空。`interface_iptm` 仅为双链别名；多链接口看官网 `iptm` 和有向 `pair_*`，不另造聚合分数。

如果会反复向同一个目录添加 ZIP，请在提取前勾选 **跳过已解析的 ZIP**。首次勾选并确认保存时会建立本地缓存；下次选同一目录时，未变化的 ZIP 不会重新解压，但它们仍会纳入 CSV 汇总。升级到 v5.0.20 后，启用缓存时首次成功提取并确认写入会一次性重建旧缓存。不会删除已有 CSV 或 ZIP，CSV 仍按确认的路径覆盖；缓存仍需主动勾选，取消勾选可强制重解析。

## 遇到问题

| 现象 | 先做什么 |
| --- | --- |
| 没看到面板 | 检查扩展的站点权限、用户脚本开关及当前访问的域名。无痕窗口还需单独授权 |
| 刷新后找不到批次 | 点「打开已有批次文件夹」，选择直接包含 `manifest.json` 的目录，保留原文件名和内容 |
| 超时、部分导入或「需要人工核对」 | 先导出日志，核对官网历史和实际额度。确认结果前不要重传或反复点 `Confirm` |
| 「选择当前批次」没有匹配 | 确认原账号、目录、日期和搜索条件。若缺任务 ID，清空搜索并核对历史，然后重新查找 |
| ZIP 解析很慢 | 在「日志」中找到 `DEBUG` 级别的「ZIP 解析完成」，查看文件读取次数、各阶段耗时和页面是否在后台 |
| 缺失表只有表头 | 查看提取时是否显示「已关联清单」。未关联时无法判断是否有任务缺失 |

[更多排查方法](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/#faq) · [文件格式、指标、资源限制和本地测试](docs/reference.md) · [50 个任务的历史示例](https://huaaaajjj.github.io/af3-auto-submitter/docs/tutorial/#start)

## 数据与隐私

- 本地生成和 CSV 提取均在浏览器内完成。导入时会向 AlphaFold Server 发送当前批次的序列，请只上传有权提交的数据，并遵守官网使用规则与额度限制。
- 账号、备注和额度记录保存在本机 Tampermonkey 存储中。脚本不保存登录密码或 Cookie。账户页的预计额度仅作参考，以官网 `Remaining jobs` 为准。
- 日志只保留本页最近 500 条。刷新前可点「日志 → 导出全部日志」。反馈问题前请遮盖邮箱、任务名和本地文件名。

## 致谢

感谢 **[Jiang Siyuan（@siyuanj）](https://github.com/siyuanj)** 创建并以 MIT 许可证开源 **[siyuanj/af3-auto-submitter](https://github.com/siyuanj/af3-auto-submitter)**。原项目提供了草稿批量提交、失败任务克隆重跑、运行前确认、暂停与继续、多语言面板等功能，为本项目奠定了基础。

[huaaaajjj 维护的这个分支](https://github.com/huaaaajjj/af3-auto-submitter) 在此基础上增加了 FASTA 分批导入、历史核对、按日期勾选结果和本地 CSV 汇总等功能。本页安装和更新链接均指向这个分支。

[MIT License](LICENSE) · Copyright (c) 2026 Siyuan Jiang
