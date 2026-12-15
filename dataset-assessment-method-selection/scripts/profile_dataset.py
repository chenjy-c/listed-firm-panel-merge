# -*- coding: utf-8 -*-
"""
通用数据画像脚本：在选定统计方法之前，全面评估数据集质量、结构与分布假设。

用法（列名按实际数据替换）：
    python profile_dataset.py <data_path> [--sheet NAME] [--amount 消费金额]
                              [--group 商品类别] [--group2 用户性别] [--id 用户ID]
                              [--price 单价] [--qty 购买数量] [--time 购买时间]

只依赖 pandas / numpy / scipy；statsmodels 可选（用于预检验 ANOVA）。
输出为纯文本，便于直接读取并据此写评估结论。
"""
import sys
import io
import argparse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import pandas as pd
import numpy as np
from scipy import stats


def sec(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def load(path, sheet=None):
    if str(path).lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path, sheet_name=sheet or 0)
    return pd.read_csv(path, encoding="utf-8-sig")


def profile(df, args):
    sec("1. 基本结构")
    print("行数:", len(df), " 列数:", df.shape[1])
    print("列名:", list(df.columns))
    print("\ndtypes:\n", df.dtypes.to_string())

    sec("2. 缺失值")
    na = df.isna().sum()
    print(na[na > 0].to_string() if na.sum() else "无缺失")

    sec("3. 重复")
    print("完全重复行:", int(df.duplicated().sum()))

    # 业务等式一致性：因变量 = 单价 × 数量
    if args.amount and args.price and args.qty and all(c in df for c in (args.amount, args.price, args.qty)):
        sec("4. 业务等式一致性")
        lhs = pd.to_numeric(df[args.amount], errors="coerce")
        rhs = pd.to_numeric(df[args.price], errors="coerce") * pd.to_numeric(df[args.qty], errors="coerce")
        diff = (lhs - rhs).abs()
        print(f"{args.amount} = {args.price} × {args.qty} 最大误差:", diff.max())
        print("不成立行数(误差>0.01):", int((diff > 0.01).sum()))

    # 不可能值
    sec("5. 不可能值 / 取值范围")
    for c in df.select_dtypes(include=[np.number]).columns:
        s = pd.to_numeric(df[c], errors="coerce")
        print(f"{c}: min={s.min()} max={s.max()} 负值数={int((s < 0).sum())}")
    if args.time and args.time in df:
        t = pd.to_datetime(df[args.time], errors="coerce")
        print(f"{args.time}: {t.min()} ~ {t.max()} 解析失败={int(t.isna().sum())}")

    # ID 是否为稳定标识
    if args.id and args.id in df:
        sec("6. ID 稳定性（是否合成/回收复用的关键判断）")
        n_id = df[args.id].nunique()
        print(f"{args.id} 唯一值数:", n_id)
        attr_cols = [c for c in (args.group2, "用户性别", "用户年龄", "用户城市", "用户姓名")
                     if c and c in df and c != args.id]
        if attr_cols:
            inconsistent = df.groupby(args.id)[attr_cols].nunique().gt(1).any(axis=1).sum()
            print(f"对应多个不同属性的 ID 数: {int(inconsistent)} / {n_id}")
            print("=> 若该值偏高，说明是按行随机生成的合成数据，ID 不是稳定个体，不能做配对/重复测量分析。")

    # 分组量级
    if args.amount and args.group and args.group in df:
        sec("7. 分组量级（识别混杂变量）")
        g = df.groupby(args.group)[pd.to_numeric(df[args.amount], errors="coerce")]
        print(g.agg(["count", "mean", "median", "std", "min", "max"]).to_string())
        print("=> 若各组均值量级差异巨大，该分组变量是强混杂，不能合并后直接比较。")

    # 因变量分布
    if args.amount and args.amount in df:
        s = pd.to_numeric(df[args.amount], errors="coerce").dropna()
        sec("8. 因变量分布诊断")
        print(f"偏度={stats.skew(s):.3f} 峰度={stats.kurtosis(s):.3f}")
        if len(s) <= 5000:
            print("Shapiro-Wilk:", stats.shapiro(s))
        else:
            sub = s.sample(5000, random_state=0) if len(s) > 5000 else s
            print(f"Shapiro-Wilk(抽样5000，N过大时p可能不准):", stats.shapiro(sub))
        print("D'Agostino:", stats.normaltest(s))
        q1, q3 = s.quantile([0.25, 0.75])
        iqr = q3 - q1
        out = ((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum()
        print(f"IQR 离群点比例: {out / len(s) * 100:.2f}%")
        logs = np.log(s[s > 0])
        print(f"log 变换后: 偏度={stats.skew(logs):.3f} 峰度={stats.kurtosis(logs):.3f}")
        print("=> log 会把估计量从‘均值差’变成‘几何均数之比’，改变解释，仅作敏感性分析。")

    # 单元格样本量与方差齐性
    if args.amount and args.group and args.group2 and all(c in df for c in (args.amount, args.group, args.group2)):
        sec("9. 单元格样本量与方差齐性")
        cells = [g for _, g in df.groupby([args.group2, args.group])[pd.to_numeric(df[args.amount], errors="coerce")]]
        cells = [c.dropna() for c in cells if len(c) > 1]
        print("单元格数:", len(cells), " 各单元格 n 范围:", min(map(len, cells)), "~", max(map(len, cells)))
        try:
            print("Levene 方差齐性:", stats.levene(*cells, center="median"))
        except Exception as e:
            print("Levene 计算失败:", e)
        try:
            import statsmodels.api as sm
            import statsmodels.formula.api as smf
            d = df.rename(columns={args.amount: "_y", args.group: "_g", args.group2: "_h"})
            m = smf.ols("_y ~ C(_h) * C(_g)", data=d).fit()
            print("\n双因素 ANOVA(普通):\n", sm.stats.anova_lm(m, typ=2).to_string())
            try:
                print("\n双因素 ANOVA(HC3 稳健):\n", sm.stats.anova_lm(m, typ=2, robust="HC3").to_string())
            except Exception as e:
                print("HC3 计算失败:", e)
        except Exception as e:
            print("statsmodels 预检验跳过:", e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_path")
    ap.add_argument("--sheet", default=None)
    ap.add_argument("--amount", default="消费金额")
    ap.add_argument("--group", default="商品类别")
    ap.add_argument("--group2", default="用户性别")
    ap.add_argument("--id", default="用户ID")
    ap.add_argument("--price", default="单价")
    ap.add_argument("--qty", default="购买数量")
    ap.add_argument("--time", default="购买时间")
    args = ap.parse_args()
    df = load(args.data_path, args.sheet)
    profile(df, args)


if __name__ == "__main__":
    main()
