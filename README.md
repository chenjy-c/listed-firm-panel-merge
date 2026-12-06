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
