import requests
import random
from datetime import datetime, timedelta
from pathlib import Path
from playwright.sync_api import Page, expect

# 定义截图目录 (相对于测试文件)
SCREENSHOT_DIR = Path(__file__).parent / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

def test_dashboard_rendering(page: Page, dashboard_url: str):
    # 每个 case 独立的 payload
    payload = {
        "timestamp": "2026-01-08T10:00:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": [
                {"ts_idx": 0, "price": 6000.0},
                {"ts_idx": 5, "price": 6010.0}
            ],
            "decisions": [
                {
                    "dec_id": 999,
                    "direction": "LONG",
                    "planned_vol": 10,
                    "traded_vol": 10,
                    "open_time": "2026-01-08T09:35:00",
                    "pnl": 150.25,
                    "unrealized_pnl": 10.0,
                    "status": "NORMAL"
                }
            ],
            "abnormal_decs": [],
            "total_pnl": 150.25,
            "total_currency": 30050.0,
            "unrealized_pnl": 10.0,
            "unrealized_currency": 2000.0,
            "net_exposure": 10
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "total_pnl": 0.0,
            "total_currency": 0.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "global_pnl": 150.25,
        "global_currency": 30050.0,
        "global_unrealized_pnl": 10.0,
        "global_unrealized_currency": 2000.0,
        "global_exposure": 10
    }
    
    # 1. 准备数据：通过 API Post 注入数据
    resp = requests.post(f"{dashboard_url}/api/trade_state", json=payload)
    assert resp.status_code == 200
    
    # 2. 打开页面
    page.goto(dashboard_url)
    
    # 3. 等待 UI 渲染数据 (main.py 的 timer 是 2s，这里配合 playwright 的等待)
    # 等待包含具体 PnL 数值的元素出现
    page.wait_for_selector("text=+150.25", timeout=5000)
    
    # 4. 检查 HUD (全局指标)
    expect(page.get_by_text('+150.25').first).to_be_visible()
    expect(page.get_by_text('10 lots').first).to_be_visible()
    expect(page.get_by_text('2026-01-08T10:00:00')).to_be_visible()
    
    # 5. 检查 Strategy Cards
    expect(page.get_by_text('IC Market')).to_be_visible()
    
    # 6. 检查决策块 (Decision Blocks)
    expect(page.get_by_text('#999')).to_be_visible()
    expect(page.get_by_text('09:35')).to_be_visible()
    
    # 7. 保存图片
    page.screenshot(path=str(SCREENSHOT_DIR / "test_dashboard_full_view.png"), full_page=True)
    
    # 8. 检查特定的 CSS 样式
    # LONG 应该是红色 (dec-long)
    element = page.locator("div.decision-block:has-text('#999')")
    classes = element.get_attribute("class")
    assert "dec-long" in classes

def test_pnl_color_logic(page: Page, dashboard_url: str):
    # 测试 PnL 为负数时的颜色逻辑
    payload = {
        "timestamp": "2026-01-08T10:00:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "total_pnl": -500.0,
            "total_currency": -100000.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "total_pnl": 0.0,
            "total_currency": 0.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "global_pnl": -500.0,
        "global_currency": -100000.0,
        "global_unrealized_pnl": 0.0,
        "global_unrealized_currency": 0.0,
        "global_exposure": 0
    }
    
    requests.post(f"{dashboard_url}/api/trade_state", json=payload)
    
    page.goto(dashboard_url)
    # 等待负数 PnL 渲染
    page.wait_for_selector("text=-500.00", timeout=5000)
    
    # 检查负数显示 (使用 first 避免 strict mode 冲突)
    expect(page.get_by_text('-500.00').first).to_be_visible()
    
    # 验证样式类
    pnl_element = page.get_by_text('-500.00').first
    classes = pnl_element.get_attribute("class")
    assert "pnl-neg" in classes or "text-green-400" in classes
    
    # 截图对比负数样式
    page.screenshot(path=str(SCREENSHOT_DIR / "test_negative_pnl.png"))

def test_long_price_queue(page: Page, dashboard_url: str):
    # 测试 price_queue 很长的情况（模拟全天数据）
    # state.trading_timeaxis 长度约为 240+ 分钟
    price_points = []
    for i in range(240):
        price_points.append({"ts_idx": i, "price": 6000.0 + i * 0.5})

    payload = {
        "timestamp": "2026-01-08T15:00:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": price_points,
            "decisions": [],
            "abnormal_decs": [],
            "total_pnl": 0.0,
            "total_currency": 0.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "total_pnl": 0.0,
            "total_currency": 0.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "global_pnl": 0.0,
        "global_currency": 0.0,
        "global_unrealized_pnl": 0.0,
        "global_unrealized_currency": 0.0,
        "global_exposure": 0
    }
    
    requests.post(f"{dashboard_url}/api/trade_state", json=payload)
    page.goto(dashboard_url)
    
    # 等待图表或时间戳稳定
    page.wait_for_selector("text=2026-01-08T15:00:00", timeout=5000)
    
    # 验证图表容器是否可见 (ECharts 在 NiceGUI 中通常在 ui.echart 组件生成的 div 中)
    # 尝试使用更通用的选择器，或者直接检查 echart 对象
    expect(page.locator(".nicegui-echart").first).to_be_visible()
    
    page.screenshot(path=str(SCREENSHOT_DIR / "test_long_price_queue.png"), full_page=True)

