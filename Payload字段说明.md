# Payload 字段说明

## 交易状态 - 顶层结构

| 字段 | 类型 | 说明 |
|------|------|------|
| `timestamp` | string | Payload 生成时间 (ISO 8601 格式) |
| `db_timestamp` | string | 从db获取的最新时间 (ISO 8601 格式) |
| `ic_market` | market-object | IC 合约市场 |
| `im_market` | market-object | IM 合约市场 |
| `global_finance` | finance-info | 全局财务信息 |

---

## 财务信息 (finance-info)

| 字段 | 类型 | 说明 |
|------|------|------|
| `account_pnl` | float | 账户 总盈亏(点数) = 已实现 + 未实现 |
| `account_currency` | float | 账户 总盈亏(¥) = total_pnl × multiplier |
| `account_net_exposure` | int | 账户 净持仓(手) = 多头 - 空头 |
| `total_pnl` | float | 策略 总盈亏(点数) |
| `total_currency` | float | 策略 总盈亏(¥) |
| `realized_pnl` | float | 策略 已实现盈亏(点数) |
| `realized_currency` | float | 策略 已实现盈亏(¥) |
| `unrealized_pnl` | float | 策略 未实现盈亏(点数) |
| `unrealized_currency` | float | 策略 未实现盈亏(¥) 
| `net_exposure` | int | 策略 净持仓(手) |
---

## 市场对象 (market-object)

