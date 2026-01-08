# Strategy Dashboard

## Dev

```
pip install uv
uv sync
uv run strategy-dashboard
```

```
uv sync --dev
$env:PLAYWRIGHT_DOWNLOAD_HOST="https://npmmirror.com/mirrors/playwright"; uv run playwright install chromium
```

## 界面设计

State结构体:
```python
# --- 1. 基础枚举定义 ---
class Direction(str, Enum):
    LONG = "LONG"   # 买多
    SHORT = "SHORT" # 卖空/买空

class DecisionStatus(str, Enum):
    NORMAL = "NORMAL"       # 正常状态
    ABNORMAL = "ABNORMAL"   # 异常状态

# --- 2. 最小数据单元模型 ---

class MinutePrice(BaseModel):
    """分钟级价格数据"""
    ts_idx: int  # 时戳索引，4h交易时间共计240分钟，索引0-239
    price: float

class TradeDecision(BaseModel):
    """单个订单详情"""
    dec_id: int
    direction: Direction
    planned_vol: int              # 计划手数
    traded_vol: int               # 成交手数
    open_time: datetime
    tp_time: Optional[datetime] = None # tp时间可能为空
    pnl: float = 0.0         # 总盈亏
    unrealized_pnl: float = 0.0  # 浮动中的盈亏
    status: DecisionStatus = DecisionStatus.NORMAL
# --- 3. 单个市场层级 (如 IC 或 IM) ---

class MarketDetail(BaseModel):
    """
    单个市场的详情（可复用于 IC 和 IM）
    """
    symbol: str  # 例如 "IC" 或 "IM"

    multipler: int  # 合约乘数

    # 分钟级价格队列 (今日所有)
    price_queue: List[MinutePrice] = Field(default_factory=list)
    
    # 该市场下的策略操作列表
    decisions: List[TradeDecision] = Field(default_factory=list)

    # 该市场下所有异常decision的ID列表
    abnormal_decs: List[int] = Field(default_factory=list)
    # --- 自动计算字段：单个市场的统计信息 ---
    
    @computed_field
    @property
    def total_pnl(self) -> float:
        """计算该品种下所有订单的 PnL 总和"""
        return sum(dec.pnl for dec in self.decisions)

    @computed_field
    @property
    def total_currency(self) -> float:
        """total pnl换算的货币总额"""
        return self.total_pnl * self.multipler

    @computed_field
    @property
    def unrealized_pnl(self) -> float:
        """计算该品种下所有订单的浮动 PnL 总和"""
        return sum(dec.unrealized_pnl for dec in self.decisions)

    @computed_field
    @property
    def unrealized_currency(self) -> float:
        """unrealized_pnl对应的货币总额"""
        return self.unrealized_pnl * self.multipler

    @computed_field
    @property
    def net_exposure(self) -> int:
        """
        计算该品种的净敞口 (Net Position)
        多头为正，空头为负。只统计未tp的订单。
        """
        exposure = 0
        for dec in self.decisions:
            if dec.tp_time is None:
                if dec.direction == Direction.LONG:
                    exposure += dec.planned_vol
                else:
                    exposure -= dec.planned_vol
        return exposure

# --- 4. 全局状态层级 (TradeState) ---

class TradeState(BaseModel):
    """
    全局交易状态，包含 IC 和 IM 两个市场
    """
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # 核心：复用 MarketDetail 定义 IC 和 IM
    ic_market: MarketDetail = Field(default_factory=lambda: MarketDetail(symbol="IC", multipler=200))
    im_market: MarketDetail = Field(default_factory=lambda: MarketDetail(symbol="IM", multipler=200))

    # --- 自动计算字段：全市场的统计信息 ---

    @computed_field
    @property
    def global_pnl(self) -> float:
        """IC + IM 总盈亏"""
        return self.ic_market.total_pnl + self.im_market.total_pnl
    
    @computed_field
    @property
    def global_currency(self) -> float:
        """IC + IM 总盈亏对应的货币总额"""
        return self.ic_market.total_currency + self.im_market.total_currency

    @computed_field
    @property
    def global_unrealized_pnl(self) -> float:
        """IC + IM 总浮动盈亏"""
        return self.ic_market.unrealized_pnl + self.im_market.unrealized_pnl

    @computed_field
    @property
    def global_unrealized_currency(self) -> float:
        """IC + IM 总浮动盈亏对应的货币总额"""
        return self.ic_market.unrealized_currency + self.im_market.unrealized_currency

    @computed_field
    @property
    def global_exposure(self) -> int:
        """IC + IM 总净敞口 (手数)"""
        return self.ic_market.net_exposure + self.im_market.net_exposure
```


展示设计：

- 价格图表：使用 ECharts 绘制 IC 和 IM 的分钟级价格走势图，支持缩放和平移。
- 统计面板：显示全局 PnL、未实现 PnL 和净敞口的实时数值。
- 订单列表：展示所有交易决策的详细信息，支持按状态过滤和排序。TODO 颜色区分
