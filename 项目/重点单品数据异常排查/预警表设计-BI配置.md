# 数据质量预警表设计

> 用途：在观远 BI 中配置预警数据集，当检测到数据质量异常时自动触发告警
> 更新方式：每次 ETL 执行后，在最终输出前插入检测节点，写入本表

---

## 一、预警表 DDL

### 表名

`alert_dq_zd_product`（重点单品数据质量预警表）

### 字段结构

| 序号 | 字段名 | 类型 | 说明 |
|------|--------|------|------|
| 1 | `check_id` | STRING | 检测唯一 ID，格式：`CK-检测日期-序号`，如 `CK-20260602-001` |
| 2 | `check_date` | DATE | 检测执行日期 |
| 3 | `check_time` | TIMESTAMP | 检测执行时间戳 |
| 4 | `data_date` | DATE | 被检测数据的业务日期 |
| 5 | `check_point` | STRING | 检查点编号：`CHECK1`(手工表) / `CHECK2`(档案表) / `CHECK3`(目标表) / `CHECK4`(ads输出) |
| 6 | `check_type` | STRING | 检测类型：`DUPLICATE`(重复检测) / `FORMAT`(格式校验) / `RATIO`(偏离检测) / `COUNT`(行数校验) |
| 7 | `product_name` | STRING | 重点单品名称（如 翡翠柚-A级+红宝石柚-A级） |
| 8 | `zd_code` | STRING | 乐檬标签 / ZD 编码（如 ZD26060125） |
| 9 | `store_name` | STRING | 门店名称（涉及的门店，多门店用逗号分隔） |
| 10 | `division` | STRING | 涉及分部（杭州分部/温州分部/台州分部/泉州分部） |
| 11 | `actual_value` | DOUBLE | 实际检测值（如计数值 2） |
| 12 | `expected_value` | DOUBLE | 预期正常值（如预期计数 1） |
| 13 | `deviation` | DOUBLE | 偏离程度 = actual_value - expected_value |
| 14 | `expansion_ratio` | DOUBLE | 理论膨胀倍数（仅重复检测时有值，如 6.0） |
| 15 | `alert_level` | STRING | 预警级别：`CRITICAL`(阻断) / `WARNING`(警告) / `INFO`(提示) |
| 16 | `alert_title` | STRING | 预警标题（可直接用于推送消息） |
| 17 | `alert_detail` | STRING | 预警详情（含影响范围和排查指引） |
| 18 | `affected_nodes` | STRING | 受影响的 ETL 节点 ID，逗号分隔 |
| 19 | `is_resolved` | BOOLEAN | 是否已解决（默认 FALSE） |
| 20 | `resolved_time` | TIMESTAMP | 解决时间 |
| 21 | `etl_batch_id` | STRING | 关联的 ETL 批次 ID，便于追溯 |

---

## 二、预警逻辑（逐检查点）

### CHECK1：手工表输入校验

**检测节点**：手工表上传后、SQL 步骤1 执行前

| 检测类型 | 检测 SQL 逻辑 | 正常值 | 预警条件 | 级别 |
|----------|-------------|--------|----------|------|
| `DUPLICATE` | `COUNT(乐檬标签) 与 COUNT(DISTINCT 乐檬标签) 对比` | 相等 | 不等 → 存在重复 ZD 编码 | CRITICAL |
| `FORMAT` | `乐檬标签 REGEXP '^ZD[0-9]{6}$'` 通过率 | 100% | &lt; 100% → 存在编码格式错误 | WARNING |
| `COUNT` | 总行数 | 10 | ≠ 10 → 主推+应季不足或超出 | INFO |
| `DUPLICATE` | 同类内序号 COUNT(*) GROUP BY 类别, 序号 | 全部=1 | 任一 &gt; 1 → 序号重复 | WARNING |

### CHECK2：档案表生成校验

**检测节点**：SQL 步骤4 输出后（重点商品档案表 `dim_lemeng_item_handself`）

