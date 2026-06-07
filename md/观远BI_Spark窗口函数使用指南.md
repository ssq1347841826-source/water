# 观远 BI — Spark 窗口函数使用指南

> 来源：观远数据帮助中心 > 最佳实践 > 函数 > Spark 函数 > Spark 窗口函数及应用  
> 文档地址：https://docs.guandata.com/product/bi/428146556726673408  
> 适用平台：观远 BI（底层引擎为 Spark SQL）

---

## 一、基础语法

```sql
<窗口函数> OVER (
    PARTITION BY [分组字段]
    ORDER BY [排序字段]
    ROWS/RANGE 窗口子句
)
```

### 核心概念

| 要素 | 说明 | 必填 |
|------|------|------|
| `<窗口函数>` | 聚合函数（SUM/AVG/COUNT）或专用函数（ROW_NUMBER/RANK 等） | ✅ |
| `PARTITION BY` | 分组依据，**不减少行数**（与 GROUP BY 不同） | ❌ |
| `PARTITION BY 1` 或 `PARTITION BY NULL` | 对全表计算，不分组 | ❌ |
| `ORDER BY` | 组内排序，用于累计/排名函数 | ❌ |
| `ROWS/RANGE` | 进阶滑动窗口范围 | ❌ |

### PARTITION BY vs GROUP BY 的本质区别

| | GROUP BY | PARTITION BY |
|------|----------|-------------|
| 输出行数 | 每组一行（聚合缩减） | 保持原有行数不变 |
| 用途 | 汇总结果 | 在原表每行上附加分组计算结果 |
| 典型场景 | 日汇总、月汇总 | 占比、排名、累计值 |

---

## 二、支持的内置窗口函数

### 2.1 聚合型窗口函数

所有标准聚合函数加上 `OVER()` 即可变为窗口函数：

| 函数 | 说明 |
|------|------|
| `SUM() OVER(...)` | 分组/累计求和 |
| `AVG() OVER(...)` | 分组/累计求平均 |
| `COUNT() OVER(...)` | 分组/累计计数 |
| `MAX() OVER(...)` | 分组取最大值 |
| `MIN() OVER(...)` | 分组取最小值 |

### 2.2 专用窗口函数

| 函数 | 说明 | 示例 |
|------|------|------|
| `ROW_NUMBER()` | 组内连续唯一编号（无并列） | `ROW_NUMBER() OVER(PARTITION BY [类别] ORDER BY [金额] DESC)` |
| `RANK()` | 组内排名，并列占位（1,1,3） | `RANK() OVER(PARTITION BY [类别] ORDER BY [金额] DESC)` |
| `DENSE_RANK()` | 组内排名，并列不占位（1,1,2） | `DENSE_RANK() OVER(PARTITION BY [类别] ORDER BY [金额] DESC)` |
| `LAG(列, 偏移量)` | 向前取第 N 行，常用于环比 | `LAG([金额]) OVER(PARTITION BY [类别] ORDER BY [日期])` |
| `FIRST(列)` | 取组内第一行的值 | `FIRST([金额]) OVER(PARTITION BY [类别] ORDER BY [日期])` |
| `LAST(列)` | 取组内最后一行的值 | `LAST([金额]) OVER(PARTITION BY [类别] ORDER BY [日期])` |

---

## 三、占比计算（重点）

### 3.1 整体占比（跨所有数据）

```
SUM([指标]) / SUM([指标]) OVER(PARTITION BY NULL)
```

或等价写法：

```
SUM([指标]) / SUM([指标]) OVER(PARTITION BY 1)
```

**应用场景**：某商品销售额占全量销售额的比例。

---

### 3.2 组内占比

```
SUM([指标]) / SUM([指标]) OVER(PARTITION BY [分组字段])
```

**应用场景**：某商品销售额占其所属品类的比例。

---

### 3.3 跨层级占比

```
SUM([指标]) OVER(PARTITION BY [子层级]) / SUM([指标]) OVER(PARTITION BY [父层级])
```

**应用场景**：某中类销售额占其所属部门的比例。

---

### 3.4 在 BI 看板中使用占比计算字段

#### 配置步骤

1. **新建计算字段**，输入窗口函数公式
2. 将**分组维度**（如商品编码、类别）放入**维度栏**
3. 将**计算字段**放入**数值栏**，聚合方式选 **「最大值 (Max)」**
4. 加上日期筛选器，实现动态按筛选区间计算

#### 为什么聚合方式选「最大值」？

窗口函数已经用 `OVER()` 完成了分组计算，同一分区内每行的计算结果相同。取 `MAX` 就是在取那个正确的窗口计算结果，而不是对它再次求和或取平均。

> ⚠️ **常见错误**：对窗口函数公式使用「求和」聚合 → 同一分区的值被重复加总，结果膨胀。

---

## 四、累计计算

### 4.1 累计求和

```sql
SUM([指标]) OVER(PARTITION BY [分组字段] ORDER BY [日期])
```

每行显示截至当前日期，组内的累计值。

---

### 4.2 移动平均（近 N 天）

```sql
AVG([指标]) OVER(
    PARTITION BY [分组字段] 
    ORDER BY [日期] 
    ROWS BETWEEN (N-1) PRECEDING AND CURRENT ROW
)
```

**示例**：近 7 天移动平均

