# 观远BI 函数帮助文档（附纠错经验）

> 最后更新：2026-06-03
> 适用环境：观远BI 数据集 / 计算字段 / 卡片SQL
> 后台引擎：Spark SQL

---

## 〇、最重要的一条

观远BI 编写逻辑有 **两个入口**，语法不同，先确认用哪个：

| 入口 | 位置 | 语法 | 字段引用 |
|------|------|------|----------|
| **SQL 编辑器** | 数据集 → 编辑SQL | 标准SQL（支持 `SUBSTR`、`CASE WHEN`、`||` 等） | `` `字段名` `` |
| **计算字段公式** | 数据集 → 新建计算字段 | Spark SQL 表达式（single-line expression） | `` `字段名` `` |

**原则**：能写SQL就写SQL（功能全、好调试）。只有需要动态计算且不改原数据集SQL时才用计算字段。

---

## 一、从报错中总结的规则

### 1.1 后台引擎确认

```
[UNRESOLVED_ROUTINE] Cannot resolve function `MID` on search path [`system`.`builtin`, `system`.`session`, `spark_catalog`.`default`]
```

→ 确认后台是 **Apache Spark SQL**，所有函数以 Spark SQL 为准。

### 1.2 已踩过的坑

| 报错信息 | 根因 | 修正 |
|----------|------|------|
| `PARSE_SYNTAX_ERROR at SUBSTR` | 计算字段中多行 `CASE WHEN` 写法可能不兼容 | 改用单行 `IF(...)` |
| `UNRESOLVED_ROUTINE: MID` | Spark SQL 无 `MID` 函数 | 改用 `SUBSTRING` |
| `[字段名]` 括号引用 | Spark SQL 不认识方括号 | 改用 `` `字段名` `` 反引号 |
| `TODAY()` | Spark SQL 无此函数 | 改用 `CURRENT_DATE` |
| `INT()` | Spark SQL 无此函数 | 改用 `CAST(... AS INT)` |
| `LEN()` | Spark SQL 无此函数 | 改用 `LENGTH()` |

---

## 二、函数速查表

### 2.1 字符串函数

| 用途 | ✅ Spark SQL 计算字段 | ✅ SQL 编辑器 |
|------|----------------------|--------------|
| 取子串 (位置+长度) | `SUBSTRING(str, start, len)` | `SUBSTR(str, start, len)` 或 `SUBSTRING(str, start, len)` |
| 取左边N字符 | `LEFT(str, n)` | `LEFT(str, n)` |
| 取右边N字符 | `RIGHT(str, n)` | `RIGHT(str, n)` |
| 字符串长度 | `LENGTH(str)` | `LENGTH(str)` |
| 拼接 | `CONCAT(a, b, c)` | `CONCAT(a, b, c)` 或 `a \|\| b` |
| 替换 | `REPLACE(str, old, new)` | `REPLACE(str, old, new)` |
| 转大写 | `UPPER(str)` | `UPPER(str)` |
| 转小写 | `LOWER(str)` | `LOWER(str)` |
| 去空格 | `TRIM(str)` | `TRIM(str)` |
| 查找位置 | `INSTR(str, substr)` | `INSTR(str, substr)` |
| 正则匹配 | `str REGEXP pattern` | `str REGEXP pattern` |
| 正则提取 | `REGEXP_EXTRACT(str, pattern, idx)` | `REGEXP_EXTRACT(str, pattern, idx)` |

### 2.2 日期时间函数

| 用途 | ✅ Spark SQL 计算字段 | ✅ SQL 编辑器 |
|------|----------------------|--------------|
| 当前日期 | `CURRENT_DATE` | `CURRENT_DATE` |
| 当前时间戳 | `CURRENT_TIMESTAMP` | `CURRENT_TIMESTAMP` |
| 取年份 | `YEAR(date)` | `YEAR(date)` |
| 取月份 | `MONTH(date)` | `MONTH(date)` |
| 取日 | `DAY(date)` | `DAY(date)` |
| 取小时 | `HOUR(ts)` | `HOUR(ts)` |
| 星期几 (1=周日) | `DAYOFWEEK(date)` | `DAYOFWEEK(date)` |
| 日期加减天 | `DATE_ADD(date, n)` | `DATE_ADD(date, n)` |
| 日期减天 | `DATE_SUB(date, n)` | `DATE_SUB(date, n)` |
| 两日期差(天) | `DATEDIFF(end, start)` | `DATEDIFF(end, start)` |
| 日期格式化 | `DATE_FORMAT(date, 'yyyyMMdd')` | `DATE_FORMAT(date, 'yyyyMMdd')` |
| 字符串转日期 | `TO_DATE(str, 'yyyy-MM-dd')` | `TO_DATE(str, 'yyyy-MM-dd')` |
| 取当前周几(1-7) | `DAYOFWEEK(date)` | `DAYOFWEEK(date)` |

### 2.3 数学函数