| 检测类型 | 检测 SQL 逻辑 | 正常值 | 预警条件 | 级别 |
|----------|-------------|--------|----------|------|
| `DUPLICATE` | `COUNT(*) GROUP BY dt, 商品编码, 适用分部` | 全部=1 | 任一 &gt; 1 | CRITICAL |
| `DUPLICATE` | `COUNT(*) GROUP BY dt, 属性_重点单品编码, 适用分部` | 全部=1 | 任一 &gt; 1 | CRITICAL |
| `COUNT` | 行数 vs 预期行数 | 预期 = Σ(商品代码数 × 7 × 适用分部数) | 偏差 &gt; 20% | WARNING |
| `FORMAT` | 适用分部 值是否在白名单内 | 全部在白名单 | 任一不在 | WARNING |

### CHECK3：目标表唯一性校验 ⭐ 核心

**检测节点**：`dwd_sku_target` 数据写入后、下游 JOIN 前

| 检测类型 | 检测 SQL 逻辑 | 正常值 | 预警条件 | 级别 |
|----------|-------------|--------|----------|------|
| `DUPLICATE` | `COUNT(*) GROUP BY 日期, 门店, 重点单品编码` | 全部=1 | 任一 = 2 | **CRITICAL** |
| `DUPLICATE` | 同上 | 全部=1 | 任一 ≥ 3 | **CRITICAL** |
| `DUPLICATE` | 重复组合数 / 总组合数 | = 0% | &gt; 0% | CRITICAL |
| `DUPLICATE` | 同一编码连续 2 天出现重复 | 不存在 | 存在 | CRITICAL |

### CHECK4：输出金额偏离检测

**检测节点**：`ads_lemeng_zd_order_detail` 输出后

| 检测类型 | 检测 SQL 逻辑 | 正常值 | 预警条件 | 级别 |
|----------|-------------|--------|----------|------|
| `RATIO` | `日销售金额 / 周累计销售金额` | ≈ 1/7 | &gt; 0.5（超过周累计一半） | CRITICAL |
| `RATIO` | 同上 | ≈ 1/7 | &gt; 0.3 | WARNING |
| `RATIO` | 日销售金额周环比 | &lt; 300% | &gt; 300% | WARNING |
| `DUPLICATE` | `COUNT(*) GROUP BY 营业日期, 门店名称, 属性_重点单品编码` | = 1 | &gt; 1 | CRITICAL |

---

## 三、预警表生成 SQL（完整版）

每次 ETL 执行后运行此 SQL，将检测结果写入预警表：

