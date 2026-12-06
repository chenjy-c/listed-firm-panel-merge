# -*- coding: utf-8 -*-
"""
读取两份数据（.dta / .xlsx / .csv），打印变量字典、规模、键唯一性与匹配率。
用法: python inspect_keys.py <file_a> <file_b>
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pandas as pd
import pyreadstat

CODE_CANDIDATES = ["证券代码", "股票代码", "stkcd", "code", "代码", "StockCode"]
YEAR_CANDIDATES = ["year", "年份", "Year", "会计年度"]


def read_any(path):
    low = path.lower()
    if low.endswith(".dta"):
        df, meta = pyreadstat.read_dta(path)
        return df, meta.column_labels
    if low.endswith(".xlsx") or low.endswith(".xls"):
        xls = pd.ExcelFile(path)
        sheet = xls.sheet_names[0]
        df = pd.read_excel(path, sheet_name=sheet)
        for sentinel in ["更多数据", "版权", "备注:"]:
            mask = df.astype(str).apply(lambda c: c.str.contains(sentinel, na=False)).any(axis=1)
            df = df[~mask]
        return df, [None] * len(df.columns)
    if low.endswith(".csv"):
        df = pd.read_csv(path)
        return df, [None] * len(df.columns)
    raise ValueError(f"不支持的文件类型: {path}")


def norm_code(s):
    s = s.astype(str).str.strip()
    num = pd.to_numeric(s, errors="coerce")
    out = s.copy()
    m = num.notna()
    out.loc[m] = num.loc[m].astype(int).astype(str).str.zfill(6)
    return out


def guess(columns, candidates):
    for c in candidates:
        for col in columns:
            if str(col).lower() == c.lower():
                return col
    return None


def profile(tag, path):
    print("=" * 70)
    print(f"[{tag}] {path}")
    try:
        df, labels = read_any(path)
    except Exception as e:
        print("  读取失败:", repr(e))
        return None
    print(f"  shape = {df.shape}")
    for c, lab in zip(df.columns, labels):
        s = df[c]
        sample = s.dropna().iloc[:3].tolist()
        sample = [str(x)[:30] for x in sample]
        print(f"   - {str(c):28s} | label={lab!r:30s} | dtype={str(s.dtype):9s} | e.g. {sample}")
    return df


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    a = profile("A", sys.argv[1])
    b = profile("B", sys.argv[2])
    if a is None or b is None:
        return
    ca, cb = guess(a.columns, CODE_CANDIDATES), guess(b.columns, CODE_CANDIDATES)
    ya, yb = guess(a.columns, YEAR_CANDIDATES), guess(b.columns, YEAR_CANDIDATES)
    print("\n=== 推断的键 ===")
    print(f"  A: code={ca}, year={ya}")
    print(f"  B: code={cb}, year={yb}")
    if not all([ca, cb, ya, yb]):
        print("  有键未识别，请手工指定并修改脚本中的候选列表。")
        return
    for df, c, y, tag in [(a, ca, ya, "A"), (b, cb, yb, "B")]:
        codes = norm_code(df[c])
        years = pd.to_numeric(df[y], errors="coerce")
        keys = pd.DataFrame({"code": codes, "year": years}).dropna()
        print(f"\n  [{tag}] 代码长度分布: {codes.str.len().value_counts().sort_index().to_dict()}")
        print(f"  [{tag}] 年份范围: {years.min()} - {years.max()}")
        print(f"  [{tag}] 行数={len(df)}, 唯一(代码,年份)={keys.drop_duplicates().shape[0]}, "
              f"重复键={keys.duplicated().sum()}")


if __name__ == "__main__":
    main()
