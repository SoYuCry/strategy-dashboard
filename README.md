# Strategy Dashboard

## Dev

```
pip install uv
uv sync
uv run strategy-dashboard
```

```
uv sync --dev
$env:PLAYWRIGHT_DOWNLOAD_HOST="https://npmmirror.com/mirrors/playwright"
uv run playwright install chromium
uv run pytest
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

class TradeDecision(BaseModel):
    """单个订单详情"""
    dec_id: int
    direction: Direction
    planned_vol: int              # 计划手数
    traded_vol: int               # 成交手数
    open_price: float
    open_time: datetime
    tp_time: Optional[datetime] = None # tp时间可能为空
    pnl: float = 0.0         # 总盈亏
    unrealized_pnl: float = 0.0  # 浮动中的盈亏
    status: DecisionStatus = DecisionStatus.NORMAL
# --- 3. 单个市场层级 (如 IC 或 IM) ---

class FinaceMetrics(BaseModel):
    """账户指标"""
    total_pnl: float = 0.0
    total_currency: float = 0.0
    realized_pnl: float = 0.0
    realized_currency: float = 0.0
    unrealized_pnl: float = 0.0
    unrealized_currency: float = 0.0,
    net_exposure: int = 0

class MarketDetail(BaseModel):
    """
    单个市场的详情（可复用于 IC 和 IM）
    """
    symbol: str  # 例如 "IC" 或 "IM"

    multiplier: int  # 合约乘数

    # 分钟级价格队列 (每日交易时间对应最大长度为240)
    price_queue: List[float] = Field(default_factory=list)
    
    # 该市场下的策略操作列表
    decisions: List[TradeDecision] = Field(default_factory=list)

    # 该市场下所有异常decision的ID列表
    abnormal_decs: List[int] = Field(default_factory=list)

    account_level: FinaceMetrics = Field(default_factory=FinaceMetrics)
    strategy_level: FinaceMetrics = Field(default_factory=FinaceMetrics)

    @computed_field
    @property
    def account_levels(self) -> FinaceMetrics:
        total_pnl = sum(dec.realized_pnl + dec.unrealized_pnl for dec in self.decisions)
        realized_pnl = sum(dec.realized_pnl for dec in self.decisions)
        unrealized_pnl = sum(dec.unrealized_pnl for dec in self.decisions)
        net_exposure = sum(
            dec.traded_vol if dec.direction == Direction.LONG else -dec.traded_vol
            for dec in self.decisions if dec.tp_time is None
        )
        return FinaceMetrics(
            total_pnl=total_pnl,
            total_currency=total_pnl * self.multiplier,
            realized_pnl=realized_pnl,
            realized_currency=realized_pnl * self.multiplier,
            unrealized_pnl=unrealized_pnl,
            unrealized_currency=unrealized_pnl * self.multiplier,
            net_exposure=net_exposure
        )

    # --- 自动计算字段：单个市场的统计信息 ---
    
    # @computed_field
    # @property
    # def total_pnl(self) -> float:
    #     """计算该品种下所有订单的 PnL 总和"""
    #     return sum(dec.pnl for dec in self.decisions)

    # @computed_field
    # @property
    # def total_currency(self) -> float:
    #     """total pnl换算的货币总额"""
    #     return self.total_pnl * self.multiplier

    # @computed_field
    # @property
    # def unrealized_pnl(self) -> float:
    #     """计算该品种下所有订单的浮动 PnL 总和"""
    #     return sum(dec.unrealized_pnl for dec in self.decisions)

    # @computed_field
    # @property
    # def unrealized_currency(self) -> float:
    #     """unrealized_pnl对应的货币总额"""
    #     return self.unrealized_pnl * self.multiplier

    # @computed_field
    # @property
    # def net_exposure(self) -> int:
    #     """
    #     计算该品种的净敞口 (Net Position)
    #     多头为正，空头为负。只统计未tp的订单。
    #     """
    #     exposure = 0
    #     for dec in self.decisions:
    #         if dec.tp_time is None:
    #             if dec.direction == Direction.LONG:
    #                 exposure += dec.traded_vol
    #             else:
    #                 exposure -= dec.traded_vol
    #     return exposure

# --- 4. 全局状态层级 (TradeState) ---

class TradeState(BaseModel):
    """
    全局交易状态，包含 IC 和 IM 两个市场
    """
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # 核心：复用 MarketDetail 定义 IC 和 IM
    ic_market: MarketDetail = Field(default_factory=lambda: MarketDetail(symbol="IC", multiplier=200))
    im_market: MarketDetail = Field(default_factory=lambda: MarketDetail(symbol="IM", multiplier=200))

    account_level: FinaceMetrics = Field(default_factory=FinaceMetrics)
    strategy_level: FinaceMetrics = Field(default_factory=FinaceMetrics)

    @computed_field
    @property
    def account_levels(self) -> FinaceMetrics:
        total_pnl = sum(ic_market.total_pnl + im_market.total_pnl)
        realized_pnl = sum(ic_market.realized_pnl + im_market.realized_pnl)
        unrealized_pnl = sum(ic_market.unrealized_pnl + im_market.unrealized_pnl)
        net_exposure = sum(ic_market.net_exposure + im_market.net_exposure)
        return FinaceMetrics(
            total_pnl=total_pnl,
            total_currency=total_pnl * self.multiplier,
            realized_pnl=realized_pnl,
            realized_currency=realized_pnl * self.multiplier,
            unrealized_pnl=unrealized_pnl,
            unrealized_currency=unrealized_pnl * self.multiplier,
            net_exposure=net_exposure
        )

    # --- 自动计算字段：全市场的统计信息 ---

    # @computed_field
    # @property
    # def global_pnl(self) -> float:
    #     """IC + IM 总盈亏"""
    #     return self.ic_market.total_pnl + self.im_market.total_pnl
    
    # @computed_field
    # @property
    # def global_currency(self) -> float:
    #     """IC + IM 总盈亏对应的货币总额"""
    #     return self.ic_market.total_currency + self.im_market.total_currency

    # @computed_field
    # @property
    # def global_unrealized_pnl(self) -> float:
    #     """IC + IM 总浮动盈亏"""
    #     return self.ic_market.unrealized_pnl + self.im_market.unrealized_pnl

    # @computed_field
    # @property
    # def global_unrealized_currency(self) -> float:
    #     """IC + IM 总浮动盈亏对应的货币总额"""
    #     return self.ic_market.unrealized_currency + self.im_market.unrealized_currency

    # @computed_field
    # @property
    # def global_exposure(self) -> int:
    #     """IC + IM 总净敞口 (手数)"""
    #     return self.ic_market.net_exposure + self.im_market.net_exposure
```

展示设计：

- 价格图表：使用 ECharts 绘制 IC 和 IM 的分钟级价格走势图，支持缩放和平移。
- 统计面板：显示全局 PnL、未实现 PnL 和净敞口的实时数值。
- 订单列表：展示所有交易决策的详细信息，支持按状态过滤和排序。


图标与颜色说明：
- 走势图整体仿照复盘总结图形式，多单采用红色上三角，空单绿色下三角，trade单外边缘采用黑线，tp单为白色。
注：decision list只包含trade单，tp单是根据trade单的“tp_time”生成，方向自动为trade单的反向（已tp的trade单会在卡片中打“√”）
- 订单卡的外边缘展示订单方向，多单红色，空单绿色。
- 订单卡右下角数字为pnl点数，红色表示盈利状态，绿色表示亏损状态。
- Market级/Global级的pnl和currency，红色表示盈利状态，绿色表示亏损状态。
以上可参考test_tp_decision.png中的样式
- 异常订单卡片将背景显示为橘黄色作为提醒，同时在 ABNORMAL Decisions 表中显示详细信息。
参考test_abnormal_decisions.png

其他：
走势图三角图标和订单卡均支持鼠标悬浮显示详细信息


