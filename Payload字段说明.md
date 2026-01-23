# Payload 字段说明

## 交易状态 - 顶层结构

| 字段 | 类型 | 说明 |
|------|------|------|
| `timestamp` | string | Payload 生成时间 (ISO 8601 格式) |
| `ic_market` | market-object | IC 合约市场 |
| `im_market` | market-object | IM 合约市场 |
| `global_finace` | finance-info | 全局财务信息 |

---

## 财务信息 (finance-info)

### **account-level** - 账户面，包含AI策略和人工交易

| 字段 | 类型 | 说明 |
|------|------|------|
| `total_pnl` | float | 总盈亏(点数) = 已实现 + 未实现 |
| `total_currency` | float | 总盈亏(¥) = total_pnl × multiplier |
| `realized_pnl` | float | 已实现盈亏(点数),仅已平仓 |
| `realized_currency` | float | 已实现盈亏(¥) |
| `unrealized_pnl` | float | 未实现盈亏(点数),仅未平仓 |
| `unrealized_currency` | float | 未实现盈亏(¥) |
| `net_exposure` | int | 净持仓(手) = 多头 - 空头 |

### **strategy-level** - 策略面，仅含AI决策收益（当前版本过滤掉ESD）

| 字段 | 类型 | 说明 |
|------|------|------|
| `total_pnl` | float | 总盈亏(点数) |
| `total_currency` | float | 总盈亏(¥) |
| `realized_pnl` | float | 已实现盈亏(点数) |
| `realized_currency` | float | 已实现盈亏(¥) |
| `unrealized_pnl` | float | 未实现盈亏(点数) |
| `unrealized_currency` | float | 未实现盈亏(¥) |
| `net_exposure` | int | 净持仓(手) |

---

## 市场对象 (market-object)

| 字段 | 类型 | 说明 |
|------|------|------|
| `symbol` | string | 期货品种代码 (如 "IC", "IM") |
| `multiplier` | number | 合约乘数,用于点数转人民币 |
| `price_queue` | float[] | 价格队列 |
| `decisions` | dec-object[] | 决策对象数组 |
| `abnormal_decs` | int[] | 异常决策id数组 |
| `market_finace` | finance-info | 该合约市场的财务信息 |

### 价格队列 (price queue)

分钟级last_close价格，最大长度240，对应交易时间 `[9:30, 11:30)`, `[13:00, 15:00)` 

---

## 决策对象 (dec-object)

| 字段 | 类型 | 说明 |
|------|------|------|
| `dec_id` | int | 决策唯一 ID |
| `direction` | string | 方向: "LONG"(多) / "SHORT"(空) |
| `planned_vol` | int | 计划手数 |
| `traded_vol` | int | 实际成交手数 |
| `open_time` | string | 开仓时间 |
| `tp_time` | string \| null | 平仓时间,null 表示未平仓 |
| `open_price` | float | 开仓价格，可能和price_queue中的分钟级价格有偏差 |
| `pnl` | number | 总计盈亏(点数) |
| `unrealized_pnl` | number | 未实现盈亏(点数),未平仓时有值 |
| `status` | string | 状态: "NORMAL" / "ABNORMAL" |

---

## 计算公式

### PNL 计算

```
多头 realized_pnl = (平仓价 - 开仓价) × 手数
空头 realized_pnl = (开仓价 - 平仓价) × 手数

多头 unrealized_pnl = (当前价 - 开仓价) × 手数
空头 unrealized_pnl = (开仓价 - 当前价) × 手数
```

### 汇总计算

```
total_pnl = Σ(realized_pnl) + Σ(unrealized_pnl)
total_currency = total_pnl × multiplier
net_exposure = Σ(多头手数) - Σ(空头手数)
```

---

## 示例场景

### 未平仓决策
```json
{
  "dec_id": 3002,
  "direction": "SHORT",
  "traded_vol": 5,
  "tp_time": null,
  "realized_pnl": 0.0,
  "unrealized_pnl": 50.0,
  "status": "OPEN"
}
```

### 已平仓决策
```json
{
  "dec_id": 3001,
  "direction": "LONG",
  "traded_vol": 10,
  "tp_time": "2026-01-08T13:00:00",
  "realized_pnl": 100.0,
  "unrealized_pnl": 0.0,
  "status": "CLOSED"
}
```