| 用途 | ✅ Spark SQL 计算字段 | ✅ SQL 编辑器 |
|------|----------------------|--------------|
| 四舍五入 | `ROUND(x, d)` | `ROUND(x, d)` |
| 向上取整 | `CEIL(x)` 或 `CEILING(x)` | `CEIL(x)` |
| 向下取整 | `FLOOR(x)` | `FLOOR(x)` |
| 绝对值 | `ABS(x)` | `ABS(x)` |
| 最大值 | `GREATEST(a, b, c)` | `GREATEST(a, b, c)` |
| 最小值 | `LEAST(a, b, c)` | `LEAST(a, b, c)` |
| 幂 | `POWER(x, n)` | `POWER(x, n)` |
| 平方根 | `SQRT(x)` | `SQRT(x)` |
| 取余 | `a % b` 或 `MOD(a, b)` | `a % b` |

### 2.4 类型转换

| 用途 | ✅ Spark SQL 计算字段 | ✅ SQL 编辑器 |
|------|----------------------|--------------|
| 转整数 | `CAST(x AS INT)` | `CAST(x AS INT)` |
| 转小数 | `CAST(x AS DOUBLE)` 或 `CAST(x AS DECIMAL(18,2))` | 同左 |
| 转字符串 | `CAST(x AS STRING)` | 同左 |
| 转日期 | `TO_DATE(str)` | `TO_DATE(str)` |

### 2.5 条件判断

| 用途 | ✅ Spark SQL 计算字段 | ✅ SQL 编辑器 |
|------|----------------------|--------------|
| 简单分支 | `IF(cond, true_val, false_val)` | `IF(cond, true_val, false_val)` 或 `CASE WHEN ...` |
| 多条件 | 嵌套IF 或 `CASE WHEN cond1 THEN v1 WHEN cond2 THEN v2 ELSE v3 END` | `CASE WHEN ...` |
| 空值判断 | `IFNULL(x, default)` 或 `COALESCE(x, default)` | `COALESCE(x, default)` |
| NULL判断 | `x IS NULL` / `x IS NOT NULL` | 同左 |
| 空字符串判断 | `x = ''` 或 `LENGTH(x) = 0` | 同左 |
| 除零保护 | `x / NULLIF(y, 0)` | `x / NULLIF(y, 0)` |

### 2.6 聚合函数（仅SELECT/GROUP BY上下文中可用）

| 用途 | ✅ Spark SQL | 说明 |
|------|-------------|------|
| 求和 | `SUM(col)` | |
| 计数 | `COUNT(col)` 或 `COUNT(DISTINCT col)` | |
| 平均 | `AVG(col)` | |
| 最大/最小 | `MAX(col)` / `MIN(col)` | |
| 拼接 | `CONCAT_WS(',', COLLECT_LIST(col))` | Spark SQL无GROUP_CONCAT |

---

## 三、编写规范与最佳实践

### 3.1 计算字段公式写法规范

```
✅ 正确写法:
IF(LEFT(`字段名`, 2) = 'ZD' AND LENGTH(`字段名`) >= 8, 1, 0)

❌ 错误写法:
IF(LEFT([字段名], 2) = "ZD" AND LEN([字段名]) >= 8, 1, 0)
   ^           ^  ^       ^   ^        ^  ^
   括号引用     双引号     LEN不存在   括号引用
```

### 3.2 编写流程建议

1. **优先在SQL编辑器写** — 语法自由度高，调试方便
2. **计算字段作为补充** — 仅用于无需改原SQL的快速派生字段
3. **先小范围验证** — 不确定函数是否存在时，先用 `SELECT function(args)` 在SQL编辑器中测试
4. **单行优先** — 计算字段中的公式尽量写成一行，避免解析问题

### 3.3 SQL编辑器 vs 计算字段 决策树

```
需要计算新字段？
├─ 能改原数据集SQL？ → YES → 在SQL编辑器的SELECT中加 CASE WHEN
│                              → 优点：写法灵活、一次定义全局可用
│
└─ 不能改原SQL？     → 用计算字段公式
                       → 注意：Spark SQL语法、单行IF()
```

---

## 四、常用场景模板

### 4.1 判断本周重点单品

**SQL编辑器版**（推荐）：

```sql
CASE
  WHEN SUBSTR(`属性_重点单品编码`, 1, 2) = 'ZD'
   AND LENGTH(`属性_重点单品编码`) >= 8
   AND CAST('20' || SUBSTR(`属性_重点单品编码`, 3, 2) AS INT) = YEAR(CURRENT_DATE)
   AND CAST(SUBSTR(`属性_重点单品编码`, 5, 2) AS INT) = MONTH(CURRENT_DATE)
   AND CAST(SUBSTR(`属性_重点单品编码`, 7, 2) AS INT) = CEIL(DAY(CURRENT_DATE) / 7)
  THEN 1 ELSE 0
END AS is_current_week_zd
```

**计算字段公式版**：