```sql
AVG([销售额]) OVER(
    PARTITION BY [商品编码] 
    ORDER BY [日期] 
    ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
)
```

---

### 4.3 移动累计（含当天往前 N 天）

```sql
SUM([指标]) OVER(
    PARTITION BY [分组字段] 
    ORDER BY [日期] 
    ROWS BETWEEN (N-1) PRECEDING AND CURRENT ROW
)
```

---

## 五、ROWS vs RANGE（进阶窗口子句）

```
ROWS BETWEEN [起点] PRECEDING AND [终点] FOLLOWING
RANGE BETWEEN [起点] PRECEDING AND [终点] FOLLOWING
```

| 类型 | 含义 | 举例 |
|------|------|------|
| `ROWS` | **物理窗口**，按行号严格选取前后 N 行 | `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` = 前 2 行 + 当前行 |
| `RANGE` | **逻辑窗口**，按 ORDER BY 字段的**值**来确定范围 | ORDER BY 日期，RANGE 按日期值大小判断，值相同的行一并纳入 |

> **经验**：大部分场景用 `ROWS` 即可。当 ORDER BY 字段有大量重复值时，`RANGE` 行为可能与预期不符。

---

## 六、环比计算

```sql
[当期值] / LAG([当期值]) OVER(PARTITION BY [分组字段] ORDER BY [日期]) - 1
```

或简化为：

```sql
([当期值] - LAG([当期值]) OVER(PARTITION BY [分组字段] ORDER BY [日期])) 
/ LAG([当期值]) OVER(PARTITION BY [分组字段] ORDER BY [日期])
```

---

## 七、注意事项与常见错误

### 7.1 `COUNT(DISTINCT ...) OVER()` 限制

**Spark SQL 原生不支持 `COUNT(DISTINCT 列) OVER()` 语法**。如果 BI 报错：

> `DISTINCT` is not supported with window functions

**解决方案**：

| 方案 | 做法 | 是否受 BI 筛选器影响 |
|------|------|:---:|
| **ETL 预计算** | 在 ETL 中用 `COUNT(DISTINCT ...)` 算出常量，下发给 BI 引用 | ❌ 固化值 |
| **DENSE_RANK 技巧** | `MAX(DENSE_RANK() OVER(ORDER BY [商品编码]) + DENSE_RANK() OVER(ORDER BY [商品编码] DESC) - 1)` 模拟去重计数 | ✅ 动态 |
| **BI 内置功能** | 使用「高级计算-占比」可视化配置，无需手写 | ✅ 动态 |

### 7.2 聚合方式必须选「最大值」

窗口函数计算字段在 BI 数值栏中，聚合方式永远是 **「最大值」**，不要选「求和」或「平均值」。

### 7.3 维度字段与 PARTITION BY 的关系

- BI 看板的**维度栏**放置的字段，应该与窗口函数的 `PARTITION BY` 字段**一致或有上卷关系**
- 如果维度栏放了不在 `PARTITION BY` 中的字段，窗口函数结果会按该维度拆分，每行值可能不同

### 7.4 PARTITION BY NULL 的意义

```sql
SUM([销售金额]) OVER(PARTITION BY NULL)
```

= 对**全表**求和，无视看板维度栏的分组。常用于：

- 计算全面占比的分母
- 计算在售 SKU 总数
- 计算全局排名

### 7.5 性能注意

- 窗口函数在处理大数据量时会增加查询开销
- 当看板需要频繁按日期范围刷新时，优先在 **BI 看板层计算窗口函数**，而非在 ETL 中固化
- ETL 中固化的窗口函数值不会随 BI 筛选器动态变化

### 7.6 空值处理

窗口函数中 `SUM()` 默认忽略 NULL 值。如果需要对 NULL 值做特殊处理：

```sql
SUM(COALESCE([指标], 0)) OVER(PARTITION BY [类别])
```

---

## 八、实战案例汇总

| 需求 | 公式 | BI 聚合方式 |
|------|------|:---:|
| 商品/品类销售占全量比 | `SUM([销售金额]) / SUM([销售金额]) OVER(PARTITION BY NULL)` | MAX |
| 商品占其品类的销售比 | `SUM([销售金额]) / SUM([销售金额]) OVER(PARTITION BY [品类])` | MAX |
| 品类占其部门的销售比 | `SUM([销售金额]) OVER(PARTITION BY [品类]) / SUM([销售金额]) OVER(PARTITION BY [部门])` | MAX |
| 各品类销量排名 | `ROW_NUMBER() OVER(PARTITION BY NULL ORDER BY SUM([销售金额]) DESC)` | MAX |
| 日环比 | `SUM([销售额])/LAG(SUM([销售额])) OVER(ORDER BY [日期]) - 1` | — |
| 近 7 日移动平均 | `AVG([销售额]) OVER(ORDER BY [日期] ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)` | MAX |
| 年度累计 | `SUM([销售额]) OVER(PARTITION BY [年份] ORDER BY [月份])` | MAX |
| 在售 SKU 总数 (全量) | `MAX(DENSE_RANK() OVER(ORDER BY [商品编码]))` 或 ETL 预计算 | MAX |
| YTD 累计 | `SUM([销售额]) OVER(PARTITION BY [年份] ORDER BY [日期])` | MAX |

---

> **最后更新**：2026-06-02  
> **基于文档**：观远数据帮助中心 — Spark 窗口函数及应用
