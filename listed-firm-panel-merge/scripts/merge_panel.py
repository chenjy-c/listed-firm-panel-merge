# -*- coding: utf-8 -*-
"""
按 公司代码 + 年份 合并两份上市公司数据，写出 .dta。
默认把代码规范成 6 位字符串，并把 using 侧同名非键变量加后缀，避免静默丢列。

用法:
  python merge_panel.py <master> <using> <output> \
      --code-master 股票代码 --code-using 证券代码 \
      --year-master 年份 --year-using year --how m:1
"""
import sys, io, argparse
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
import pandas as pd
import pyreadstat


def read_any(path):
    low = path.lower()
    if low.endswith(".dta"):
        return pyreadstat.read_dta(path)[0]
    if low.endswith((".xlsx", ".xls")):
        df = pd.read_excel(path, sheet_name=0)
        for sentinel in ["更多数据", "版权"]:
            mask = df.astype(str).apply(lambda c: c.str.contains(sentinel, na=False)).any(axis=1)
            df = df[~mask]
        return df
    if low.endswith(".csv"):
        return pd.read_csv(path)
    raise ValueError(f"不支持的文件类型: {path}")


def norm_code(s):
    s = s.astype(str).str.strip()
    num = pd.to_numeric(s, errors="coerce")
    out = s.copy()
    m = num.notna()
    out.loc[m] = num.loc[m].astype(int).astype(str).str.zfill(6)
    return out


def prepare(df, code_col, year_col, suffix=None):
    df = df.copy()
    df["_key_code"] = norm_code(df[code_col])
    df["_key_year"] = pd.to_numeric(df[year_col], errors="coerce").astype("Int64")
    if suffix:
        rename = {}
        for c in df.columns:
            if c in (code_col, year_col, "_key_code", "_key_year"):
                continue
            if c in master_columns_global:
                rename[c] = c + suffix
        df = df.rename(columns=rename)
    return df


master_columns_global = set()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("master")
    ap.add_argument("using")
    ap.add_argument("output")
    ap.add_argument("--code-master", default="股票代码")
    ap.add_argument("--code-using", default="证券代码")
    ap.add_argument("--year-master", default="年份")
    ap.add_argument("--year-using", default="year")
    ap.add_argument("--how", default="m:1", choices=["m:1", "1:m", "1:1"])
    ap.add_argument("--suffix", default="_using")
    args = ap.parse_args()

    global master_columns_global
    master = read_any(args.master)
    using = read_any(args.using)
    master_columns_global = set(master.columns)

    master = prepare(master, args.code_master, args.year_master)
    using = prepare(using, args.code_using, args.year_using, suffix=args.suffix)

    if args.how in ("m:1", "1:1"):
        dup = using.duplicated(["_key_code", "_key_year"]).sum()
        if dup:
            raise ValueError(f"using 侧键不唯一（{dup} 个重复），{args.how} 不成立，请先去重/collapse")
    if args.how in ("1:m", "1:1"):
        dup = master.duplicated(["_key_code", "_key_year"]).sum()
        if dup:
            raise ValueError(f"master 侧键不唯一（{dup} 个重复），{args.how} 不成立")

    merged = master.merge(using, on=["_key_code", "_key_year"], how="left", indicator="_flag")
    merged["_merge"] = merged["_flag"].map({"both": 3, "left_only": 1, "right_only": 2})
    merged = merged.drop(columns="_flag")

    print("合并后行数:", len(merged))
    print("_merge 分布:", merged["_merge"].value_counts().sort_index().to_dict())
    pyreadstat.write_dta(merged, args.output,
                         file_label=f"合并数据 {args.how} on code+year")
    print("已保存:", args.output)


if __name__ == "__main__":
    main()