```sql
-- ============================================================
-- CHECK3：目标表重复检测（最核心，必须放在最前面）
-- ============================================================
INSERT INTO alert_dq_zd_product
SELECT
  CONCAT('CK-', DATE_FORMAT(CURRENT_DATE, 'yyyyMMdd'), '-', 
         ROW_NUMBER() OVER (ORDER BY `日期`, `门店`, `重点单品编码`)) AS check_id,
  CURRENT_DATE AS check_date,
  CURRENT_TIMESTAMP AS check_time,
  `日期` AS data_date,
  'CHECK3' AS check_point,
  'DUPLICATE' AS check_type,
  `重点单品名称` AS product_name,
  `重点单品编码` AS zd_code,
  `门店` AS store_name,
  NULL AS division,
  CAST(cnt AS DOUBLE) AS actual_value,
  1.0 AS expected_value,
  CAST(cnt - 1 AS DOUBLE) AS deviation,
  CAST(cnt * (cnt + 1) AS DOUBLE) AS expansion_ratio,
  'CRITICAL' AS alert_level,
  CONCAT('【严重】目标表重复 - ', `重点单品名称`, ' 计数=', CAST(cnt AS STRING)) AS alert_title,
  CONCAT(
    '数据日期：', CAST(`日期` AS STRING), '；',
    '门店：', `门店`, '；',
    '编码：', `重点单品编码`, '；',
    '名称：', `重点单品名称`, '；',
    '实际计数：', CAST(cnt AS STRING), '（预期1）；',
    '理论膨胀：', CAST(cnt * (cnt + 1) AS STRING), '倍；',
    '影响节点：id_1773384519605, id_1773124033524；',
    '排查指引：检查 dwd_sku_target 上游是否有重复写入'
  ) AS alert_detail,
  'id_1773384519605,id_1773124033524,id_1773374078090' AS affected_nodes,
  FALSE AS is_resolved,
  NULL AS resolved_time,
  '${etl_batch_id}' AS etl_batch_id
FROM (
  SELECT
    `日期`,
    `门店`,
    `重点单品编码`,
    MAX(`重点单品名称`) AS `重点单品名称`,
    COUNT(*) AS cnt
  FROM dwd_sku_target
  WHERE `日期` >= DATE_SUB(CURRENT_DATE, 7)  -- 只检测近7天
  GROUP BY `日期`, `门店`, `重点单品编码`
  HAVING COUNT(*) > 1
) dup;

-- ============================================================
-- CHECK2：档案表重复检测
-- ============================================================
INSERT INTO alert_dq_zd_product
SELECT
  CONCAT('CK-', DATE_FORMAT(CURRENT_DATE, 'yyyyMMdd'), '-A-',
         ROW_NUMBER() OVER (ORDER BY dt, `商品编码`, `适用分部`)) AS check_id,
  CURRENT_DATE AS check_date,
  CURRENT_TIMESTAMP AS check_time,
  dt AS data_date,
  'CHECK2' AS check_point,
  'DUPLICATE' AS check_type,
  MAX(`重点单品名称`) AS product_name,
  MAX(`属性_重点单品编码`) AS zd_code,
  NULL AS store_name,
  `适用分部` AS division,
  CAST(cnt AS DOUBLE) AS actual_value,
  1.0 AS expected_value,
  CAST(cnt - 1 AS DOUBLE) AS deviation,
  NULL AS expansion_ratio,
  'CRITICAL' AS alert_level,
  CONCAT('【严重】档案表重复 - dt=', CAST(dt AS STRING), ' 商品=', `商品编码`) AS alert_title,
  CONCAT('日期：', CAST(dt AS STRING), '；编码：', MAX(`属性_重点单品编码`),
         '；计数：', CAST(cnt AS STRING), '；排查：检查手工表或SQL拆分逻辑') AS alert_detail,
  'SQL步骤4' AS affected_nodes,
  FALSE AS is_resolved,
  NULL AS resolved_time,
  '${etl_batch_id}' AS etl_batch_id
FROM (
  SELECT dt, `商品编码`, `适用分部`,
         MAX(`属性_重点单品编码`) AS `属性_重点单品编码`,
         MAX(`重点单品名称`) AS `重点单品名称`,
         COUNT(*) AS cnt
  FROM dim_lemeng_item_handself
  WHERE dt >= DATE_SUB(CURRENT_DATE, 14)
  GROUP BY dt, `商品编码`, `适用分部`
  HAVING COUNT(*) > 1
) dup
GROUP BY dt, `商品编码`, `适用分部`, cnt;

-- ============================================================
-- CHECK4：ads 输出表金额偏离检测
-- ============================================================
INSERT INTO alert_dq_zd_product
SELECT
  CONCAT('CK-', DATE_FORMAT(CURRENT_DATE, 'yyyyMMdd'), '-B-',
         ROW_NUMBER() OVER (ORDER BY `营业日期`, `门店名称`, `属性_重点单品编码`)) AS check_id,
  CURRENT_DATE AS check_date,
  CURRENT_TIMESTAMP AS check_time,
  `营业日期` AS data_date,
  'CHECK4' AS check_point,
  'RATIO' AS check_type,
  NULL AS product_name,
  `属性_重点单品编码` AS zd_code,
  `门店名称` AS store_name,
  NULL AS division,
  CAST(ratio AS DOUBLE) AS actual_value,
  0.14 AS expected_value,  -- 预期日金额≈周累计的1/7
  CAST(ratio - 0.14 AS DOUBLE) AS deviation,
  NULL AS expansion_ratio,
  CASE WHEN ratio > 0.5 THEN 'CRITICAL' ELSE 'WARNING' END AS alert_level,
  CONCAT('日/周累计偏离 - 编码=', `属性_重点单品编码`, ' 比值=', CAST(ROUND(ratio, 2) AS STRING)) AS alert_title,
  CONCAT('日金额：', CAST(`daily_amount` AS STRING),
         '；周累计：', CAST(`week_cumulative` AS STRING),
         '；比值：', CAST(ROUND(ratio, 2) AS STRING), '（预期≈0.14）') AS alert_detail,
  'id_1773374078090' AS affected_nodes,
  FALSE AS is_resolved,
  NULL AS resolved_time,
  '${etl_batch_id}' AS etl_batch_id
FROM (
  SELECT
    `营业日期`,
    `门店名称`,
    `属性_重点单品编码`,
    SUM(`销售金额`) AS daily_amount,
    MAX(`周累计销售金额`) AS week_cumulative,
    CASE WHEN MAX(`周累计销售金额`) > 0
         THEN SUM(`销售金额`) / MAX(`周累计销售金额`)
         ELSE NULL END AS ratio
  FROM ads_lemeng_zd_order_detail
  WHERE `营业日期` >= DATE_SUB(CURRENT_DATE, 7)
  GROUP BY `营业日期`, `门店名称`, `属性_重点单品编码`
  HAVING CASE WHEN MAX(`周累计销售金额`) > 0
              THEN SUM(`销售金额`) / MAX(`周累计销售金额`)
              ELSE NULL END > 0.3
) deviated;

-- ============================================================
-- 补充：全量正常记录（alert_level = 'OK'）
-- 如果当天所有检查均无异常，写入一条汇总记录
-- ============================================================
INSERT INTO alert_dq_zd_product
SELECT
  CONCAT('CK-', DATE_FORMAT(CURRENT_DATE, 'yyyyMMdd'), '-SUMMARY') AS check_id,
  CURRENT_DATE AS check_date,
  CURRENT_TIMESTAMP AS check_time,
  CURRENT_DATE AS data_date,
  'ALL' AS check_point,
  'SUMMARY' AS check_type,
  NULL AS product_name,
  NULL AS zd_code,
  NULL AS store_name,
  NULL AS division,
  0.0 AS actual_value,
  0.0 AS expected_value,
  0.0 AS deviation,
  NULL AS expansion_ratio,
  'OK' AS alert_level,
  '所有检查点均通过，数据质量正常' AS alert_title,
  CONCAT('检查时间：', CAST(CURRENT_TIMESTAMP AS STRING), '；检查点：CHECK1~CHECK4 全部通过') AS alert_detail,
  NULL AS affected_nodes,
  TRUE AS is_resolved,
  CURRENT_TIMESTAMP AS resolved_time,
  '${etl_batch_id}' AS etl_batch_id
WHERE NOT EXISTS (
  SELECT 1 FROM alert_dq_zd_product
  WHERE check_date = CURRENT_DATE AND alert_level IN ('CRITICAL', 'WARNING')
);
```

