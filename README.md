# WorkBuddy skills

本仓库存放从实际数据分析任务中沉淀出来的可复用 WorkBuddy 技能。

## listed-firm-panel-merge

把两份上市公司面板数据（财务控制变量、供应链上下游/客户、高管背景等 `.dta`/`.xlsx`）按"股票代码 + 年份"两个标签变量合并成一份数据。

来源：2026-11 的"上市公司上下游、客户数据匹配 + 财务控制变量合并"任务。该技能固化了本次任务中反复验证的关键判断：

- 数值型 `stkcd=2` 与字符串 `"000002"` 必须先统一成 6 位代码，否则全部失配；
- 用键唯一性决定 `m:1` / `1:m` / `1:1` 合并方向（长表挂公司级变量用 `m:1`）；
- using 侧同名非键变量加后缀，避免被 Stata 静默丢弃；
- 检查 `_merge` 分布并抽查匹配样本。

目录结构：

```
listed-firm-panel-merge/
├── SKILL.md                  # 技能说明与工作流
├── scripts/
│   ├── inspect_keys.py       # 读变量字典、查键唯一性与匹配率
│   └── merge_panel.py        # 按代码+年份合并并写出 .dta
├── assets/
│   └── merge_template.do     # 带中文注释的 Stata 合并模板
└── references/
    └── pitfalls.md           # 踩坑清单
```

安装包：`dist/listed-firm-panel-merge.zip`。

---

## dataset-assessment-method-selection

在做统计检验之前，先全面评估数据集质量、样本分布合理性与前提假设（正态性、方差齐性），再据此选择统计方法、分析流程与关键指标。

来源：2026-12 的"评估数据集并确定分析方法"作业（电商数据：不同性别在各商品类别上的消费金额差异）。该技能固化了以下判断：

- 先评估再选方法：完整性/重复/业务等式/不可能值 → ID 稳定性（识别合成数据）→ 混杂变量与量级差异 → 分布与方差齐性诊断；
- 教学合成数据（ID 被回收复用）只能表述为"交易订单"，不能说"追踪消费者"或做配对分析；
- 分组变量量级差异巨大时是强混杂，不能合并后直接比较，须纳入模型或分层；
- 异方差显著时用 HC3 稳健标准误 / Welch 检验，非参数作验证，log 变换仅作敏感性分析；
- 多重比较做 Bonferroni/FDR 校正，样本充足时"不显著"才可信。

目录结构：

```
dataset-assessment-method-selection/
├── SKILL.md                      # 技能说明与工作流
├── scripts/
│   └── profile_dataset.py        # 通用数据画像脚本
├── references/
│   └── method_selection.md       # 统计方法选择决策表
└── assets/
    └── report_outline.md         # "先评估后给方法"回答模板
```

安装包：`dist/dataset-assessment-method-selection.zip`。
