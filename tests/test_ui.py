import requests
import random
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
            "price_queue": [6000.0] * 240,
            "decisions": [
                {
                    "dec_id": 999,
                    "direction": "LONG",
                    "planned_vol": 10,
                    "traded_vol": 10,
                    "open_time": "2026-01-08T09:35:00",
                    "open_price":6000.0,
                    "realized_pnl": 150.25,
                    "unrealized_pnl":10.0,
                    "status": "NORMAL"
                }
            ],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 160.25,
                    "total_currency": 40000.0,
                    "realized_pnl": 150.25,
                    "realized_currency": 40000.0,
                    "unrealized_pnl":10.0,
                    "unrealized_currency":2000.0,
                    "net_exposure": 10
                },
                "strategy_level": {
                    "total_pnl": 200.0,
                    "total_currency": 40000.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            } 
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "global_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "global_finace": {
            "account_level": {
                "total_pnl": 150.25,
                "total_currency": 30050.0,
                "realized_pnl": 0.0,
                "realized_currency": 40000.0,
                "unrealized_pnl":10.0,
                "unrealized_currency":2000.0,
                "net_exposure": 10
            },
            "strategy_level": {
                "total_pnl": 200.0,
                "total_currency": 40000.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 5
            }
        }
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
    # expect(page.get_by_text('IC')).to_be_visible()
    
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
            "price_queue": [6000.0] * 240,
            "decisions": [],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": -500.0,
                    "total_currency": -100000.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "global_finace": {
            "account_level": {
                "total_pnl": -500.0,
                "total_currency": -100000.0,
                "realized_pnl": 0.0,
                "realized_currency": 400000.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 5
            },
            "strategy_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            }
        }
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
    # state.trading_timeaxis 长度约为 240 分钟
    price_points = [6000.0 + i * 0.5 for i in range(240)]

    payload = {
        "timestamp": "2026-01-08T15:00:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": price_points,
            "decisions": [],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "global_finace": {
            "account_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            },
            "strategy_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            }
        }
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
            "open_price":6000.0,
            "realized_pnl": 150.25,
            "unrealized_pnl":10.0,
            # "pnl": 10.5 * (1 if i % 3 == 0 else -1),            
            "status": "NORMAL"
        })

    payload = {
        "timestamp": "2026-01-08T10:05:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": [6000.0] * 240,
            "decisions": decisions,
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 500.0,
                    "total_currency": 100000.0,
                    "realized_pnl": 500.0,
                    "realized_currency": 100000.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "global_finace": {
            "account_level": {
                "total_pnl": 500.0,
                "total_currency": 100000.0,
                "realized_pnl": 500.0,
                "realized_currency": 100000.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            },
            "strategy_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            }
        }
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
            "open_price":6000.0,
            "realized_pnl": 150.25,
            "unrealized_pnl":10.0,
            # "pnl": -50.0 if is_abnormal else 10.0,
            "status": status
        })

    payload = {
        "timestamp": "2026-01-08T11:15:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": [6000.0] * 240,
            "decisions": decisions,
            "abnormal_decs": abnormal_ids,
            "market_finace": {
                "account_level": {
                    "total_pnl": -200.0,
                    "total_currency": -40000.0,
                    "realized_pnl": -200.0,
                    "realized_currency": -40000.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": -30
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "global_finace": {
            "account_level": {
                "total_pnl": -200.0,
                "total_currency": -40000.0,
                "realized_pnl": -200.0,
                "realized_currency": -40000.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": -30
            },
            "strategy_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            }
        }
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

def test_short_price_queue(page: Page, dashboard_url: str):
    # 测试 price_queue 较短的情况 (只有 30 个点)
    # 对应的决策时间必须在 09:30 - 09:59 之间 (映射到 timeaxis 的索引 0-29)
    price_points = [6000.0 + i for i in range(30)]
    
    decisions = [
        {
            "dec_id": 3001,
            "direction": "LONG",
            "planned_vol": 5,
            "traded_vol": 5,
            "open_time": "2026-01-08T09:30:00", # index 0
            "open_price":6000.0,
            "realized_pnl": 150.25,
            "unrealized_pnl":10.0,
            # "pnl": 10.0,
            "status": "NORMAL"
        },
        {
            "dec_id": 3002,
            "direction": "SHORT",
            "planned_vol": 5,
            "traded_vol": 5,
            "open_time": "2026-01-08T09:59:00", # index 29
            "open_price":6000.0,
            "realized_pnl": 150.25,
            "unrealized_pnl":10.0,
            # "pnl": -5.0,
            "status": "NORMAL"
        }
    ]

    payload = {
        "timestamp": "2026-01-08T10:00:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": price_points,
            "decisions": decisions,
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 5.0,
                    "total_currency": 1000.0,
                    "realized_pnl": 5.0,
                    "realized_currency": 1000.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "global_finace": {
            "account_level": {
                "total_pnl": 5.0,
                "total_currency": 1000.0,
                "realized_pnl": 5.0,
                "realized_currency": 1000.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            },
            "strategy_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            }
        }
    }
    
    requests.post(f"{dashboard_url}/api/trade_state", json=payload)
    page.goto(dashboard_url)
    
    # 验证 UI 是否正确渲染了这两个决策块
    page.wait_for_selector("text=#3001", timeout=5000)
    page.wait_for_selector("text=#3002", timeout=5000)
    
    page.screenshot(path=str(SCREENSHOT_DIR / "test_short_price_queue.png"), full_page=True)

def test_chart_marklines(page: Page, dashboard_url: str):
    # 测试图表辅助线 (MarkLines)
    # 哪怕只有 4 个价格点，由于前端补齐了 None，全天的时间轴和 11:00 线也应该可见
    # 为了让 H 线在缩放状态下可见，我们把 H 线设在 6000 附近
    price_points = [6000.0] * 4

    payload = {
        "timestamp": "2026-01-08T10:00:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": price_points,
            "decisions": [],
            "h_lines": [
                {"value": 6010.0, "label": "Resistance", "color": "#ff0000"}, # 红色
                {"value": 5990.0, "label": "Support", "color": "#00ff00"}, # 绿色
                {"value": 6005.0, "label": "Extra H", "color": "#00ffff"} # 青色
            ], # 水平线
            "v_lines": [
                {"value": "09:45", "label": "Open Spike", "color": "#ffff00"}, # 黄色
                {"value": "10:30", "label": "Vol Spike", "color": "#00ff00"} # 绿色
            ], # 垂直线
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "global_finace": {
            "account_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            },
            "strategy_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            }
        }
    }
    
    requests.post(f"{dashboard_url}/api/trade_state", json=payload)
    page.goto(dashboard_url)
    
    # 验证页面是否加载且图表组件存在
    page.wait_for_selector(".nicegui-echart", timeout=5000)
    
    # 关键：等待时间戳更新，确保 UI 已经触发了 refresh_ui_only (timer 默认定时刷新)
    page.wait_for_selector("text=2026-01-08T10:00:00", timeout=5000)
    
    # 辅助线通常在 ECharts 内部渲染，直接通过 text 选择器可能无法捕获 (Canvas 渲染)
    # 我们主要检查页面没有报错且截图正常
    page.screenshot(path=str(SCREENSHOT_DIR / "test_chart_marklines.png"), full_page=True)

def test_tp_decision(page: Page, dashboard_url: str):
    # 测试包含止盈决策的显示逻辑
    payload = {
        "timestamp": "2026-01-08T12:00:00",
        "ic_market": {
            "symbol": "IC",
            "multipler": 200,
            "price_queue": [6000.0] * 125,
            "decisions": [
                {
                    "dec_id": 3001,
                    "direction": "LONG",
                    "planned_vol": 10, #计划手数
                    "traded_vol": 10, #成交手数
                    "open_time": "2026-01-08T11:00:00", #开仓时间
                    "tp_time": "2026-01-08T13:00:00", #止盈时间
                    "open_price":6000.0,
                    "realized_pnl": 200.0,
                    "unrealized_pnl":0.0,
                    "status": "NORMAL"
                },
                {
                    "dec_id": 3002,
                    "direction": "SHORT",
                    "planned_vol": 5,
                    "traded_vol": 5,
                    "open_time": "2026-01-08T11:10:00",
                    "tp_time": None,
                    "open_price":6000.0,
                    "realized_pnl": 0.0,
                    "unrealized_pnl":-50.0,
                    "status": "NORMAL"
                }
            ],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 200.0,
                    "total_currency": 40000.0,
                    "realized_pnl": 200.0,
                    "realized_currency": 40000.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "im_market": {
            "symbol": "IM",
            "multipler": 200,
            "price_queue": [],
            "decisions": [],
            "abnormal_decs": [],
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
        },
        "global_finace": {
            "account_level": {
                "total_pnl": 200.0,
                "total_currency": 40000.0,
                "realized_pnl": 200.0,
                "realized_currency": 40000.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            },
            "strategy_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            }
        }
    }
    
    requests.post(f"{dashboard_url}/api/trade_state", json=payload)
    page.goto(dashboard_url)
    
    # 等待 TP 决策块渲染
    page.wait_for_selector("text=#3002", timeout=5000)

    page.screenshot(path=str(SCREENSHOT_DIR / "test_tp_decision.png"), full_page=True)

def test_demo_page(page: Page,dashboard_url: str):
    
    ic_price_points = [8010 + 10*i for i in range(201)]

    im_price_points = []

    payload = {
       "timestamp": "2026-01-08T11:20:00",  
       "ic_market":{
            "symbol":"IC", #市场名
            "multipler":200, #价值倍数
            "price_queue":ic_price_points, #价格队列
            "decisions":[
                {
                    "dec_id":1, #决策ID
                    "direction":"LONG", #方向
                    "planned_vol":1, #计划手数
                    "traded_vol":1, #成交手数
                    "open_time": "2026-01-08T09:40:00",  #开仓时间
                    "tp_time": "2026-01-08T10:40:00", #止盈时间
                    "open_price":6000.0,
                    "realized_pnl": 600.0,
                    "unrealized_pnl":0.0,
                    "status":"NORMAL"   #状态
                },
                {
                    "dec_id":2, #决策ID
                    "direction":"SHORT", #方向
                    "planned_vol":2, #计划手数
                    "traded_vol":2, #成交手数
                    "open_time": "2026-01-08T09:50:00", #开仓时间
                    "tp_time": "2026-01-08T10:50:00", #止盈时间
                    "open_price":6000.0,
                    "realized_pnl": -1200.0,
                    "unrealized_pnl":0.0,
                    "status":"NORMAL"  #状态
                }
            ],
            "h_lines": [
                {"value": 8310.0, "label": "Break", "color": "#ff0000"}, # 红色
                {"value": 9560.0, "label": "Alert", "color": "#00ff00"}, # 绿色
            ], # 水平线
            "abnormal_decs":[], #异常决策列表
            "market_finace": {
                "account_level": {
                    "total_pnl": -600.0,
                    "total_currency": -120000.0,
                    "realized_pnl": -600.0,
                    "realized_currency": -120000.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": -1
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
       },
       "im_market":{
            "symbol":"IM", #市场名
            "multipler":200, #价值倍数
            "price_queue":im_price_points, #价格队列
            "decisions":[], #决策列表
            "abnormal_decs":[], #异常决策列表
            "market_finace": {
                "account_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                },
                "strategy_level": {
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl":0.0,
                    "unrealized_currency":0.0,
                    "net_exposure": 0
                }
            }
       },
       "global_finace": {
            "account_level": {
                "total_pnl": -600.0,
                "total_currency": -120000.0,
                "realized_pnl": -600.0,
                "realized_currency": -120000.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": -1
            },
            "strategy_level": {
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": 0
            }
        }
    }

    resp = requests.post(f"{dashboard_url}/api/trade_state", json=payload) #注入数据
    assert resp.status_code == 200 #确保请求成功

    page.goto(dashboard_url) #打开页面

    page.wait_for_selector("text=#1", timeout=5000) #等待UI渲染数据
    page.wait_for_selector("text=#2", timeout=5000) #等待UI渲染数据

    page.screenshot(path=(SCREENSHOT_DIR / "test_demo_page.png"), full_page=True)  #保存截图  