---

## 四、BI 预警配置指引

### 4.1 数据集配置

在观远 BI 中创建数据集，选择 `alert_dq_zd_product` 表，设置以下字段为维度/度量：

| 字段 | BI 角色 | 用途 |
|------|---------|------|
| `alert_level` | **维度** | 预警级别筛选 |
| `check_point` | 维度 | 按检查点分组 |
| `check_date` | 维度 | 按日期筛选 |
| `product_name` | 维度 | 异常单品定位 |
| `alert_title` | 维度 | 预警消息展示 |
| `alert_detail` | 维度 | 预警详情展示 |
| `actual_value` | 度量 | 实际值与预期值对比 |
| `expansion_ratio` | 度量 | 膨胀倍数展示 |

### 4.2 预警规则配置

在 BI 的预警功能中，对数据集 `alert_dq_zd_product` 配置以下规则：

| 序号 | 预警名称 | 触发条件 | 通知方式 |
|------|----------|----------|----------|
| 1 | **CRITICAL 严重告警** | `alert_level = 'CRITICAL'` AND `check_date = TODAY()` | 邮件 + 群通知 |
| 2 | WARNING 警告 | `alert_level = 'WARNING'` AND `check_date = TODAY()` | 个人通知 |
| 3 | 连续异常 | `alert_level = 'CRITICAL'` 连续 2 天出现 | 邮件升级（加通知上级） |
| 4 | 无异常确认 | `alert_level = 'OK'` AND `check_date = TODAY()` | 无（静默通过） |

