---
name: listed-firm-panel-merge
description: 将两份上市公司面板数据（如财务控制变量、供应链上下游/客户、高管背景等 .dta/.xlsx）按"股票代码 + 年份"两个标签变量合并成一份数据。当用户要求判断哪份 dta 可合并、说明合并理由、编写带注释的 Stata do 文件或直接产出合并后的 dta 时使用。覆盖键值类型统一（数值 stkcd vs 带前导零字符串代码）、m:1/1:m/1:1 方向判断、同名变量冲突与 _merge 检查。
agent_created: true
---

# Listed Firm Panel Merge / 上市公司面板数据合并

## Overview

把两份以"公司-年度"为粒度的上市公司数据，按股票代码和年份两个键合并成一份数据，并交付：(1) 哪份数据可合并及理由；(2) 带中文注释的 Stata `.do` 文件；(3) 合并后的 `.dta` 数据。该类任务反复踩的坑是代码格式不一致和合并方向选错，本技能把这些判断固化为流程与脚本。

## When to use

- 用户给出两份或多份上市公司数据（`.dta` / `.xlsx` / `.csv`），要求"按代码和年份合并""判断哪份能合并""写 do 文件"。
- 数据粒度是"一家公司某一年"或"公司-年-交易对手"的长表。
- 需要解释合并键、合并方向、`_merge` 状态。

## Workflow

### Step 1 — 先摸清文件，不要相信用户的口头描述

列出用户给出路径下的全部文件，并递归搜索附近的 `.dta` / `.xlsx` / 压缩包 / 说明文本。常见情况：用户说"高管数字背景数据"，实际给的是别的主题数据；或下载包里 dta、xlsx、PDF 论文混在一起，只有 dta 是微观数据。**明确告知用户文件实际内容与其描述是否一致**。

### Step 2 — 读变量字典，定位"标签变量"

用 `scripts/inspect_keys.py` 读两份数据的变量名、中文标签、类型、取值样例、行数与键唯一性。核心判断：

- 公司代码键在两份数据里叫什么（如 `stkcd`、`证券代码`、`股票代码`）；
- 年份键叫什么（`year`、`年份`）；
- 代码是**数值型**（如 `2`）还是**6 位字符串带前导零**（如 `"000002"`）。

### Step 3 — 统一键格式（最容易失配的一步）

**铁律：数值 `stkcd=2` 与字符串 `"000002"` 直接 merge 会全部失配。** 必须先把两边都规范成 6 位字符串：

- Stata：`replace code = string(real(code), "%06.0f")`（数值型先 `tostring`）；
- Python：`s.astype(str).str.strip()` → `pd.to_numeric(..., errors="coerce")` → `.astype(int).astype(str).str.zfill(6)`。

年份统一为数值型，已是数值时用 `capture confirm numeric variable` 守卫以免 `destring` 报错。

### Step 4 — 判断合并方向（m:1 / 1:m / 1:1）

用键的唯一性决定，而不是凭感觉：

| master 唯一性 | using 唯一性 | 方向 | 场景 |
|---|---|---|---|
| 不唯一（长表） | 唯一 | `m:1` | 上下游/客户关系挂财务控制变量（本技能默认） |
| 唯一 | 不唯一（长表） | `1:m` | 以财务面板为主表展开关系 |
| 唯一 | 唯一 | `1:1` | 先把长表 `collapse` 到公司-年再合并 |

检查 using 侧 `duplicates report code year` 必须为 0 重复，否则 `m:1` 报错。

### Step 5 — 写带注释的 do 文件并生成合并数据

以 `assets/merge_template.do` 为模板，按实际变量名替换。必须包含：路径 local、键重命名、格式统一、方向判断注释、`merge ..., gen(_merge)`、`tabulate _merge`、`save`。同名非键变量（如 `行业代码`、`省份`）在 using 侧加 `_财务` 等后缀，避免信息被 Stata 静默丢弃。

用 `scripts/merge_panel.py` 直接产出合并后的 `.dta`（本机 Stata 批处理模式常忽略命令，Python 是可靠兜底）。

### Step 6 — 报告 `_merge` 分布

`_merge==3` 为两边匹配；`_merge==1` 为仅 master 有。未匹配常见原因：年份超出范围、B 股/北交所代码、被剔除的金融/ST 公司。用具体数字报告，并抽查一条匹配样本展示键值与关键变量。

## Resources

### scripts/inspect_keys.py
读取两份数据，打印变量字典、行数、键唯一性、代码格式分布与匹配率。参数：`python inspect_keys.py <file_a> <file_b>`。

### scripts/merge_panel.py
按代码+年份合并两份数据并写出 `.dta`。参数：`python merge_panel.py <master> <using> <output> --code-master 股票代码 --code-using 证券代码 --year-master 年份 --year-using year --how m:1`。默认已实现 6 位代码规范化与同名变量加后缀。

### assets/merge_template.do
带完整中文注释的 Stata 合并模板，含 m:1 主线及 1:m / 先 collapse 再 1:1 的备选段落。

### references/pitfalls.md
详细踩坑清单：代码格式、长表方向、同名变量、Stata 批处理限制、常见未匹配原因与核对话术。按需读取。
