# README 类设计优化建议

## 问题清单

### 1. 拼写错误 ❌
**Line 51, 73, 85:**
```python
multipler: int  # ❌ 错误
```
应该是:
```python
multiplier: int  # ✅ 正确
```

---

### 2. 类型错误 ❌
**Line 54:**
```python
price_queue: List[Float] = Field(default_factory=list)  # ❌ Float 应该小写
```
应该是:
```python
price_queue: List[float] = Field(default_factory=list)  # ✅
```

---

### 3. 字段语义不清 ⚠️
**Line 40-41:**
```python
pnl: float = 0.0         # 总盈亏 - 含义不明确
unrealized_pnl: float = 0.0  # 浮动中的盈亏
```

根据需求文档,应该改为:
```python
realized_pnl: float = 0.0      # 已实现盈亏(已平仓)
unrealized_pnl: float = 0.0    # 未实现盈亏(持仓中)
```

**说明:**
- 已平仓决策: `realized_pnl` 有值, `unrealized_pnl = 0`
- 未平仓决策: `unrealized_pnl` 有值, `realized_pnl = 0`

---

### 4. net_exposure 计算错误 ❌
**Line 98:**
```python
exposure += dec.planned_vol  # ❌ 应该用实际成交手数
```
应该是:
```python
exposure += dec.traded_vol  # ✅ 使用实际成交手数
```

---

### 5. MarketDetail 缺少 Mock Account 字段 ⚠️

需求文档要求展示 Mock Account 数据,但当前类设计中没有。

**建议方案 A: 添加 Mock Account 字段**
```python
class MarketDetail(BaseModel):
    # ... 现有字段 ...
    
    # Mock Account 数据
    mock_account_pnl: float = 0.0
    mock_account_currency: float = 0.0
    mock_account_realized_pnl: float = 0.0
    mock_account_realized_currency: float = 0.0
    mock_account_exposure: int = 0
```

**建议方案 B: 嵌套结构(推荐)** ⭐
```python
class AccountMetrics(BaseModel):
    """账户指标"""
    total_pnl: float = 0.0
    total_currency: float = 0.0
    realized_pnl: float = 0.0
    realized_currency: float = 0.0
    net_exposure: int = 0

class MarketDetail(BaseModel):
    # ... 现有字段 ...
    
    actual_account: AccountMetrics = Field(default_factory=AccountMetrics)
    mock_account: AccountMetrics = Field(default_factory=AccountMetrics)
```

---

### 6. MarketDetail 计算字段需要更新 ⚠️

**Line 77-79:** 字段名应该改为 `realized_pnl`
```python
@computed_field
@property
def unrealized_pnl(self) -> float:  # ❌ 应该是 realized_pnl
    """计算该品种下所有订单的浮动 PnL 总和"""
    return sum(dec.unrealized_pnl for dec in self.decisions)
```

应该改为:
```python
@computed_field
@property
def realized_pnl(self) -> float:  # ✅
    """计算该品种下所有订单的已实现 PnL 总和"""
    return sum(dec.realized_pnl for dec in self.decisions)

@computed_field
@property
def unrealized_pnl(self) -> float:
    """计算该品种下所有订单的未实现 PnL 总和"""
    return sum(dec.unrealized_pnl for dec in self.decisions)
```

---

### 7. TradeState 缺少 Mock Account 全局汇总 ⚠️

需要添加全局 Mock Account 的计算字段:
```python
@computed_field
@property
def global_mock_account_pnl(self) -> float:
    """IC + IM Mock Account 总盈亏"""
    return self.ic_market.mock_account_pnl + self.im_market.mock_account_pnl

# ... 其他 mock account 字段
```

---

## 优化后的完整类设计

### TradeDecision (优化版)
```python
class TradeDecision(BaseModel):
    """单个订单详情"""
    dec_id: int
    direction: Direction
    planned_vol: int              # 计划手数
    traded_vol: int               # 成交手数
    open_price: float             # 开仓价格
    open_time: datetime
    tp_time: Optional[datetime] = None
    realized_pnl: float = 0.0     # ✅ 已实现盈亏(已平仓)
    unrealized_pnl: float = 0.0   # ✅ 未实现盈亏(持仓中)
    status: DecisionStatus = DecisionStatus.NORMAL
```