def test_long_decisions(page: Page, dashboard_url: str):
    # 测试 decisions 很多的情况（验证响应式网格布局）
    decisions = []
    base_date = "2026-01-08"
    
    for i in range(50):
        # 随机选择交易时间段：09:30-11:30 或 13:00-15:00
        if random.random() > 0.5:
            hour = random.randint(9, 10)
            minute = random.randint(30, 59) if hour == 9 else random.randint(0, 59)
        else:
            hour = random.randint(13, 14)
            minute = random.randint(0, 59)
            
        open_time = f"{base_date}T{hour:02d}:{minute:02d}:00"
        
        decisions.append({
            "dec_id": 1000 + i,
            "direction": "LONG" if i % 2 == 0 else "SHORT",
            "planned_vol": 1,
            "traded_vol": 1,
            "open_time": open_time,
            "pnl": 10.5 * (1 if i % 3 == 0 else -1),
            "status": "NORMAL"
        })

    payload = {
        "timestamp": "2026-01-08T10:05:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": [],
            "decisions": decisions,
            "abnormal_decs": [],
            "total_pnl": 500.0,
            "total_currency": 100000.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "total_pnl": 0.0,
            "total_currency": 0.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "global_pnl": 500.0,
        "global_currency": 100000.0,
        "global_unrealized_pnl": 0.0,
        "global_unrealized_currency": 0.0,
        "global_exposure": 0
    }
    
    requests.post(f"{dashboard_url}/api/trade_state", json=payload)
    page.goto(dashboard_url)
    
    # 等待其中一个 ID 出现
    page.wait_for_selector("text=#1049", timeout=5000)
    
    # 验证是否出现了大量决策块
    count = page.locator(".decision-block").count()
    assert count >= 50
    
    page.screenshot(path=str(SCREENSHOT_DIR / "test_long_decisions.png"), full_page=True)

def test_abnormal_decisions(page: Page, dashboard_url: str):
    # 测试异常决策（验证异常表格渲染）
    decisions = []
    abnormal_ids = []
    for i in range(10):
        dec_id = 2000 + i
        is_abnormal = i < 5  # 前 5 个设置为异常
        
        status = "ABNORMAL" if is_abnormal else "NORMAL"
        if is_abnormal:
            abnormal_ids.append(dec_id)
            
        decisions.append({
            "dec_id": dec_id,
            "direction": "SHORT",
            "planned_vol": 5,
            "traded_vol": 2 if is_abnormal else 5,
            "open_time": "2026-01-08T11:00:00",
            "pnl": -50.0 if is_abnormal else 10.0,
            "status": status
        })

    payload = {
        "timestamp": "2026-01-08T11:15:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": [],
            "decisions": decisions,
            "abnormal_decs": abnormal_ids,
            "total_pnl": -200.0,
            "total_currency": -40000.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": -30
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "total_pnl": 0.0,
            "total_currency": 0.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "global_pnl": -200.0,
        "global_currency": -40000.0,
        "global_unrealized_pnl": 0.0,
        "global_unrealized_currency": 0.0,
        "global_exposure": -30
    }
    
    requests.post(f"{dashboard_url}/api/trade_state", json=payload)
    page.goto(dashboard_url)
    
    # 1. 验证决策块本身显示为异常样式 (dec-abnormal 类)
    # 等待页面渲染完成
    page.wait_for_selector("text=ABNORMAL Decisions", timeout=5000)
    
    # 检查第一个异常决策块
    abnormal_block = page.locator("div.decision-block.dec-abnormal").first
    expect(abnormal_block).to_be_visible()
    
    # 2. 验证下方的 ABNORMAL Decisions 表格是否可见并包含正确条数
    # 表格行数应该等于异常决策数 (5)
    rows = page.locator("div.q-table__container tr").count()
    # 注意：q-table 有一个 header row，所以应该是 5 + 1 = 6
    assert rows >= 6
    
    # 验证表格内包含具体的 dec_id
    expect(page.get_by_text('2000').first).to_be_visible()
    expect(page.get_by_text('2004').first).to_be_visible()
    
    page.screenshot(path=str(SCREENSHOT_DIR / "test_abnormal_decisions.png"), full_page=True)

def test_tp_decision(page: Page, dashboard_url: str):
    # 测试包含止盈决策的显示逻辑
    payload = {
        "timestamp": "2026-01-08T12:00:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": [],
            "decisions": [
                {
                    "dec_id": 3001,
                    "direction": "LONG",
                    "planned_vol": 10,
                    "traded_vol": 10,
                    "open_time": "2026-01-08T11:00:00",
                    "tp_time": "2026-01-08T13:00:00",
                    "pnl": 200.0,
                    "unrealized_pnl": 0.0,
                    "status": "NORMAL"
                },
                {
                    "dec_id": 3002,
                    "direction": "SHORT",
                    "planned_vol": 5,
                    "traded_vol": 5,
                    "open_time": "2026-01-08T11:10:00",
                    "tp_time": None,
                    "pnl": -50.0,
                    "unrealized_pnl": -50.0,
                    "status": "NORMAL"
                }
            ],
            "abnormal_decs": [],
            "total_pnl": 200.0,
            "total_currency": 40000.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "total_pnl": 0.0,
            "total_currency": 0.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": 0
        },
        "global_pnl": 200.0,
        "global_currency": 40000.0,
        "global_unrealized_pnl": 0.0,
        "global_unrealized_currency": 0.0,
        "global_exposure": 0
    }
    
    requests.post(f"{dashboard_url}/api/trade_state", json=payload)
    page.goto(dashboard_url)
    
    # 等待 TP 决策块渲染
    page.wait_for_selector("text=#3002", timeout=5000)

    page.screenshot(path=str(SCREENSHOT_DIR / "test_tp_decision.png"), full_page=True)
