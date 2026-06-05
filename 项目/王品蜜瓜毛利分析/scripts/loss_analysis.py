"""
王品蜜瓜5月毛利差异分析脚本
用途: 读取本地Excel数据，拆解毛利差异、瓜类对比、配送分析、损耗分析
数据目录: C:\\Users\\W\\Desktop\\王品蜜瓜销售毛利过低分析\\
"""

import pandas as pd
import numpy as np
import os

DATA_DIR = r"C:\Users\W\Desktop\王品蜜瓜销售毛利过低分析"


def analyze_maoli_gap():
    """分析1: 毛利差异拆解"""
    print("=" * 70)
    print("分析1: 王品蜜瓜月毛利 vs 销售毛利差异拆解")
    print("=" * 70)

    df = pd.read_excel(os.path.join(DATA_DIR, "2026年5月份王品蜜瓜月销售毛利.xlsx"), header=None)
    d = dict(zip(df.iloc[3].tolist(), df.iloc[4].tolist()))

    销售成本 = float(d['销售成本'])
    销售毛利率 = float(d['销售毛利率'])
    配送成本 = float(d['配送成本'])
    损耗金额 = float(d['损耗金额'])
    损耗率 = float(d['销售损耗率'])
    毛利额 = float(d['毛利额'])
    毛利率 = float(d['毛利率'])

    销售额 = 销售成本 / (1 - 销售毛利率)
    销售毛利额 = 销售额 - 销售成本

    print(f"""
王品蜜瓜-A级, 2026年5月
销售额:              ¥{销售额:>12,.0f}
- 销售成本(进货价):   ¥{销售成本:>12,.0f}
= 销售毛利:          ¥{销售毛利额:>12,.0f}  ({销售毛利率*100:.1f}%)

- 配送成本:          ¥{配送成本:>12,.0f}  ({配送成本/销售毛利额*100:.1f}%)
- 损耗金额:          ¥{损耗金额:>12,.0f}  ({损耗金额/销售毛利额*100:.1f}%)
= 月毛利(财务):      ¥{毛利额:>12,.0f}  ({毛利率*100:.1f}%)

损耗率: {损耗率*100:.1f}% | 销售数量: {float(d['销售数量']):,.0f}件
""")


def analyze_melon_comparison():
    """分析2: 瓜类横向对比"""
    print("=" * 70)
    print("分析2: 瓜类横向对比")
    print("=" * 70)

    df_raw = pd.read_excel(os.path.join(DATA_DIR, "2026年5月份瓜类月销售情况.xlsx"), header=None)
    cols = df_raw.iloc[3].tolist()
    data = df_raw.iloc[4:].copy()
    data.columns = cols

    for c in ['销售毛利率', '毛利率', '销售损耗率', '损耗金额']:
        data[c] = pd.to_numeric(data[c], errors='coerce')

    print(f"\n{'商品名称':<16s} {'小类':<8s} {'销售毛利率':>8s} {'财务毛利率':>8s} {'损耗率':>8s}")
    print("-" * 60)
    for _, r in data.iterrows():
        name = str(r['商品名称'])[:14]
        cls = str(r['小类'])[:6]
        sml = float(r['销售毛利率']) * 100 if pd.notna(r['销售毛利率']) else 0
        cml = float(r['毛利率']) * 100 if pd.notna(r['毛利率']) else 0
        shl = float(r['销售损耗率']) * 100 if pd.notna(r['销售损耗率']) else 0
        marker = " ★" if '王品' in name else ""
        print(f"{name:<16s} {cls:<8s} {sml:>7.1f}% {cml:>7.1f}% {shl:>7.1f}%{marker}")

    print(f"\n按小类汇总:")
    for cls, grp in data.groupby('小类'):
        if pd.notna(cls):
            print(f"  {cls}: 品种{len(grp)}个, 均销售毛利率{grp['销售毛利率'].mean()*100:.1f}%, "
                  f"均财务毛利率{grp['毛利率'].mean()*100:.1f}%, 均损耗率{grp['销售损耗率'].mean()*100:.1f}%")