| 字段 | 类型 | 说明 |
|------|------|------|
| `symbol` | string | 期货品种代码 (如 "IC", "IM") |
| `multiplier` | number | 合约乘数,用于点数转人民币 |
| `price_queue` | float[] | 价格队列 |
| `decisions` | dec-object[] | 决策对象数组 |
| `abnormal_decs` | int[] | 异常决策id数组 |
| `cur_price` | float | 当前最新价 |
| `price_change_pct` | float | 当前价与昨结算价变动百分比 |
| `account_min_currency` | float | 策略 最小盈亏(¥) |
| `min_touch_time` | string | 策略 达到最小盈亏的时间(HH:mm) |
| `account_max_currency` | float | 策略 最大盈亏(¥) |
| `max_touch_time` | string | 策略 达到最大盈亏的时间(HH:mm) |
| `market_finance` | finance-info | 该合约市场的财务信息 |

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
| `open_time` | string | 开仓时间 | (注意：时间不应该晚于最新的价格队列)
| `tp_time` | string \| None | 平仓时间,None 表示未平仓 |
| `tp_vol` | string \| None | 平仓手数,None 表示未平仓 |
| `open_price` | float | 开仓价格，可能和price_queue中的分钟级价格有偏差 |
| `pnl` | number | 总计盈亏(点数) |
| `unrealized_pnl` | number | 未实现盈亏(点数),未平仓时有值 |
| `tp_status` | string | 状态: "NOT_TP" / "FULL_TP" / "PART_TP"|
| `dec_status` | string | 状态: "NORMAL" / "ABNORMAL" |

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
  "planned_vol": 5,
  "traded_vol": 5,
  "open_time": "2026-01-08T11:10:00",
  "tp_time": None,
  "tp_vol": 0,
  "open_price": 5990.0,
  "pnl": 200.0,
  "unrealized_pnl": 0.0,
  "tp_status": "NOT_TP",
  "dec_status": "NORMAL"
}
```

### 已平仓决策
```json
{
  "dec_id": 3001,
  "direction": "LONG",
  "planned_vol": 10, 
  "traded_vol": 10,
  "open_time": "2026-01-08T11:00:00",
  "tp_time": "2026-01-08T13:00:00",
  "tp_vol": 10,
  "open_price": 5990.0, 
  "pnl": 200.0, 
  "unrealized_pnl": 0.0, 
  "tp_status": "FULL_TP",
  "dec_status": "NORMAL" 
}
```

### Example
```json
{
  "timestamp": "2026-01-08T12:00:00", // Payload 生成时间 (ISO 8601)
  "db_timestamp": "2026-01-08T11:59:50", // 从数据库获取的最新时间
  "ic_market": {
      "symbol": "IC", 
      "multiplier": 200, // 合约乘数
      "price_queue": [ // 最近分钟级 price/last_close 队列
          6000.0,
          6010.0
      ],
      "decisions": [ // 决策数组
          {
              "dec_id": 3001, // 决策唯一 ID
              "direction": "LONG", // 方向: "LONG"(多) / "SHORT"(空)
              "planned_vol": 10, // 计划手数
              "traded_vol": 10, // 已成交手数
              "open_time": "2026-01-08T11:00:00", // 开仓时间
              "tp_time": "2026-01-08T13:00:00", // 平仓时间 (None 表示未平)
              "tp_vol": 10,
              "open_price": 5990.0, // 开仓价
              "pnl": 200.0, // 总计盈亏（点数），已实现+未实现
              "unrealized_pnl": 0.0, // 未实现盈亏（点数），未平仓时有值
              "tp_status": "FULL_TP",
              "dec_status": "NORMAL" // 状态: "NORMAL" / "ABNORMAL"
          },
          {
              "dec_id": 3002,
              "direction": "SHORT",
              "planned_vol": 5,
              "traded_vol": 5,
              "open_time": "2026-01-08T11:10:00",
              "tp_time": None, // 未平仓
              "tp_vol": 0,
              "open_price": 5990.0,
              "pnl": 200.0,
              "unrealized_pnl": 0.0,
              "tp_status": "NOT_TP",
              "dec_status": "NORMAL"
          }
      ],
      "cur_price": 6010, 
      "price_change_pct": -0.03,
      "abnormal_decs": [], // 异常决策 id 列表
      "min_currency":0.0,
      "min_time":"00:00",
      "max_currency":0.0,
      "max_time":"00:00",
      "market_finance": { // 该合约下的财务汇总（字段含义见上方 finance-info）
          "account_pnl":  0.0, // 账户点数盈亏
          "account_currency": 0.0, // 账户人民币盈亏
          "account_net_exposure": 0, // 账户净持仓(手)
          "total_pnl": 0.0, // 策略总点数盈亏
          "total_currency": 0.0, // 策略总人民币盈亏
          "realized_pnl": 0.0, // 已实现点数盈亏
          "realized_currency": 0.0, // 已实现人民币盈亏
          "unrealized_pnl": 0.0, // 未实现点数盈亏
          "unrealized_currency": 0.0, // 未实现人民币盈亏
          "net_exposure": 0 // 策略净持仓(手)
      }
  },
  "im_market": {
      "symbol": "IM",
      "multiplier": 200,
      "price_queue": [],
      "decisions": [],
      "abnormal_decs": [],
      "cur_price": 0.0, 
      "price_change_pct": 0.00,
      "min_currency":0.0,
      "min_time":"00:00",
      "max_currency":0.0,
      "max_time":"00:00",
      "market_finance": {
          "account_pnl":  0.0,
          "account_currency": 0.0,
          "account_net_exposure": 0,
          "total_pnl": 0.0,
          "total_currency": 0.0,
          "realized_pnl": 0.0,
          "realized_currency": 0.0,
          "unrealized_pnl": 0.0,
          "unrealized_currency": 0.0,
          "net_exposure": 0
      }
  },
  "global_finance": { // 全局财务汇总（跨合约）
      "account_pnl":  0.0, // 全账户点数盈亏
      "account_currency": 0.0, // 全账户人民币盈亏
      "account_net_exposure": 0, // 全账户净持仓(手)
      "total_pnl": 0.0,
      "total_currency": 0.0,
      "realized_pnl": 0.0,
      "realized_currency": 0.0,
      "unrealized_pnl": 0.0,
      "unrealized_currency": 0.0,
      "net_exposure": 0
  }
}
 ```
```
