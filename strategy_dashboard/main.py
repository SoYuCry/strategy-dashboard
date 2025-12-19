from nicegui import ui
import random
import asyncio

# ==========================================
# 1. 后端模拟数据类 (State)
# ==========================================
class TradingState:
    def __init__(self):
        self.balance = 100000.0
        self.market_prices = {"BTC": 65000.0, "ETH": 3500.0}
        self.decisions = []  # 存放交易决策数据
        
        # 生成固定的交易时段时间轴
        self.trading_timeaxis = self.generate_trading_timeaxis()
        # 初始化PnL数据，对应每个时间点，使用 None 表示无数据
        self.pnl_data = [None] * len(self.trading_timeaxis)
        self.current_time_index = 0  # 当前时间在时间轴中的索引
        
        # 模拟持仓结构：Master 策略下包含 Sub 订单
        self.positions = {
            "Strategy_A": {
                "symbol": "BTC",
                "sub_orders": [
                    {"id": "sub_1", "size": 0.5, "entry": 64800},
                    {"id": "sub_2", "size": 0.2, "entry": 65100}
                ]
            },
            "Strategy_B": {
                "symbol": "ETH",
                "sub_orders": [
                    {"id": "sub_3", "size": 10, "entry": 3450}
                ]
            }
        }

    def generate_trading_timeaxis(self):
        """生成交易时段的时间轴：9:30-11:30, 13:00-15:00"""
        timeaxis = []
        
        # 上午时段：9:30-11:30 (每5分钟一个点)
        for hour in range(9, 12):
            start_min = 30 if hour == 9 else 0
            end_min = 30 if hour == 11 else 60
            for minute in range(start_min, end_min, 5):
                timeaxis.append(f"{hour:02d}:{minute:02d}")
        
        # 下午时段：13:00-15:00 (每5分钟一个点)
        for hour in range(13, 16):
            end_min = 0 if hour == 15 else 60
            for minute in range(0, end_min, 5):
                timeaxis.append(f"{hour:02d}:{minute:02d}")
        
        return timeaxis

    def get_current_time_slot(self):
        """获取当前应该对应的时间槽"""
        return self.trading_timeaxis[self.current_time_index]

    def advance_time(self):
        """推进到下一个时间槽"""
        self.current_time_index = (self.current_time_index + 1) % len(self.trading_timeaxis)

    def update_current_pnl(self, pnl_value):
        """更新当前时间槽的PnL值"""
        self.pnl_data[self.current_time_index] = pnl_value

    def is_decision_time(self):
        """检查当前时间是否允许生成决策（11:00之后和13:30之后）"""
        current_time = self.get_current_time_slot()
        hour, minute = map(int, current_time.split(':'))
        
        # 上午：11:00-11:30
        morning_decision_time = (hour == 11 and minute >= 0)
        # 下午：13:30-15:00  
        afternoon_decision_time = (hour == 13 and minute >= 30) or (hour == 14) or (hour == 15 and minute == 0)
        
        return morning_decision_time or afternoon_decision_time

    def add_decision(self, decision_type, symbol, reason, confidence):
        """添加交易决策"""
        current_time = self.get_current_time_slot()
        self.decisions.append({
            "timestamp": current_time,
            "type": decision_type,  # "BUY", "SELL", "HOLD"
            "symbol": symbol,
            "reason": reason,
            "confidence": confidence,  # 0-100
            "pnl": self.get_total_pnl(),
            "time_index": self.current_time_index
        })

    def get_total_pnl(self):
        """根据当前价格实时计算总 PnL"""
        total_pnl = 0
        for strategy, data in self.positions.items():
            current_price = self.market_prices.get(data['symbol'], 0)
            for order in data['sub_orders']:
                # 简单计算：(当前价 - 均价) * 数量
                pnl = (current_price - order['entry']) * order['size']
                total_pnl += pnl
        return total_pnl

state = TradingState()