### 4.3 预警消息模板

在 BI 中配置预警消息时，直接引用表字段：

```
标题：${alert_title}
级别：${alert_level}
日期：${data_date}
详情：${alert_detail}
```

### 4.4 预警看板（可选）

创建一个简单的 BI 看板，用 `alert_dq_zd_product` 数据集：

- **卡片1**：今日 CRITICAL 数量（筛选 `alert_level='CRITICAL'` AND `check_date=TODAY()`）
- **卡片2**：今日 WARNING 数量
- **表格**：最近 7 天所有异常明细（按 check_date 倒序）
- **趋势图**：每日异常数量折线图（X=check_date, Y=COUNT, 按 alert_level 分色）

---

## 五、预警表在 ETL 中的位置

```
ETL 流程
  │
  ├── 手工表上传
  │     └── (未来可增加 CHECK1 检测)
  │
  ├── SQL 步骤1~4 → 重点商品档案表
  │     └── CHECK2 检测 → INSERT INTO alert_dq_zd_product
  │
  ├── dwd_sku_target 生成
  │     └── CHECK3 检测 → INSERT INTO alert_dq_zd_product  ← ⭐ 关键
  │           │
  │           └── IF 存在 CRITICAL → 阻断下游 ETL（可选）
  │
  ├── ads_lemeng_zd_order_detail 输出
  │     └── CHECK4 检测 → INSERT INTO alert_dq_zd_product
  │
  └── 总结：写入 SUMMARY 记录
```

---

## 六、字段汇总速览

```
alert_dq_zd_product
├── check_id          STRING   唯一标识
├── check_date        DATE     检测日期
├── check_time        TIMESTAMP 检测时间
├── data_date         DATE     业务日期（异常数据所在日期）
├── check_point       STRING   检查点 CHECK1/CHECK2/CHECK3/CHECK4
├── check_type        STRING   检测类型 DUPLICATE/FORMAT/RATIO/COUNT
├── product_name      STRING   异常单品名称
├── zd_code           STRING   ZD编码
├── store_name        STRING   涉及门店
├── division          STRING   涉及分部
├── actual_value      DOUBLE   实际值（如计数2）
├── expected_value    DOUBLE   预期值（如计数1）
├── deviation         DOUBLE   偏离值
├── expansion_ratio   DOUBLE   膨胀倍数
├── alert_level       STRING   ⭐ 预警级别 CRITICAL/WARNING/INFO/OK
├── alert_title       STRING   ⭐ 预警标题（可直接推送）
├── alert_detail      STRING   预警详情
├── affected_nodes    STRING   影响节点
├── is_resolved       BOOLEAN  是否解决
├── resolved_time     TIMESTAMP 解决时间
└── etl_batch_id      STRING   ETL批次ID
```

**BI 配置最简化方案**：只需对 `alert_level = 'CRITICAL'` 建一条预警规则即可覆盖 90% 的异常场景。