```
IF(LEFT(`属性_重点单品编码`, 2) = 'ZD' AND LENGTH(`属性_重点单品编码`) >= 8 AND CAST(CONCAT('20', SUBSTRING(`属性_重点单品编码`, 3, 2)) AS INT) = YEAR(CURRENT_DATE) AND CAST(SUBSTRING(`属性_重点单品编码`, 5, 2) AS INT) = MONTH(CURRENT_DATE) AND CAST(SUBSTRING(`属性_重点单品编码`, 7, 2) AS INT) = CEIL(DAY(CURRENT_DATE) / 7), 1, 0)
```

### 4.2 排除本周重点单品的指标计算

**SQL编辑器版**：

```sql
SELECT
  `营业日期`,
  SUM(CASE WHEN is_current_week_zd = 0 THEN `销售金额` ELSE 0 END) AS 排除重点单品金额,
  SUM(`销售金额`) AS 全量金额
FROM ads_lemeng_zd_order_detail
WHERE `营业日期` >= CURRENT_DATE - 7
GROUP BY `营业日期`
```

**计算字段公式版**（在卡片SQL中）：

```
-- 直接在WHERE中写内联判断
AND NOT (
  LEFT(`属性_重点单品编码`, 2) = 'ZD'
  AND CAST(CONCAT('20', SUBSTRING(`属性_重点单品编码`, 3, 2)) AS INT) = YEAR(CURRENT_DATE)
  AND CAST(SUBSTRING(`属性_重点单品编码`, 5, 2) AS INT) = MONTH(CURRENT_DATE)
  AND CAST(SUBSTRING(`属性_重点单品编码`, 7, 2) AS INT) = CEIL(DAY(CURRENT_DATE) / 7)
)
```

### 4.3 除零保护的占比计算

```sql
ROUND(
  SUM(`销售金额`) * 100.0 / NULLIF(SUM(`总销售金额`), 0),
  2
) AS 占比
```

### 4.4 周次计算（周日-周六周定义）

按 **上周日→本周六** 为一周，从月初第1天起排列第几周：

```
CEIL((DAY(date) + DAYOFWEEK(当月1号) - 1) / 7)
```

其中 `当月1号` = `DATE_SUB(date, DAY(date) - 1)`

完整公式：

```sql
CEIL((DAY(date) + DAYOFWEEK(DATE_SUB(date, DAY(date) - 1)) - 1) / 7)
```

| 日期 | 当月1号是 | 计算 | 第几周 |
|------|----------|------|--------|
| 6月1日(周一) | 周一 | CEIL((1+2-1)/7)=1 | 第1周 |
| 6月6日(周六) | 周一 | CEIL((6+2-1)/7)=1 | 第1周 |
| 6月7日(周日) | 周一 | CEIL((7+2-1)/7)=2 | 第2周 |
| 6月13日(周六) | 周一 | CEIL((13+2-1)/7)=2 | 第2周 |
| 6月14日(周日) | 周一 | CEIL((14+2-1)/7)=3 | 第3周 |

**周日特殊规则**（配送相关）：周日要货 → 下周一配送，但不影响周归属判定（仍以要货日期计算）。

---

## 五、禁止使用的函数（Spark SQL 不支持）

| 函数 | 用途 | 替代方案 |
|------|------|----------|
| `MID(str, pos, len)` | 取子串 | `SUBSTRING(str, pos, len)` |
| `LEN(str)` | 字符串长度 | `LENGTH(str)` |
| `INT(x)` | 转整数 | `CAST(x AS INT)` |
| `TODAY()` | 当前日期 | `CURRENT_DATE` |
| `NOW()` | 当前时间戳 | `CURRENT_TIMESTAMP` |
| `IIF(cond, a, b)` | 条件 | `IF(cond, a, b)` |
| `ISNULL(x, v)` | 空值替换 | `IFNULL(x, v)` 或 `COALESCE(x, v)` |
| `GROUP_CONCAT(col)` | 聚合拼接 | `CONCAT_WS(',', COLLECT_LIST(col))` |
| `[字段名]` | 引用字段 | `` `字段名` `` |

---

## 六、调试技巧

### 6.1 验证函数是否存在

在SQL编辑器中直接跑：

```sql
SELECT SUBSTRING('test', 1, 2)   -- 测试函数
```

### 6.2 验证字段引用是否正确

```sql
SELECT `字段名` FROM 表名 LIMIT 1
```

### 6.3 验证计算字段公式

先创建一个临时计算字段，公式写为你要测试的单个函数：

```
LEFT(`属性_重点单品编码`, 2)    -- 能保存即表示语法OK
```

然后逐步加条件，每加一个条件保存一次，定位到出错的那一步。

### 6.4 常见报错速查

| 报错关键词 | 可能原因 | 排查方向 |
|-----------|----------|----------|
| `UNRESOLVED_ROUTINE` | 函数名不存在 | 检查是否用了SQL Server/MySQL独有函数，替换为Spark SQL函数 |
| `PARSE_SYNTAX_ERROR` | 语法解析失败 | 检查引号（`'`不是`"`）、括号配对、是否多行 |
| `Cannot resolve column` | 字段名不存在 | 检查字段拼写、反引号是否正确 |
| `Mismatched input` | 多了或少了符号 | 检查括号、逗号、AND/OR |