# ==========================================
# 2. UI 组件构建
# ==========================================
@ui.page('/')
def dashboard():
    # --- 样式调整 (Dark Mode 更有交易感) ---
    ui.colors(primary='#5898d4', secondary='#26a69a', accent='#ef5350')
    ui.query('body').style('background-color: #121212; color: #e0e0e0')

    # --- 顶部：核心指标 (HUD) ---
    with ui.row().classes('w-full justify-between items-center q-pa-md bg-grey-9 shadow-2'):
        with ui.row().classes('items-center gap-4'):
            ui.icon('monitor_heart', size='32px', color='primary')
            ui.label('QUANT OBSERVER').classes('text-h5 text-bold')
        
        with ui.row().classes('gap-8'):
            with ui.column().classes('items-end gap-0'):
                ui.label('NET WORTH (USDT)').classes('text-caption text-grey')
                # 绑定数据的 Label
                lbl_balance = ui.label(f"${state.balance:,.2f}").classes('text-h6')
            
            with ui.column().classes('items-end gap-0'):
                ui.label('REAL-TIME PnL').classes('text-caption text-grey')
                lbl_pnl = ui.label("$0.00").classes('text-h4 text-bold')

    # --- 中部：ECharts 实时 PnL 曲线 ---
    # 定义 ECharts 配置
    chart_options = {
        'backgroundColor': 'transparent',
        'tooltip': {
            'show': False  # 禁用主图表的tooltip
        },
        'grid': {'left': '3%', 'right': '4%', 'bottom': '8%', 'containLabel': True},
        'xAxis': {
            'type': 'category',
            'data': state.trading_timeaxis,  # 使用固定的交易时段
            'axisLine': {'lineStyle': {'color': '#757575'}},
            'axisLabel': {
                'rotate': 45,  # 旋转标签以适应更多时间点
                'fontSize': 10,
                'color': '#999'
            },
            'splitLine': {
                'show': True,
                'lineStyle': {'color': '#333', 'type': 'dashed'}
            }
        },
        'yAxis': {
            'type': 'value',
            'splitLine': {'lineStyle': {'color': '#333'}},
            'axisLine': {'lineStyle': {'color': '#757575'}}
        },
        'series': [{
            'name': 'PnL',
            'type': 'line',
            'smooth': True,
            'showSymbol': True,
            'symbolSize': 4,
            'connectNulls': False,  # 关键：不连接 null 值，避免画虚线
            'areaStyle': {'opacity': 0.1},
            'itemStyle': {'color': '#5898d4'},
            'data': state.pnl_data,  # 使用固定长度的数据数组
            'markLine': {
                'silent': True,  # 不响应鼠标事件
                'symbol': 'none',  # 移除箭头
                'lineStyle': {
                    'color': 'rgba(255, 167, 38, 0.6)',  # 带透明度的橙色
                    'width': 2,
                    'type': 'dashed'
                },
                'label': {
                    'show': True,
                    'position': 'start',
                    'formatter': '{b}',
                    'color': 'rgba(255, 167, 38, 0.9)',
                    'fontSize': 10,
                    'fontWeight': 'normal',
                    'backgroundColor': 'rgba(255, 167, 38, 0.05)',
                    'padding': [2, 5],
                    'borderRadius': 2
                },
                'data': [
                    {
                        'name': 'Trade Start',
                        'xAxis': '11:00'
                    },
                    {
                        'name': 'TP Start', 
                        'xAxis': '13:30'
                    }
                ]
            },
            'markPoint': {
                'symbol': 'circle',
                'symbolSize': 12,
                'itemStyle': {
                    'color': 'transparent',
                    'borderColor': '#fff',
                    'borderWidth': 2
                },
                'label': {
                    'show': True,
                    'position': 'top',
                    'distance': 15,
                    'formatter': '''function(params) {
                        // 从决策数据中查找对应的详细信息
                        let decisions = window.chartDecisions || [];
                        let decision = decisions.find(d => d.timestamp === params.data.coord[0]);
                        
                        if (!decision) return '';
                        
                        // 根据决策类型选择图标和颜色
                        let icon = decision.type === 'BUY' ? '📈' : decision.type === 'SELL' ? '📉' : '⏸️';
                        let typeColor = decision.type === 'BUY' ? '#66bb6a' : decision.type === 'SELL' ? '#ef5350' : '#ffa726';
                        
                        // 多行信息显示
                        let lines = [];
                        lines.push(icon + ' ' + decision.type + ' ' + decision.symbol);
                        lines.push('$' + decision.pnl.toFixed(0));
                        lines.push(decision.confidence + '%');
                        
                        return lines.join('\\n');
                    }''',
                    'rich': {
                        'decision': {
                            'color': '#fff',
                            'fontSize': 10,
                            'fontWeight': 'bold',
                            'lineHeight': 14
                        }
                    },
                    'color': '#fff',
                    'fontSize': 9,
                    'fontWeight': 'bold',
                    'lineHeight': 12,
                    'backgroundColor': 'rgba(0,0,0,0.7)',
                    'borderColor': '#333',
                    'borderWidth': 1,
                    'borderRadius': 4,
                    'padding': [3, 6]
                },
                'tooltip': {
                    'show': True,
                    'enterable': False,
                    'position': '''function(point, params, dom, rect, size) {
                        // 智能positioning算法避免重叠
                        let chartWidth = size.viewSize[0];
                        let chartHeight = size.viewSize[1];
                        let tooltipWidth = size.contentSize[0];
                        let tooltipHeight = size.contentSize[1];
                        
                        // 从决策数据中获取同一时间的其他决策
                        let decisions = window.chartDecisions || [];
                        let currentTimestamp = params.data.coord[0];
                        let sameTimeDecisions = decisions.filter(d => d.timestamp === currentTimestamp);
                        
                        let x = point[0];
                        let y = point[1];
                        
                        // 如果同一时间有多个决策，使用垂直分布
                        if (sameTimeDecisions.length > 1) {
                            let currentDecisionIndex = sameTimeDecisions.findIndex(d => 
                                d.timestamp === currentTimestamp && d.type === params.data.name.split('\\n')[0]
                            );
                            
                            if (currentDecisionIndex >= 0) {
                                // 垂直分散tooltip
                                y = y - (currentDecisionIndex * 120) + (sameTimeDecisions.length * 20);
                            }
                        }
                        
                        // 边界检查
                        if (x + tooltipWidth > chartWidth) {
                            x = point[0] - tooltipWidth - 20; // 左对齐
                        } else {
                            x = point[0] + 20; // 右对齐
                        }
                        
                        if (y - tooltipHeight < 0) {
                            y = point[1] + 30; // 下方显示
                        } else {
                            y = point[1] - tooltipHeight - 10; // 上方显示
                        }
                        
                        return [x, y];
                    }''',
                    'formatter': '''function(params) {
                        // 从决策数据中查找对应的详细信息
                        let decisions = window.chartDecisions || [];
                        let timestamp = params.data.coord[0];
                        let decision = decisions.find(d => d.timestamp === timestamp);
                        
                        if (!decision) return '';
                        
                        let result = '<div style="color: #fff; background: rgba(45,45,45,0.98); padding: 10px 12px; border-radius: 8px; box-shadow: 0 4px 15px rgba(0,0,0,0.6); min-width: 180px; max-width: 220px; border: 1px solid #777;">';
                        
                        // 头部信息（更紧凑）
                        let icon = decision.type === 'BUY' ? '📈' : decision.type === 'SELL' ? '📉' : '⏸️';
                        let typeColor = decision.type === 'BUY' ? '#66bb6a' : decision.type === 'SELL' ? '#ef5350' : '#ffa726';
                        result += '<div style="font-weight: bold; font-size: 11px; margin-bottom: 8px; border-bottom: 1px solid #666; padding-bottom: 5px; display: flex; justify-content: space-between; align-items: center;">';
                        result += '<span style="color: ' + typeColor + ';">' + icon + ' ' + decision.type + ' ' + decision.symbol + '</span>';
                        result += '<span style="color: #aaa; font-size: 9px;">' + decision.timestamp + '</span>';
                        result += '</div>';
                        
                        // 紧凑的信息行
                        // PnL信息
                        let pnlColor = decision.pnl >= 0 ? '#66bb6a' : '#ef5350';
                        result += '<div style="margin: 6px 0; display: flex; justify-content: space-between; align-items: center;">';
                        result += '<span style="color: #ccc; font-size: 10px;">💰 PnL:</span>';
                        result += '<span style="color: ' + pnlColor + '; font-weight: bold; font-size: 12px;">$' + decision.pnl.toFixed(2) + '</span>';
                        result += '</div>';
                        
                        // 置信度
                        result += '<div style="margin: 6px 0; display: flex; justify-content: space-between; align-items: center;">';
                        result += '<span style="color: #ccc; font-size: 10px;">🔥 Conf:</span>';
                        result += '<span style="color: #ffa726; font-weight: bold; font-size: 11px;">' + decision.confidence + '%</span>';
                        result += '</div>';
                        
                        // 决策原因（更短）
                        let shortReason = decision.reason.length > 35 ? decision.reason.substring(0, 32) + '...' : decision.reason;
                        result += '<div style="margin: 8px 0 4px 0;">';
                        result += '<div style="color: #ccc; font-size: 9px; margin-bottom: 3px;">🎯 Analysis:</div>';
                        result += '<div style="color: #fff; font-size: 9px; line-height: 1.3; opacity: 0.9;">' + shortReason + '</div>';
                        result += '</div>';
                        
                        result += '</div>';
                        return result;
                    }'''
                },
                'data': []
            }
        }]
    }

    
    with ui.card().classes('w-full h-64 bg-grey-10 q-mt-md no-shadow border border-gray-800'):
        # ECharts 容器
        pnl_chart = ui.echart(options=chart_options).classes('w-full h-full')

    # --- 底部：持仓详情 (分层展示) ---
    # 使用 Container 动态刷新持仓，而不是每次重绘整个 Table
    positions_container = ui.column().classes('w-full q-mt-md gap-4')
    
    # 存储 UI 组件的引用，用于后续更新
    position_labels = {}  # 存储各种 label 的引用
    positions_initialized = False

    def render_positions():
        """渲染持仓卡片，只在持仓结构变化时调用"""
        global positions_initialized
        positions_container.clear()
        position_labels.clear()
        
        with positions_container:
            ui.label('ACTIVE POSITIONS').classes('text-subtitle2 text-grey q-mb-xs')
            
            # 遍历 Master 策略
            for name, data in state.positions.items():
                symbol = data['symbol']
                current_price = state.market_prices.get(symbol, 0)
                
                # 计算该策略组的总 PnL 和总持仓
                group_size = sum(o['size'] for o in data['sub_orders'])
                avg_entry = sum(o['entry'] * o['size'] for o in data['sub_orders']) / group_size if group_size else 0
                group_pnl = (current_price - avg_entry) * group_size
                pnl_color = 'text-green-400' if group_pnl >= 0 else 'text-red-400'

                # 创建卡片
                with ui.card().classes('w-full bg-grey-9 border-l-4 border-l-primary p-0'):
                    # 存储 expansion 的标题，用于后续更新
                    expansion = ui.expansion(f"{name} | {symbol} | Size: {group_size:.2f}").classes('w-full text-white')
                    position_labels[f"{name}_expansion"] = expansion
                    
                    with expansion:
                        # Header slot (自定义折叠面板头部显示实时 PnL)
                        with ui.row().classes('w-full justify-between items-center q-pr-md'):
                            ui.label(f"{name} ({symbol})").classes('text-bold')
                            group_pnl_label = ui.label(f"${group_pnl:+.2f}").classes(f'text-lg font-mono {pnl_color}')
                            position_labels[f"{name}_group_pnl"] = group_pnl_label

                        # 子订单列表 (Table)
                        with ui.column().classes('w-full bg-black p-4'):
                            # 简单的 Grid 布局显示子单
                            with ui.grid(columns=4).classes('w-full text-grey-5 text-caption border-b border-grey-8 pb-2 mb-2'):
                                ui.label('SUB ORDER ID')
                                ui.label('SIZE')
                                ui.label('ENTRY PRICE')
                                ui.label('PnL')
                            
                            for order in data['sub_orders']:
                                sub_pnl = (current_price - order['entry']) * order['size']
                                sub_color = 'text-green' if sub_pnl >= 0 else 'text-red'
                                with ui.grid(columns=4).classes('w-full items-center font-mono text-sm'):
                                    ui.label(order['id'])
                                    size_label = ui.label(str(order['size']))
                                    position_labels[f"{name}_{order['id']}_size"] = size_label
                                    ui.label(f"${order['entry']}")
                                    sub_pnl_label = ui.label(f"${sub_pnl:+.2f}").classes(sub_color)
                                    position_labels[f"{name}_{order['id']}_pnl"] = sub_pnl_label
        
        positions_initialized = True

    def update_position_values():
        """只更新数值，不重新创建 UI 组件"""
        if not positions_initialized:
            return
            
        for name, data in state.positions.items():
            symbol = data['symbol']
            current_price = state.market_prices.get(symbol, 0)
            
            # 计算该策略组的总 PnL 和总持仓
            group_size = sum(o['size'] for o in data['sub_orders'])
            avg_entry = sum(o['entry'] * o['size'] for o in data['sub_orders']) / group_size if group_size else 0
            group_pnl = (current_price - avg_entry) * group_size
            
            # 更新策略组的标题
            if f"{name}_expansion" in position_labels:
                position_labels[f"{name}_expansion"].text = f"{name} | {symbol} | Size: {group_size:.2f}"
            
            # 更新策略组 PnL
            if f"{name}_group_pnl" in position_labels:
                pnl_color = 'text-green-400' if group_pnl >= 0 else 'text-red-400'
                group_pnl_label = position_labels[f"{name}_group_pnl"]
                group_pnl_label.text = f"${group_pnl:+.2f}"
                group_pnl_label.classes(remove='text-green-400 text-red-400', add=pnl_color)
            
            # 更新子订单数值
            for order in data['sub_orders']:
                sub_pnl = (current_price - order['entry']) * order['size']
                
                # 更新 size
                if f"{name}_{order['id']}_size" in position_labels:
                    position_labels[f"{name}_{order['id']}_size"].text = str(order['size'])
                
                # 更新 PnL
                if f"{name}_{order['id']}_pnl" in position_labels:
                    sub_color = 'text-green' if sub_pnl >= 0 else 'text-red'
                    sub_pnl_label = position_labels[f"{name}_{order['id']}_pnl"]
                    sub_pnl_label.text = f"${sub_pnl:+.2f}"
                    sub_pnl_label.classes(remove='text-green text-red', add=sub_color)

    # 初次渲染持仓
    render_positions()

    # ==========================================
    # 3. 核心更新循环 (The Heartbeat)
    # ==========================================
    # 添加计数器控制图表更新频率
    chart_update_counter = 0
    chart_update_interval = 1  # 每1秒推进到下一个时间点（更快的节奏）

    async def update_ticker():
        """
        1秒执行一次：
        1. 获取最新价格
        2. 计算 PnL
        3. 更新顶部数字和持仓信息
        4. 每10秒推进到下一个交易时间点
        """
        nonlocal chart_update_counter
        
        # 1. 模拟价格变动（11点前和13:30前波动更大）
        current_time = state.get_current_time_slot()
        hour, minute = map(int, current_time.split(':'))
        
        # 判断是否为决策前的预热期
        is_pre_decision_time = (hour < 11) or (hour == 13 and minute < 30)
        
        if is_pre_decision_time:
            # 决策前波动更大，营造市场预热氛围
            btc_volatility = random.uniform(-120, 120)  # BTC波动±120
            eth_volatility = random.uniform(-25, 25)    # ETH波动±25
        else:
            # 决策期间波动相对稳定
            btc_volatility = random.uniform(-50, 50)    # BTC波动±50
            eth_volatility = random.uniform(-10, 10)    # ETH波动±10
        
        state.market_prices["BTC"] += btc_volatility
        state.market_prices["ETH"] += eth_volatility
        
        # 2. 计算当前总 PnL
        current_pnl = state.get_total_pnl()

        # 3. 总是更新 HUD（保持实时性）
        pnl_color = 'text-green-400' if current_pnl >= 0 else 'text-red-400'
        lbl_pnl.text = f"${current_pnl:+,.2f}"
        lbl_pnl.classes(remove='text-green-400 text-red-400', add=pnl_color)
        
        # 4. 总是更新持仓区域的数值（保持实时性）
        update_position_values()
        
        # 5. 每10秒推进到下一个交易时间点
        chart_update_counter += 1
        if chart_update_counter >= chart_update_interval:
            chart_update_counter = 0
            
            # 更新当前时间点的PnL值
            state.update_current_pnl(current_pnl)
            
            # 模拟决策生成 (只在允许的时间段生成)
            current_time = state.get_current_time_slot()
            is_decision_allowed = state.is_decision_time()
            
            if is_decision_allowed and random.random() < 0.7:  # 70% 概率生成决策（更频繁）
                decision_types = ["BUY", "SELL", "HOLD"]
                symbols = ["BTC", "ETH"]
                reasons = [
                    "Technical breakout detected",
                    "Support level reached",
                    "Resistance approaching", 
                    "Volume spike observed",
                    "RSI oversold condition",
                    "Moving average convergence",
                    "Risk management signal",
                    "Momentum shift detected"
                ]
                
                decision_type = random.choice(decision_types)
                symbol = random.choice(symbols)
                reason = random.choice(reasons)
                confidence = random.randint(65, 95)
                
                state.add_decision(decision_type, symbol, reason, confidence)
                
                # 通知决策生成
                ui.notify(f'🎯 Decision: {decision_type} {symbol} at {current_time}', type='positive')
            
            # 推进到下一个时间点
            state.advance_time()
            
            # 更新图表数据（转换为ECharts可识别的格式）
            chart_data = []
            for i, value in enumerate(state.pnl_data):
                if value is not None:
                    chart_data.append(value)
                else:
                    chart_data.append(None)  # ECharts识别的空值
            
            pnl_chart.options['series'][0]['data'] = chart_data
            
            # 更新决策标记点（智能布局避免重叠）
            mark_points = []
            if state.decisions:
                # 按时间分组决策
                decisions_by_time = {}
                for decision in state.decisions:
                    if state.pnl_data[decision['time_index']] is not None:
                        timestamp = decision['timestamp']
                        if timestamp not in decisions_by_time:
                            decisions_by_time[timestamp] = []
                        decisions_by_time[timestamp].append(decision)
                
                # 为每个时间点的决策分配位置
                for timestamp, decisions in decisions_by_time.items():
                    for idx, decision in enumerate(decisions):
                        icon = "📈" if decision['type'] == 'BUY' else "📉" if decision['type'] == 'SELL' else "⏸️"
                        
                        # 基础Y坐标
                        base_y = decision['pnl']
                        
                        # 智能位置分配 - 完全避免重叠
                        if len(decisions) == 1:
                            # 单个决策，居中显示
                            final_y = base_y
                            label_position = 'top'
                            distance = 20
                        else:
                            # 多个决策，水平和垂直分散布局
                            y_spacing = 100  # 增大垂直间距
                            x_offset_pixels = 30  # 水平偏移像素
                            
                            # 垂直交错分布
                            if idx % 2 == 0:
                                # 偶数索引：上方显示
                                offset = -(idx // 2 + 1) * y_spacing
                                label_position = 'top'
                                distance = 25 + (idx // 2) * 5
                            else:
                                # 奇数索引：下方显示
                                offset = (idx // 2 + 1) * y_spacing
                                label_position = 'bottom'
                                distance = 25 + (idx // 2) * 5
                            
                            final_y = base_y + offset
                            
                            # 水平偏移避免拥挤
                            horizontal_offset = (idx - len(decisions) / 2) * x_offset_pixels
                            
                        mark_points.append({
                            'name': f"{icon}",
                            'coord': [timestamp, final_y],
                            'value': f"{timestamp}_{idx}",  # 唯一标识
                            'itemStyle': {
                                'color': '#66bb6a' if decision['type'] == 'BUY' else '#ef5350' if decision['type'] == 'SELL' else '#ffa726',
                                'borderColor': '#fff',
                                'borderWidth': 2,
                                'shadowColor': 'rgba(0,0,0,0.4)',
                                'shadowBlur': 6
                            },
                            'symbolSize': 12,  # 更小减少视觉冲突
                            'label': {
                                'show': True,
                                'position': label_position if len(decisions) == 1 else [f'{50 + (idx - len(decisions) / 2) * 20}%', 
                                         f'{distance}px' if label_position == 'top' else f'{-distance}px'],
                                'distance': distance if len(decisions) == 1 else 0,
                                'formatter': f"{decision['type']}\\n${decision['pnl']:.0f}",  # 简化显示内容
                                'backgroundColor': 'rgba(0,0,0,0.9)',
                                'borderColor': '#66bb6a' if decision['type'] == 'BUY' else '#ef5350' if decision['type'] == 'SELL' else '#ffa726',
                                'borderWidth': 1,
                                'borderRadius': 4,
                                'padding': [4, 7],
                                'color': '#fff',
                                'fontSize': 8,
                                'fontWeight': 'bold',
                                'lineHeight': 10
                            }
                        })
            
            pnl_chart.options['series'][0]['markPoint']['data'] = mark_points
            
            # 传递决策数据到前端
            ui.run_javascript(f"window.chartDecisions = {state.decisions};")
            
            # 根据 PnL 正负改变线条颜色
            line_color = '#66bb6a' if current_pnl >= 0 else '#ef5350'
            pnl_chart.options['series'][0]['itemStyle']['color'] = line_color
            pnl_chart.update()
            
            # 显示特殊时间点的通知
            if current_time == '11:00':
                ui.notify('📊 Trade Reference Line - Trading Started', type='positive')
            elif current_time == '13:30':
                ui.notify('🎯 TP Reference Line - Take Profit Period Started', type='positive')
            elif current_time in ['10:55', '13:25']:
                phase = 'Morning Trade' if current_time == '10:55' else 'TP Phase'
                ui.notify(f'🌊 Market Warming Up - {phase} Approaching', type='info')
            elif current_time in ['11:30', '15:00']:
                session = 'Morning' if current_time == '11:30' else 'Afternoon'
                ui.notify(f'📈 {session} Session Completed', type='info')

    # 启动 1s 定时器
    ui.timer(1.0, update_ticker)

    # ==========================================
    # 4. 模拟持仓低频更新
    # ==========================================
    async def simulate_position_updates():
        while True:
            await asyncio.sleep(6) # 模拟每 6 秒持仓变化（更频繁）
            # 随机修改一个子订单的 entry 或 size
            state.positions['Strategy_A']['sub_orders'][0]['size'] = random.uniform(0.1, 1.0)
            # 移除 ui.notify，避免在后台任务中调用 UI 函数
            # ui.notify('Positions Updated from Backend', type='info')
            # 数值更新会在下一次 1s tick 中被 update_position_values() 捕获
            # 如果持仓结构发生变化（新增/删除策略或订单），则需要调用 render_positions()
            
    # 在后台运行持仓模拟
    ui.timer(0.1, lambda: asyncio.create_task(simulate_position_updates()), once=True)

def main():
    """Main entry point for the application"""
    # 页面已经通过 @ui.page('/') 装饰器在模块导入时注册
    # 这里只需要启动服务器
    ui.run(
        title='NiceGUI Trading Dashboard',
        dark=True,
        reload=False,
        show=True
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
