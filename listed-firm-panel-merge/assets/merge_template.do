*==============================================================================*
* 合并模板：两份上市公司数据按「代码 + 年份」合并
* 用法：把下面 << >> 占位符换成实际文件名/变量名，整段 do 即可运行
* 默认主线：m:1（master=长表多的一方，using=公司-年唯一的一方）
*==============================================================================*

    clear all
    set more off

*--- 0. 路径（两份数据放同一文件夹，整文件夹搬走后仍能运行）-------------------
    local path    "<<数据所在文件夹>>"
    local mfile   "`path'\<<主表文件名.dta>>"     // 长表，如上下游客户
    local ufile   "`path'\<<匹配表文件名.dta>>"   // 公司-年唯一，如财务控制变量
    local outfile "`path'\<<合并输出文件名.dta>>"

*==============================================================================*
* 第 1 步：读入主表 master（多 m）
*==============================================================================*
    use "`mfile'", clear
    describe

    * 1.1 统一键变量名（按实际改名；已同名则删掉这两行）
    rename <<主表代码变量>> 证券代码
    rename <<主表年份变量>> year

    * 1.2 代码统一为 6 位字符串：数值型先 tostring，再补前导零
    capture confirm numeric variable 证券代码
    if !_rc {
        tostring 证券代码, replace
    }
    replace 证券代码 = string(real(证券代码), "%06.0f") if !missing(real(证券代码))

    * 1.3 年份已是数值则跳过 destring，避免报错
    capture confirm numeric variable year
    if _rc {
        destring year, replace force
    }

    tempfile master_data
    save "`master_data'"

*==============================================================================*
* 第 2 步：读入匹配表 using（一 1）
*==============================================================================*
    use "`ufile'", clear
    describe

    * 2.1 同样统一键（千万不要用数值 stkcd=2 去匹配字符串 "000002"）
    capture confirm numeric variable 证券代码
    if !_rc {
        tostring 证券代码, replace
    }
    replace 证券代码 = string(real(证券代码), "%06.0f") if !missing(real(证券代码))
    capture confirm numeric variable year
    if _rc {
        destring year, replace force
    }

    * 2.2 检查键唯一：m:1 要求 using 侧无重复
    duplicates report 证券代码 year
    * 若有重复，必须先 collapse / duplicates drop，否则 merge 报错

    * 2.3 同名非键变量加后缀，避免被 Stata 静默丢弃
    * 按实际情况列出两表共有的变量：
    foreach v of varlist 行业代码 省份 {
        capture confirm variable `v'
        if !_rc {
            rename `v' `v'_using
        }
    }

    tempfile using_data
    save "`using_data'"

*==============================================================================*
* 第 3 步：执行合并（方向按唯一性选择）
*==============================================================================*
    use "`master_data'", clear

    * 主线 m:1：master 长表多，using 公司-年唯一
    merge m:1 证券代码 year using "`using_data'", gen(_merge)

    * 备选 1:m：master 公司-年唯一，using 长表
    * merge 1:m 证券代码 year using "`using_data'", gen(_merge)

    * 备选 1:1：两表都唯一，或 master 已 collapse 到公司-年
    * collapse (count) n_rel=<<关系变量>>, by(证券代码 year)
    * merge 1:1 证券代码 year using "`using_data'", gen(_merge)

*--- 3.1 检查合并状态 ---------------------------------------------------------
    * _merge==1 仅 master 有；==2 仅 using 有；==3 两边匹配
    tabulate _merge
    label define merge_lbl 1 "仅主表" 2 "仅匹配表" 3 "两边匹配"
    label values _merge merge_lbl
    tabulate _merge

*==============================================================================*
* 第 4 步：保存
*==============================================================================*
    order 证券代码 year _merge
    compress
    save "`outfile'", replace
    describe
    summarize
    di "已保存合并数据：`outfile'"