def analyze_delivery():
    """分析3: 配送与缺货"""
    print("\n" + "=" * 70)
    print("分析3: 配送缺货分析")
    print("=" * 70)

    df_raw = pd.read_excel(os.path.join(DATA_DIR, "2026年5月王品蜜瓜配送情况.xlsx"), header=None)
    cols = df_raw.iloc[3].tolist()
    data = df_raw.iloc[4:].copy()
    data.columns = cols

    for c in ['要货基本金额', '配送基本金额']:
        data[c] = pd.to_numeric(data[c], errors='coerce')

    总要货 = data['要货基本金额'].sum()
    总配送 = data['配送基本金额'].sum()
    缺货 = data[data['是否缺货'] == '是']

    print(f"总记录: {len(data)}, 缺货率: {len(缺货)/len(data)*100:.1f}%")
    print(f"总要货: ¥{总要货:,.0f}, 总配送: ¥{总配送:,.0f}, 满足率: {总配送/总要货*100:.1f}%")

    print(f"\n按分部:")
    for dept, grp in data.groupby('分部名称'):
        yh = grp['要货基本金额'].sum()
        ps = grp['配送基本金额'].sum()
        qh = len(grp[grp['是否缺货'] == '是']) / len(grp) * 100
        print(f"  {dept}: 缺货率{qh:.1f}%, 要货¥{yh:,.0f}, 配送¥{ps:,.0f}")


def analyze_sales_detail():
    """分析4: 门店销售明细"""
    print("\n" + "=" * 70)
    print("分析4: 门店销售明细")
    print("=" * 70)

    df_raw = pd.read_excel(os.path.join(DATA_DIR, "2026年5月王品蜜瓜销售明细.xlsx"), header=None)
    cols = df_raw.iloc[3].tolist()
    data = df_raw.iloc[4:].copy()
    data.columns = cols

    for c in ['销售金额', '配送基本金额', '毛利额']:
        data[c] = pd.to_numeric(data[c], errors='coerce')

    print(f"总门店数: {data['门店名称'].nunique()}, 总销售额: ¥{data['销售金额'].sum():,.0f}")

    print(f"\n按分部毛利率:")
    for dept, grp in data.groupby('分部名称'):
        sales = grp['销售金额'].sum()
        gm = grp['毛利额'].sum() / sales * 100 if sales > 0 else 0
        print(f"  {dept}: 销售额¥{sales:,.0f}, 毛利率{gm:.1f}%")

    print(f"\nTOP10门店:")
    top = data.groupby('门店名称')['销售金额'].sum().sort_values(ascending=False).head(10)
    for name, val in top.items():
        print(f"  {name[:16]:<16s} ¥{val:,.0f}")


def analyze_loss_detail():
    """分析5: 损耗明细"""
    print("\n" + "=" * 70)
    print("分析5: 损耗类型拆解")
    print("=" * 70)

    df = pd.read_excel(os.path.join(DATA_DIR, "2026年5月王品蜜瓜损耗明细.xlsx"))
    for c in ['调整数量', '调整金额']:
        df[c] = pd.to_numeric(df[c], errors='coerce')

    reason = df.groupby('调整原因').agg(
        笔数=('调整数量', 'count'),
        数量=('调整数量', 'sum'),
        金额=('调整金额', 'sum')
    ).sort_values('金额', ascending=False)

    总金额 = reason['金额'].sum()
    for name, r in reason.iterrows():
        print(f"  {name}: {int(r['笔数'])}笔, {r['数量']:.0f}kg, ¥{r['金额']:,.0f} ({r['金额']/总金额*100:.1f}%)")
    print(f"  总计: ¥{总金额:,.0f}")


if __name__ == "__main__":
    analyze_maoli_gap()
    analyze_melon_comparison()
    analyze_delivery()
    analyze_sales_detail()
    analyze_loss_detail()