### MarketDetail (优化版 - 方案 A: 扁平结构)
```python
class MarketDetail(BaseModel):
    """单个市场的详情"""
    symbol: str
    multiplier: int  # ✅ 修正拼写
    price_queue: List[float] = Field(default_factory=list)  # ✅ 修正类型
    decisions: List[TradeDecision] = Field(default_factory=list)
    abnormal_decs: List[int] = Field(default_factory=list)
    
    # Actual Account 字段
    @computed_field
    @property
    def total_pnl(self) -> float:
        return sum(dec.realized_pnl + dec.unrealized_pnl for dec in self.decisions)
    
    @computed_field
    @property
    def total_currency(self) -> float:
        return self.total_pnl * self.multiplier  # ✅ 修正拼写
    
    @computed_field
    @property
    def realized_pnl(self) -> float:  # ✅ 新增
        return sum(dec.realized_pnl for dec in self.decisions)
    
    @computed_field
    @property
    def realized_currency(self) -> float:  # ✅ 新增
        return self.realized_pnl * self.multiplier
    
    @computed_field
    @property
    def unrealized_pnl(self) -> float:
        return sum(dec.unrealized_pnl for dec in self.decisions)
    
    @computed_field
    @property
    def unrealized_currency(self) -> float:
        return self.unrealized_pnl * self.multiplier
    
    @computed_field
    @property
    def net_exposure(self) -> int:
        exposure = 0
        for dec in self.decisions:
            if dec.tp_time is None:
                if dec.direction == Direction.LONG:
                    exposure += dec.traded_vol  # ✅ 修正为 traded_vol
                else:
                    exposure -= dec.traded_vol  # ✅ 修正为 traded_vol
        return exposure
    
    # Mock Account 字段 (需要从后端传入)
    mock_account_pnl: float = 0.0
    mock_account_currency: float = 0.0
    mock_account_realized_pnl: float = 0.0
    mock_account_realized_currency: float = 0.0
    mock_account_exposure: int = 0
```

### MarketDetail (优化版 - 方案 B: 嵌套结构) ⭐ 推荐
```python
class AccountMetrics(BaseModel):
    """账户指标"""
    total_pnl: float = 0.0
    total_currency: float = 0.0
    realized_pnl: float = 0.0
    realized_currency: float = 0.0
    unrealized_pnl: float = 0.0
    unrealized_currency: float = 0.0,
    net_exposure: int = 0

class MarketDetail(BaseModel):
    """单个市场的详情"""
    symbol: str
    multiplier: int
    price_queue: List[float] = Field(default_factory=list)
    decisions: List[TradeDecision] = Field(default_factory=list)
    abnormal_decs: List[int] = Field(default_factory=list)
    
    # 使用嵌套结构
    actual_account: AccountMetrics = Field(default_factory=AccountMetrics)
    mock_account: AccountMetrics = Field(default_factory=AccountMetrics)
    
    # 或者使用 computed_field 自动计算 actual_account
    @computed_field
    @property
    def actual_account(self) -> AccountMetrics:
        total_pnl = sum(dec.realized_pnl + dec.unrealized_pnl for dec in self.decisions)
        realized_pnl = sum(dec.realized_pnl for dec in self.decisions)
        net_exposure = sum(
            dec.traded_vol if dec.direction == Direction.LONG else -dec.traded_vol
            for dec in self.decisions if dec.tp_time is None
        )
        return AccountMetrics(
            total_pnl=total_pnl,
            total_currency=total_pnl * self.multiplier,
            realized_pnl=realized_pnl,
            realized_currency=realized_pnl * self.multiplier,
            net_exposure=net_exposure
        )
```

---

## 修改优先级

### P0 - 必须修复 🔴
1. ✅ 修正 `multipler` → `multiplier`
2. ✅ 修正 `List[Float]` → `List[float]`
3. ✅ 修正 `net_exposure` 使用 `traded_vol`
4. ✅ 将 `pnl` 改为 `realized_pnl`

### P1 - 重要功能 🟡
5. ✅ 添加 Mock Account 字段
6. ✅ 添加 `realized_pnl` 和 `realized_currency` 计算字段

### P2 - 优化建议 🟢
7. 💡 考虑使用嵌套结构 `AccountMetrics`
8. 💡 添加更多价格字段(avg_open_price, avg_close_price, current_price)

---

## 总结

当前类设计整体不错,但需要:
1. **修复拼写和类型错误**
2. **添加 Mock Account 支持**
3. **明确 realized_pnl 和 unrealized_pnl 的语义**
4. **修正 net_exposure 计算逻辑**

建议优先修复 P0 问题,然后根据需求文档添加 Mock Account 功能。
