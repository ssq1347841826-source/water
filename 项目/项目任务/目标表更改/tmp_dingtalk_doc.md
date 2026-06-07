> **结论**：ads_dwd_lemen_order_shop 的替换路径：在原血缘链路上，把 ods_store_daily_target 换成新表 ods_org_daily_target，中间DWD层新增三个表，尾灯目标从独立表取，**最终输出字段名和结构不变**，20+看板无需修改。
>
> 更新日期：2026-06-03 | 范围：先替换「单据明细目标all表」，其他下游表后续分批处理

---

## 一、当前资源血缘

ads_dwd_lemen_order_shop 的完整链路：

```
ods_store_daily_target（手工填报，仅门店级）
  │  13字段：分部、门店、开业时间、门店属性、日期、日期数字版、日目标、毛利率、日毛利目标、是否尾灯门店、尾灯门店销售目标、尾灯门店毛利率目标、是否删除
  │  路径：根目录/观远开发/数据填报
  │
  └→ [ETL_ods_202601_03_daily_store_target]
     └→ ods_202601_03_daily_store_target（2026日目标）
         │  路径：根目录/观远开发/ods层/零售-订单
         │
         ├→ [ETL_ods_sku_target] + ods_key_product_target
         │   └→ dwd_sku_target（单品目标）
         │       │  17字段：含重点单品目标、尾灯字段等
         │       │  JOIN: ods_key_product_target（重点单品占比）
         │       │  路径：根目录/观远开发/dwd层/销售场景
         │       │
         │       └→ [ETL-dwd_lemeng_order_detail]
         │           └→ ads_dwd_lemen_order_shop（销售单据明细门店目标all）
         │              粒度：每日+门店，被20+看板引用
         │              路径：根目录/观远开发/ads层/销售场景
         │
         └→ ads_lemeng_order（门店每日销售数据，直接引旧ODS）
```

---

## 二、新旧ODS对比

### 2.1 旧表：ods_store_daily_target

| 字段 | 说明 |
|------|------|
| 分部、门店、开业时间、门店属性、日期、日期数字版 | 维度 |
| 日目标、毛利率、日毛利目标 | 通用目标（仅门店级） |
| 是否尾灯门店、尾灯门店销售目标、尾灯门店毛利率目标 | 尾灯（混在通用表里） |
| 是否删除 | 软删标记 |

### 2.2 新表：ods_org_daily_target

| 字段 | 说明 |
|------|------|
| **目标层级** | 「分部层」「区域层」「门店层」，核心新增字段 |
| **组织编码** | 分部层=分部编号，区域层=片区名，门店层=门店编号 |
| 分部名称、区域名称、门店名称 | 自指规则：分部层时门店名=分部名；区域层时门店名=片区名 |
| 开业时间、门店属性 | 仅门店层填写 |
| 日期、日期数字版 | 不变 |
| 日目标、毛利率、日毛利目标 | 不变，三个层级各自独立填写 |
| 是否删除 | 不变 |

> **关键区别**：旧表一行 = 一个门店一天，新表一行 = 一个组织（分部/片区/门店）一天。同一张表里三个层级的数据混存，靠「目标层级」区分。

---

## 三、按血缘节点的替换方案

### 节点1：ODS层 — ods_store_daily_target → ods_org_daily_target

直接切换数据源。新表已通过观远BI表格填报维护。门店层取数时的字段映射：

| 新字段 | 旧字段 | 映射条件 |
|--------|--------|---------|
| 目标层级 | — | WHERE 目标层级 = '门店层' |
| 组织编码 | 门店编号 | 门店层时=门店编号 |
| 分部名称 | 分部 | 直接映射 |
| 区域名称 | 片区 | 直接映射 |
| 门店名称 | 门店 | 直接映射 |
| 开业时间 | 开业时间 | 直接映射 |
| 门店属性 | 门店属性 | 直接映射 |
| 日期 | 日期 | 直接映射 |
| 日期数字版 | 日期数字版 | 直接映射 |
| 日目标 | 日目标 | 直接映射 |
| 毛利率 | 毛利率 | 直接映射 |
| 日毛利目标 | 日毛利目标 | 直接映射 |

