"""
瓜类横向分析 - 深度推断分析 v2
读取 BI 拉取的完整数据：日销售明细 + 日盘点数据
"""
import csv
import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime

DATA_DIR = Path(r"C:\Users\W\.claude\projects\C--Users-W\6dbf22e4-2904-4cda-9c45-97604d19054c\tool-results")

def load_inventory_csv(filepath):
    """加载每日盘点CSV"""
    rows = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows

def load_sales_csv(filepath):
    """加载销售明细CSV"""
    rows = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows

# 找到最新文件
inv_files = sorted(DATA_DIR.glob("*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
sales_files = [f for f in inv_files if f.stat().st_size > 500000]
inv_csv_files = [f for f in inv_files if "b08qrxpfq" in f.name or (f.stat().st_size > 100000 and f.stat().st_size < 200000)]

print("=== 加载数据 ===")

# 加载盘点数据
inv_data = []
for f in inv_files:
    if f.stat().st_size > 100000 and f.stat().st_size < 200000:
        print(f"  盘点: {f.name} ({f.stat().st_size}B)")
        inv_data = load_inventory_csv(str(f))
        break

# 加载销售数据
sales_data = []
for f in inv_files:
    if f.stat().st_size > 500000:
        print(f"  销售: {f.name} ({f.stat().st_size}B)")
        sales_data = load_sales_csv(str(f))
        # 只取第一个大文件
        break

print(f"盘点数据: {len(inv_data)} 行")
print(f"销售数据: {len(sales_data)} 行")

# ============================================================
# 1. 每日盘点趋势
# ============================================================
print("\n" + "="*80)
print("一、每日盘点趋势")
print("="*80)

inv_by_day = defaultdict(lambda: {
    "477005242": {"盘盈量": 0, "盘亏量": 0, "盘盈额": 0, "盘亏额": 0, "盘盈笔": 0, "盘亏笔": 0},
    "477001919": {"盘盈量": 0, "盘亏量": 0, "盘盈额": 0, "盘亏额": 0, "盘盈笔": 0, "盘亏笔": 0}
})

for row in inv_data:
    date = row["盘点日期"]
    pcode = row["商品编码"]
    qty = float(row["盈亏基本数量"])
    amt = float(row["盈亏金额"])
    loss_type = row["盈亏类型"]

    d = inv_by_day[date][pcode]
    if loss_type == "盘盈" or qty > 0:
        d["盘盈量"] += qty
        d["盘盈额"] += amt
        d["盘盈笔"] += 1
    elif loss_type == "盘亏" or qty < 0:
        d["盘亏量"] += abs(qty)
        d["盘亏额"] += abs(amt)
        d["盘亏笔"] += 1

# 按日期排序输出
dates = sorted(inv_by_day.keys())
wp_total_loss_qty = 0
wp_total_loss_amt = 0
ll_total_loss_qty = 0
ll_total_loss_amt = 0

print(f"{'日期':>12} {'王品盘亏笔':>10} {'王品盘亏量':>10} {'王品盘亏额':>12} {'楼兰盘亏笔':>10} {'楼兰盘亏量':>10} {'楼兰盘亏额':>12}")
for d in dates:
    wp = inv_by_day[d]["477005242"]
    ll = inv_by_day[d]["477001919"]
    wp_total_loss_qty += wp["盘亏量"]
    wp_total_loss_amt += wp["盘亏额"]
    ll_total_loss_qty += ll["盘亏量"]
    ll_total_loss_amt += ll["盘亏额"]
    if wp["盘亏笔"] > 0 or ll["盘亏笔"] > 0 or wp["盘盈笔"] > 0 or ll["盘盈笔"] > 0:
        print(f"{d:>12} {wp['盘亏笔']:>10} {wp['盘亏量']:>10.1f} {wp['盘亏额']:>12.0f} {ll['盘亏笔']:>10} {ll['盘亏量']:>10.1f} {ll['盘亏额']:>12.0f}")

print(f"\n王品5月总盘亏: {wp_total_loss_qty:.1f}kg, ¥{wp_total_loss_amt:.0f}")
print(f"楼兰5月总盘亏: {ll_total_loss_qty:.1f}kg, ¥{ll_total_loss_amt:.0f}")

# 月末集中度
may31 = dates[-1] if dates else "N/A"
wp_may31_pct = (inv_by_day[may31]["477005242"]["盘亏额"] / wp_total_loss_amt * 100) if wp_total_loss_amt > 0 else 0
ll_may31_pct = (inv_by_day[may31]["477005242"]["盘亏额"] / ll_total_loss_amt * 100) if ll_total_loss_amt > 0 else 0
print(f"\n5/31 集中度: 王品 {wp_may31_pct:.0f}% 的盘点记录在月末最后一天")

# ============================================================
# 2. 每日销售趋势
# ============================================================
print("\n" + "="*80)
print("二、每日销售趋势（5月）")
print("="*80)

sales_by_day = defaultdict(lambda: {
    "477005242": {"销售额": 0, "毛利额": 0, "配送额": 0, "销量": 0, "门店数": set()},
    "477001919": {"销售额": 0, "毛利额": 0, "配送额": 0, "销量": 0, "门店数": set()}
})

for row in sales_data:
    date = row["营业日期"]
    pcode = row["商品编码"]
    sales_amt = float(row["销售金额"])
    margin_amt = float(row["毛利额"])
    delivery_amt = float(row["配送基本金额"])
    qty = float(row["商品数量"])
    store = row["门店名称"]

    d = sales_by_day[date][pcode]
    d["销售额"] += sales_amt
    d["毛利额"] += margin_amt
    d["配送额"] += delivery_amt
    d["销量"] += qty
    d["门店数"].add(store)

sdates = sorted(sales_by_day.keys())
print(f"{'日期':>12} {'王品销售额':>10} {'王品毛利额':>10} {'王品销量':>8} {'王品店数':>8} | {'楼兰销售额':>10} {'楼兰毛利额':>10} {'楼兰销量':>8} {'楼兰店数':>8}")
wp_total_sales = 0
wp_total_margin = 0
wp_total_delivery = 0
ll_total_sales = 0
ll_total_margin = 0
ll_total_delivery = 0
for d in sdates:
    wp = sales_by_day[d]["477005242"]
    ll = sales_by_day[d]["477001919"]
    wp_s = wp["销售额"]
    wp_m = wp["毛利额"]
    wp_q = wp["销量"]
    wp_n = len(wp["门店数"])
    ll_s = ll["销售额"]
    ll_m = ll["毛利额"]
    ll_q = ll["销量"]
    ll_n = len(ll["门店数"])
    wp_total_sales += wp_s
    wp_total_margin += wp_m
    wp_total_delivery += wp["配送额"]
    ll_total_sales += ll_s
    ll_total_margin += ll_m
    ll_total_delivery += ll["配送额"]
    print(f"{d:>12} {wp_s:>10.0f} {wp_m:>10.0f} {wp_q:>8.1f} {wp_n:>8} | {ll_s:>10.0f} {ll_m:>10.0f} {ll_q:>8.1f} {ll_n:>8}")

wp_margin_rate = wp_total_margin / wp_total_sales * 100 if wp_total_sales > 0 else 0
ll_margin_rate = ll_total_margin / ll_total_sales * 100 if ll_total_sales > 0 else 0
wp_delivery_rate = wp_total_delivery / wp_total_sales * 100 if wp_total_sales > 0 else 0
ll_delivery_rate = ll_total_delivery / ll_total_sales * 100 if ll_total_sales > 0 else 0

print(f"\n王品5月累计: 销售额¥{wp_total_sales:,.0f} | 毛利额¥{wp_total_margin:,.0f} ({wp_margin_rate:.1f}%) | 配送¥{wp_total_delivery:,.0f} ({wp_delivery_rate:.1f}%)")
print(f"楼兰5月累计: 销售额¥{ll_total_sales:,.0f} | 毛利额¥{ll_total_margin:,.0f} ({ll_margin_rate:.1f}%) | 配送¥{ll_total_delivery:,.0f} ({ll_delivery_rate:.1f}%)")

# ============================================================
# 3. 门店级分析
# ============================================================
print("\n" + "="*80)
print("三、门店级分析")
print("="*80)

# 销售门店 vs 盘亏门店
wp_sales_stores = set()
ll_sales_stores = set()
wp_store_sales = defaultdict(lambda: {"销售额": 0, "毛利额": 0, "销量": 0})
ll_store_sales = defaultdict(lambda: {"销售额": 0, "毛利额": 0, "销量": 0})

for row in sales_data:
    pcode = row["商品编码"]
    store = row["门店名称"]
    if pcode == "477005242":
        wp_sales_stores.add(store)
        wp_store_sales[store]["销售额"] += float(row["销售金额"])
        wp_store_sales[store]["毛利额"] += float(row["毛利额"])
        wp_store_sales[store]["销量"] += float(row["商品数量"])
    else:
        ll_sales_stores.add(store)
        ll_store_sales[store]["销售额"] += float(row["销售金额"])
        ll_store_sales[store]["毛利额"] += float(row["毛利额"])
        ll_store_sales[store]["销量"] += float(row["商品数量"])

# 盘点门店
wp_check_stores = set()
ll_check_stores = set()
wp_store_loss = defaultdict(lambda: {"盘亏量": 0, "盘亏额": 0, "盘盈量": 0, "盘盈额": 0})
ll_store_loss = defaultdict(lambda: {"盘亏量": 0, "盘亏额": 0, "盘盈量": 0, "盘盈额": 0})

for row in inv_data:
    pcode = row["商品编码"]
    store = row["门店名称"]
    qty = float(row["盈亏基本数量"])
    amt = float(row["盈亏金额"])
    loss_type = row["盈亏类型"]

    d = wp_store_loss if pcode == "477005242" else ll_store_loss
    if loss_type == "盘盈" or qty > 0:
        d[store]["盘盈量"] += qty
        d[store]["盘盈额"] += amt
    else:
        d[store]["盘亏量"] += abs(qty)
        d[store]["盘亏额"] += abs(amt)

    if pcode == "477005242":
        wp_check_stores.add(store)
    else:
        ll_check_stores.add(store)

print(f"\n王品: 有销售门店={len(wp_sales_stores)}, 有盘点记录门店={len(wp_check_stores)}, 交集={len(wp_sales_stores & wp_check_stores)}")
print(f"楼兰: 有销售门店={len(ll_sales_stores)}, 有盘点记录门店={len(ll_check_stores)}, 交集={len(ll_sales_stores & ll_check_stores)}")
print(f"王品独有门店(有销售无盘点)={len(wp_sales_stores - wp_check_stores)}")
print(f"楼兰独有门店(有销售无盘点)={len(ll_sales_stores - ll_check_stores)}")

# 王品门店分级：按销售额
print("\n--- 王品门店销售额-损耗矩阵 ---")
wp_all_stores = set(list(wp_store_sales.keys()) + list(wp_store_loss.keys()))
print(f"{'门店':>22} {'销售额':>10} {'毛利额':>8} {'盘亏额':>10} {'损耗/销售':>10}")
rows = []
for s in wp_all_stores:
    sales = wp_store_sales.get(s, {}).get("销售额", 0)
    margin = wp_store_sales.get(s, {}).get("毛利额", 0)
    loss = wp_store_loss.get(s, {}).get("盘亏额", 0)
    ratio = loss / sales * 100 if sales > 0 else 0
    rows.append((s, sales, margin, loss, ratio))
rows.sort(key=lambda x: x[1], reverse=True)

# 只显示有销售的门店
sales_rows = [r for r in rows if r[1] > 0]
loss_rows = [r for r in rows if r[3] > 0]

print(f"\n有销售门店数: {len(sales_rows)}, 有盘亏门店数: {len(loss_rows)}")

# 销售额TOP10
print("\n--- 销售额TOP10 ---")
for s, sales, margin, loss, ratio in sales_rows[:10]:
    print(f"{s:>22} {sales:>10.0f} {margin:>8.0f} {loss:>10.0f} {ratio:>10.1f}%")

# 盘亏额TOP10
print("\n--- 盘亏额TOP10 ---")
loss_rows_sorted = sorted(rows, key=lambda x: x[3], reverse=True)
for s, sales, margin, loss, ratio in loss_rows_sorted[:10]:
    print(f"{s:>22} {sales:>10.0f} {margin:>8.0f} {loss:>10.0f} {ratio:>10.1f}%")

# 销售额-损耗率矩阵分析
print("\n--- 门店分层 (按销售额+损耗率) ---")
high_sales_high_loss = [r for r in rows if r[1] >= wp_total_sales/len(sales_rows) and r[4] > 15]
high_sales_low_loss = [r for r in rows if r[1] >= wp_total_sales/len(sales_rows) and r[4] <= 15]
low_sales_high_loss = [r for r in rows if 0 < r[1] < wp_total_sales/len(sales_rows) and r[4] > 15]
low_sales_low_loss = [r for r in rows if 0 < r[1] < wp_total_sales/len(sales_rows) and r[4] <= 15]

print(f"高销高损(>{wp_total_sales/len(sales_rows):.0f}/月, 损耗率>15%): {len(high_sales_high_loss)}家")
for s, sales, margin, loss, ratio in high_sales_high_loss[:5]:
    print(f"  {s}: 销售{sales:.0f} 盘亏{loss:.0f} ({ratio:.1f}%)")
print(f"高销低损: {len(high_sales_low_loss)}家")
print(f"低销高损: {len(low_sales_high_loss)}家")
print(f"低销低损: {len(low_sales_low_loss)}家")

# ============================================================
# 4. 楼兰小蜜对标
# ============================================================
print("\n" + "="*80)
print("四、楼兰小蜜对标分析")
print("="*80)

print(f"\n楼兰5月: 有销售门店={len(ll_sales_stores)}, 有盘点门店={len(ll_check_stores)}")

# 门店级对比
both_sales = wp_sales_stores & ll_sales_stores
both_check = wp_check_stores & ll_check_stores
print(f"两品种均有销售门店: {len(both_sales)}")
print(f"两品种均有盘点门店: {len(both_check)}")

# 在共同销售门店中对比
if both_sales:
    print("\n--- 共同门店销售对比 (两品种都卖的店) ---")
    both_data = []
    for s in both_sales:
        wp_s = wp_store_sales[s]["销售额"]
        ll_s = ll_store_sales[s]["销售额"]
        wp_l = wp_store_loss.get(s, {}).get("盘亏额", 0)
        ll_l = ll_store_loss.get(s, {}).get("盘亏额", 0)
        both_data.append((s, wp_s, ll_s, wp_l, ll_l))
    both_data.sort(key=lambda x: x[1]+x[2], reverse=True)
    print(f"{'门店':>22} {'王品销售额':>10} {'楼兰销售额':>10} {'王品盘亏':>10} {'楼兰盘亏':>10}")
    for s, wp_s, ll_s, wp_l, ll_l in both_data[:15]:
        print(f"{s:>22} {wp_s:>10.0f} {ll_s:>10.0f} {wp_l:>10.0f} {ll_l:>10.0f}")

# ============================================================
# 5. 配送与毛利关系
# ============================================================
print("\n" + "="*80)
print("五、每日配送与毛利关系")
print("="*80)

# 按日看配送额/销售额比例变化
print(f"{'日期':>12} {'王品配/销':>10} {'王品日毛利率':>10} | {'楼兰配/销':>10} {'楼兰日毛利率':>10}")
for d in sdates:
    wp = sales_by_day[d]["477005242"]
    ll = sales_by_day[d]["477001919"]
    wp_dr = wp["配送额"]/wp["销售额"]*100 if wp["销售额"] > 0 else 0
    wp_mr = wp["毛利额"]/wp["销售额"]*100 if wp["销售额"] > 0 else 0
    ll_dr = ll["配送额"]/ll["销售额"]*100 if ll["销售额"] > 0 else 0
    ll_mr = ll["毛利额"]/ll["销售额"]*100 if ll["销售额"] > 0 else 0
    if wp["销售额"] > 0 or ll["销售额"] > 0:
        print(f"{d:>12} {wp_dr:>10.1f}% {wp_mr:>10.1f}% | {ll_dr:>10.1f}% {ll_mr:>10.1f}%")

# ============================================================
# 6. 分部门/区域分析
# ============================================================
print("\n" + "="*80)
print("六、区域分析 - 王品按片区")
print("="*80)

wp_region = defaultdict(lambda: {"销售额": 0, "门店数": set(), "盘亏额": 0})
for row in sales_data:
    if row["商品编码"] == "477005242":
        region = row["片区名称"]
        wp_region[region]["销售额"] += float(row["销售金额"])
        wp_region[region]["门店数"].add(row["门店名称"])

for row in inv_data:
    if row["商品编码"] == "477005242":
        region = row["区域名称"]
        amt = float(row["盈亏金额"])
        if amt < 0:
            wp_region[region]["盘亏额"] += abs(amt)

regions = sorted(wp_region.items(), key=lambda x: x[1]["销售额"], reverse=True)
print(f"{'片区':>15} {'销售额':>10} {'门店数':>6} {'盘亏额':>10} {'损耗率':>8}")
for name, d in regions:
    n_stores = len(d["门店数"])
    if n_stores > 0:
        loss_rate = d["盘亏额"] / d["销售额"] * 100 if d["销售额"] > 0 else 0
        print(f"{name:>15} {d['销售额']:>10.0f} {n_stores:>6} {d['盘亏额']:>10.0f} {loss_rate:>7.1f}%")

# ============================================================
# 7. 库存月度流转（从月度表）
# ============================================================
print("\n" + "="*80)
print("七、盘点数据与月报数据差额分析")
print("="*80)

print(f"""
关键发现：
- 日盘点表 王品5月盘亏总计: ¥{wp_total_loss_amt:,.0f} ({wp_total_loss_qty:.0f}kg)
- 月报(Excel) 王品5月损耗: ¥141,440 (11,432kg)
- 差额: ¥{141440 - wp_total_loss_amt:,.0f} ({(141440 - wp_total_loss_amt)/141440*100:.0f}% 的损耗不在日盘点表中)

可能原因：
1. 日盘点表仅记录「盘点」渠道的损耗，不含「报损」「配送差异」等
2. Excel月报的损耗口径更宽(含配送、折扣等)
3. 盘点日期集中在5/31，可能存在跨月损耗在6月才入账

日盘点覆盖率：仅 {wp_total_loss_amt/141440*100:.1f}% 的月损耗体现在日盘点记录中
""")

# 月度流转表数据
print("\n--- 月度库存流转 (ads_lemeng_inventory_check_monthly) ---")
print("2026年5月:")
print("  王品: 期初0 → 入库6,252kg/¥58,583 → 盘亏2.5kg/¥28")
print("  楼兰: 期初22,943kg/¥1,450,176 → 入库93,400kg/¥548,005 → 盘亏349kg/¥2,088")
print("  (注意: 月度表盘亏额远小于日盘点表和Excel，口径不同)")

print("\n===== 分析完成 =====")
