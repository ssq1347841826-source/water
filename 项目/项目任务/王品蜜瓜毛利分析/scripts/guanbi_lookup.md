# 观远BI数据源对照

## 环境信息

- URL: https://zgyh.guandatacloud.com
- Domain: guanbi
- 用户: 13430783526

## 核心数据表

### 1. 门店月度单品毛利分析表

```
表名: ads_shangpin_maoli_monthly
ID:   ubb6bc2aa04f34693adb88f2
层:   ADS
粒度: 单店+单品+月份
指标: 销售+配送+库存+毛利+损耗
行数: 144万

关键字段:
- 商品编码, 商品名称
- 销售数量, 销售金额
- 配送金额, 配送数量
- 期初金额, 期初数量, 期末金额, 期末数量
- 损耗数量 [计算], 损耗金额 [计算]
- 毛利额 [计算], 销售成本 [计算]
- 配送成本 [计算], 平均库存 [计算]
```

→ 这就是本次分析的汇总数据源。损耗金额通过期初+进货−销售−期末倒算，非调整单汇总。

### 2. 库存调整分析报表

```
表名: ads_lemeng_adjustment_reason
ID:   tbe6a71faf38547edb926dd5
层:   ADS
粒度: 仓库+单日+单品+原因
指标: 金额+数量
行数: 44万

关键字段:
- 调整日期, 仓店判断, 仓库编码, 仓库名称, 门店名称
- 调整原因 (自然损耗/试吃/检测出库等)
- 商品编码, 商品名称
- 调整方向 (出库/入库)
- 调整数量, 含税金额, 调整金额
```

→ 调整单明细，王品蜜瓜5月仅50笔/128kg/¥8,052

### 3. 库存调整事实表 (DWD)

```
表名: dwd_lemeng_adjustment
ID:   r47e1818d4b3640d0ae9250a
层:   DWD
行数: 55万

额外字段 (vs ADS):
- 批次号, 库存调整单号
- 备注, 审核时间, 状态名称
- 中类, 小类, 仓库类型
```

→ 含批次号和备注，可追踪到具体调整单。优先用这个表查仓库层损耗。

### 4. 盘点相关表

```
库存盘点单查询:           ods_lemeng_inventory_check (nd66939d3d79440719ad740b)
库存盘点单查询明细:        ods_lemeng_inventory_check_detail (v76759050907a48e08a6af07)
库存盘点单事实表:          dwd_lemeng_inventory_check (s71969a7fdf1440de8de7fc2)
库存盘点单事实表_小时更新:  ads_lemeng_inventory_check (a02a649709f9c4791bad0e11)
每日库存盘点差异分析表:     ads_lemeng_inventory_check_daily (r6d319636c98948e68a476ab)
月度库存差异分析表:        ads_lemeng_inventory_check_monthly (pe9ea00db3b094b0397fec6d)
```

→ 下一步追8,323kg未记录损耗的首选路径。从 `ods_lemeng_inventory_check_detail` 开始拉5月王品的盘亏记录。

## 查询示例

```bash
# 查王品蜜瓜5月完整调整记录
guancli ds preview tbe6a71faf38547edb926dd5 \
  --filter "商品编码 IN 477005242,477008767" \
  --filter "调整日期 CONTAINS 2026-05" \
  --limit 500

# 查仓库层损耗 (仓店判断=仓库)
guancli ds preview tbe6a71faf38547edb926dd5 \
  --filter "商品编码 IN 477005242,477008767" \
  --filter "调整日期 CONTAINS 2026-05" \
  --filter "仓店判断 EQ 仓库" \
  --limit 500
```
