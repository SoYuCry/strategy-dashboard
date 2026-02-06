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
```
    参考./Payload字段说明.md
```

界面构建：
``` 
    ./ui/pages.py | 构建dashborad整体样式
        - build_header() | 构建dashboard头部显示
        - build_charts_section() | 构建dashboard的IC/IM市场基础图表显示
        - build_strategy_cards_section() | 构建dashboard的IC/IM策略卡片基础信息显示
        - init_dashboard() | 初始化dashboard

    ./ui/components.py | 构建dashboard的ui组件
        - DEFAULT_MARK_LINES | 默认的标记线 随dashborad初始化时构建
        - make_chart_options() | 生成 ECharts 的完整 Option 配置
        - refresh_mark_lines() | 从 Payload 中提取并构建横向/纵向辅助线 (MarkLines)
        - refresh_price_chart() | 在图表上构建标记点 (MarkPoints)
        - refresh_strategy_decisions() | 全量更新 UI 中的策略运行状态展示

    ./ui/styles.py | 样式
        - get_styles() | 返回全局 CSS 样式字符串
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