尾灯相关字段：从独立表 **ods_tail_store_target** 单独取。

### 节点2：过渡ODS — ods_202601_03_daily_store_target

**推荐废弃**这个中间表，DWD层直接从 ods_org_daily_target 取数，减少中间节点。

### 节点3：DWD层 — dwd_sku_target → 拆为三个新表

**3.1 dwd_org_daily_target（组织通用目标，NEW）**

来源：ods_org_daily_target 全量三级数据，直接映射加校验。

**3.2 dwd_org_sku_target（组织单品目标，NEW）**

来源：dwd_org_daily_target JOIN ods_key_product_target
计算：重点单品目标 = 日目标 × 目标占比（三级各自计算，因为各自的日目标不同）

**3.3 dwd_tail_store_target（尾灯门店目标，NEW）**

来源：ods_tail_store_target 直接映射。

### 节点4：ADS层 — ads_dwd_lemen_order_shop

当前ETL：ETL-dwd_lemeng_order_detail，路径「根目录/观远开发/dwd-ads」

**字段来源替换映射：**

| 输出字段 | 原来从dwd_sku_target | 改后来源 | 关联条件 |
|---------|------|------|------|
| 总日目标 | 总日目标 | dwd_org_daily_target.日目标 | 门店名称+日期，目标层级='门店层' |
| 日毛利目标 | 日毛利目标 | dwd_org_daily_target.日毛利目标 | 同上 |
| 毛利率 | 毛利率 | dwd_org_daily_target.毛利率 | 同上 |
| 重点单品目标 | 重点单品目标 | dwd_org_sku_target.重点单品目标 | 门店名称+日期+重点单品编码，目标层级='门店层' |
| 主推商品目标 | 重点单品目标（计算） | dwd_org_sku_target.主推商品目标 | 同上 |
| 应季商品目标 | 重点单品目标（计算） | dwd_org_sku_target.应季商品目标 | 同上 |
| 尾灯门店销售目标 | 尾灯门店销售目标 | dwd_tail_store_target.尾灯门店销售目标 | 门店+日期 |
| 尾灯门店毛利额目标 | 尾灯门店毛利率目标 | dwd_tail_store_target.尾灯门店毛利率目标 | 门店+日期 |
| 门店名称 | 门店 | dwd_org_daily_target.门店名称 | — |
| 门店属性 | 门店属性 | dwd_org_daily_target.门店属性 | — |
| 门店编号 | 门店编号 | dwd_org_daily_target.组织编码 | 门店层时=门店编号 |
| 营业日期 | 日期 | dwd_org_daily_target.日期 | — |

---

## 四、改造后数据流

```
ODS层：
  ods_org_daily_target（组织日目标表，手工，含三级通用目标）← 由 ods_store_daily_target 改造
  ods_tail_store_target（尾灯门店目标表，手工，NEW）
  ods_key_product_target（重点单品目标表，手工，KEEP）

DWD层：
  dwd_org_daily_target（组织日目标表，NEW，三级通用目标）
  dwd_org_sku_target（组织单品目标表，NEW，三级单品目标）
  dwd_tail_store_target（尾灯门店目标表，NEW）

ADS层（本次改造）：
  ads_dwd_lemen_order_shop（销售单据明细门店目标all，ADAPT）
  → 字段名和结构完全不变，20+看板无需修改
```

---

## 五、关联方案总结

三个DWD表统一通过「门店名称 + 日期」关联到 ads_dwd_lemen_order_shop，单品目标再叠加「重点单品编码」。

| 来源 | 关联键 | 取数条件 |
|------|--------|---------|
| dwd_org_daily_target | 门店名称 + 日期 | 目标层级 = '门店层' |
| dwd_org_sku_target | 门店名称 + 日期 + 重点单品编码 | 目标层级 = '门店层' |
| dwd_tail_store_target | 门店 + 日期 | — |

---



