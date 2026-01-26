import time
import random
import requests
from datetime import datetime, timedelta

# 配置
API_URL = "http://localhost:8085/api/trade_state"
REFRESH_INTERVAL = 0.5  # 模拟每 0.5 秒更新一次“分钟”数据

def generate_trading_minutes():
    """生成 240 分钟的交易时间轴字符串列表"""
    sessions = [("09:30", "11:30"), ("13:00", "15:00")]
    minutes = []
    for s, e in sessions:
        start_dt = datetime.strptime(s, "%H:%M")
        end_dt = datetime.strptime(e, "%H:%M")
        curr = start_dt
        while curr < end_dt:
            minutes.append(curr.strftime("%H:%M"))
            curr += timedelta(minutes=1)
    return minutes

def mock_display_price_queue(enable_decs: bool = False):
    # 显示价格趋势表，可选同时显示一些交易单，仅关注UI表现，不在意数据合理性
    # ---- 可配置项 ----
    price_change_volt = 3.0  # 每分钟价格变动幅度
    base_prices = {"ic": 6000.0, "im": 7000.0}
    # ------------------
    minutes_of_day = generate_trading_minutes()
    print(f"Starting mock source feeding to {API_URL} with only price queue (decs enabled: {enable_decs})...")
    
    market_trace = {
        "ic": {"symbol": "IC", "prices": [], "decisions": [], "price_base": base_prices["ic"]},
        "im": {"symbol": "IM", "prices": [], "decisions": [], "price_base": base_prices["im"]}
    }

    for hhmm in minutes_of_day:
        current_ts = f"2026-01-08T{hhmm}:00"
        payload = {
            "timestamp": current_ts,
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
        for mkey, mdata in market_trace.items():
            # ---- 模拟价格变动 ----
            last_price = mdata["prices"][-1] if mdata["prices"] else mdata["price_base"]
            new_price = last_price + random.uniform(-price_change_volt, price_change_volt)
            mdata["prices"].append(float(new_price))

            # ---- 可选开单，每10min添加一单 ----
            if enable_decs and int(hhmm[-1:]) == 0:
                dec = {
                    "dec_id": len(mdata["decisions"]),
                    "direction": random.choice(["LONG", "SHORT"]),
                    "planned_vol": random.randint(1, 10),
                    "traded_vol": random.randint(1, 10),
                    "open_price": new_price,
                    "open_time": current_ts,
                    "tp_time": None,
                    "pnl": 0.0,
                    "unrealized_pnl": 0.0,
                    "status": "NORMAL"
                }
                mdata["decisions"].append(dec)

            payload[f"{mkey}_market"] = {
                "symbol": mdata["symbol"].upper(),
                "multiplier": 200,
                "price_queue": mdata["prices"],
                "decisions": mdata["decisions"],
                "abnormal_decs": [],
                "h_lines": [],
                "v_lines": [],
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
            }

        # ---- 发送 payload ----
        try:
            resp = requests.post(API_URL, json=payload, timeout=1)
            status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
            print(f"[{hhmm}] Update sent ({status}). IC-Prices: {len(market_trace['ic']['prices'])}, IC-Decs: {len(market_trace['ic']['decisions'])}, IM-Prices: {len(market_trace['im']['prices'])}, IM-Decs: {len(market_trace['im']['decisions'])}")
        except Exception as e:
            print(f"[{hhmm}] Connection failed: {e}")

        time.sleep(REFRESH_INTERVAL)

def mock_display_decision_cards(abnormal_prob: float = 0.5, tp_prob: float = 0.5):
    # 显示交易单卡片列表，仅关注UI表现，不在意数据合理性
    print(f"Starting mock source feeding to {API_URL} with only decision cards (abnormal_prob: {abnormal_prob}, tp_prob: {tp_prob})...")
    fixed_price = {"ic": 6050.0, "im": 7050.0}
    minutes_of_day = generate_trading_minutes()
    market_trace = {
        "ic": {"symbol": "IC", "prices": [], "decisions": [], "abnormal": []},
        "im": {"symbol": "IM", "prices": [], "decisions": [], "abnormal": []}
    }
    for hhmm in minutes_of_day:
        current_ts = f"2026-01-08T{hhmm}:00"
        payload = {
            "timestamp": current_ts,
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
        for mkey, mdata in market_trace.items():
            # ---- 固定价格 ----
            mdata["prices"].append(float(fixed_price[mkey]))

            # ---- 模拟每5min开单 ----
            if int(hhmm[-1:]) % 5 == 0:
                dec = {
                    "dec_id": len(mdata["decisions"]),
                    "direction": random.choice(["LONG", "SHORT"]),
                    "planned_vol": random.randint(1, 10),
                    "traded_vol": random.randint(1, 10),
                    "open_price": float(fixed_price[mkey]),
                    "open_time": current_ts,
                    "tp_time": current_ts if random.random() < tp_prob else None,
                    "pnl": round(random.uniform(-100, 100), 2),
                    "unrealized_pnl": round(random.uniform(-50, 50), 2),
                    "status": "ABNORMAL" if random.random() < abnormal_prob else "NORMAL"
                }
                mdata["decisions"].append(dec)
                if dec["status"] == "ABNORMAL":
                    mdata["abnormal"].append(dec["dec_id"])

            payload[f"{mkey}_market"] = {
                "symbol": mdata["symbol"].upper(),
                "multiplier": 200,
                "price_queue": mdata["prices"],
                "decisions": mdata["decisions"],
                "abnormal_decs": mdata["abnormal"],
                "h_lines": [],
                "v_lines": [],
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
            }

        # ---- 发送 payload ----
        try:
            resp = requests.post(API_URL, json=payload, timeout=1)
            status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
            print(f"[{hhmm}] Update sent ({status}). IC-Prices: {len(market_trace['ic']['prices'])}, IC-Decs: {len(market_trace['ic']['decisions'])}, IM-Prices: {len(market_trace['im']['prices'])}, IM-Decs: {len(market_trace['im']['decisions'])}")
        except Exception as e:
            print(f"[{hhmm}] Connection failed: {e}")

        time.sleep(REFRESH_INTERVAL)

def mock_display_banner():
    # 显示横幅信息，包括market & global级，仅关注UI表现，不在意数据合理性
    print(f"Starting mock source feeding to {API_URL} with only banner info...")
    minutes_of_day = generate_trading_minutes()
    for hhmm in minutes_of_day:
        current_ts = f"2026-01-08T{hhmm}:00"
        # market pnl/exposure随机，global为两者之和
        ic_pnl = round(random.uniform(-500, 500), 2)
        im_pnl = round(random.uniform(-1000, 1000), 2)
        payload = {
            "timestamp": current_ts,
            "ic_market": {
                "symbol": "IC",
                "multiplier": 200,
                "market_finace": {
                    "account_level": {
                        "total_pnl": ic_pnl,
                        "total_currency": ic_pnl * 200,
                        "realized_pnl": 0.0,
                        "realized_currency": 0.0,
                        "unrealized_pnl":0.0,
                        "unrealized_currency":0.0,
                        "net_exposure": random.randint(-30, 30)
                    },
                    "strategy_level": {
                        "total_pnl": ic_pnl,
                        "total_currency": ic_pnl * 200,
                        "realized_pnl": 0.0,
                        "realized_currency": 0.0,
                        "unrealized_pnl":0.0,
                        "unrealized_currency":0.0,
                        "net_exposure": random.randint(-30, 30)
                    }
                },
                "decisions": [],
            },
            "im_market": {
                "symbol": "IM",
                "multiplier": 200,
                "market_finace": {
                    "account_level": {
                        "total_pnl": im_pnl,
                        "total_currency": im_pnl * 200,
                        "realized_pnl": 0.0,
                        "realized_currency": 0.0,
                        "unrealized_pnl":0.0,
                        "unrealized_currency":0.0,
                        "net_exposure": random.randint(-30, 30)
                    },
                    "strategy_level": {
                        "total_pnl": im_pnl,
                        "total_currency": im_pnl * 200,
                        "realized_pnl": 0.0,
                        "realized_currency": 0.0,
                        "unrealized_pnl":0.0,
                        "unrealized_currency":0.0,
                        "net_exposure": random.randint(-30, 30)
                    }
                }
            }
        }
        payload["global_finace"] = {
            "account_level": {
                "total_pnl":round(payload["ic_market"]["market_finace"]["account_level"]["total_pnl"] + payload["im_market"]["market_finace"]["account_level"]["total_pnl"], 2),
                "total_currency": round(payload["ic_market"]["market_finace"]["account_level"]["total_currency"] + payload["im_market"]["market_finace"]["account_level"]["total_currency"], 2),
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": payload["ic_market"]["market_finace"]["account_level"]["net_exposure"] + payload["im_market"]["market_finace"]["account_level"]["net_exposure"]
            },
            "strategy_level": {
                "total_pnl": round(payload["ic_market"]["market_finace"]["strategy_level"]["total_pnl"] + payload["im_market"]["market_finace"]["strategy_level"]["total_pnl"], 2),
                "total_currency": round(payload["ic_market"]["market_finace"]["strategy_level"]["total_currency"] + payload["im_market"]["market_finace"]["strategy_level"]["total_currency"], 2),
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl":0.0,
                "unrealized_currency":0.0,
                "net_exposure": payload["ic_market"]["market_finace"]["strategy_level"]["net_exposure"] + payload["im_market"]["market_finace"]["strategy_level"]["net_exposure"]
            }
        }

        # ---- 发送 payload ----
        try:
            resp = requests.post(API_URL, json=payload, timeout=1)
            status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
            print(f"[{hhmm}] Update sent ({status})")
        except Exception as e:
            print(f"[{hhmm}] Connection failed: {e}")

        time.sleep(REFRESH_INTERVAL)

def mock_display_auxilary_lines():
    # 显示辅助线，仅关注UI表现，不在意数据合理性
    pass

def mock_real_day_quick_start():
    # ---- 可配置项 ----
    ic_trade_prob = 0.6  # IC每分钟的开单概率
    im_trade_prob = 0.9  # IM的开单概率
    abnormal_prob = 0.1  # 交易单异常的概率
    price_change_volt = 5.0  # 每分钟价格变动上限
    trade_start_time = "11:00"  # 起始开单时间，会快进到该时刻
    trade_stop_time = "13:10"  # 结束开单时间
    tp_duration = 60  # tp间隔
    # ----------------------
    print(f"Starting mock source feeding to {API_URL} with real day quick start...")
    # 每日时刻表
    minutes_of_day = generate_trading_minutes()
    # 当日状态追踪器
    market_trace = {
        "ic": {"symbol": "IC", "prices": [], "decisions": [], "abnormal": [], "dec_id_cnt": -1, "tp_targets": {}, "price_base": 6000.0},
        "im": {"symbol": "IM", "prices": [], "decisions": [], "abnormal": [], "dec_id_cnt": -1, "tp_targets": {}, "price_base": 7000.0}
    }

    def mock_quick_start_to(time_str):
        # 快进到指定时刻（不包含该时刻），生成价格队列，不产生交易单
        time_idx = minutes_of_day.index(time_str)
        for _ in range(time_idx):
            for mdata in market_trace.values():
                last_price = mdata["prices"][-1] if mdata["prices"] else mdata["price_base"]
                new_price = last_price + random.uniform(-price_change_volt, price_change_volt)
                mdata["prices"].append(float(new_price))

    # 快进到开始交易时间
    mock_quick_start_to(trade_start_time)
    # 继续运行，模拟生成价格和交易单
    trade_stop_idx = minutes_of_day.index(trade_stop_time)
    for i in range(minutes_of_day.index(trade_start_time), len(minutes_of_day)):
        hhmm = minutes_of_day[i]
        current_ts = f"2026-01-08T{hhmm}:00"
        payload = {
            "timestamp": current_ts,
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
        for mkey, mdata in market_trace.items():
            # ---- 依据IC/IM选择开单概率 ----
            if mkey == "ic":
                trade_prob = ic_trade_prob
            elif mkey == "im":
                trade_prob = im_trade_prob
            # ---- 模拟价格变动 ----
            last_price = mdata["prices"][-1] if mdata["prices"] else mdata["price_base"]
            new_price = last_price + random.uniform(-price_change_volt, price_change_volt)
            mdata["prices"].append(float(new_price))
            # ---- 模拟开单 ----
            if i < trade_stop_idx and random.random() < trade_prob:
                mdata["dec_id_cnt"] += 1
                is_abnormal = random.random() < abnormal_prob
                direction = random.choice(["LONG", "SHORT"])
                vol = random.randint(1, 10)
                decision = {
                    "dec_id": mdata["dec_id_cnt"],
                    "direction": direction,
                    "planned_vol": vol,
                    "traded_vol": vol if not is_abnormal else random.randint(0, vol-1),
                    "open_price": new_price,
                    "open_time": current_ts,
                    "tp_time": None,
                    "pnl": 0,
                    "unrealized_pnl": 0.0,
                    "status": "NORMAL" if not is_abnormal else "ABNORMAL"
                }
                mdata["decisions"].append(decision)
                if is_abnormal:
                    mdata["abnormal"].append(mdata["dec_id_cnt"])
                want_tp_idx = i + tp_duration
                mdata["tp_targets"][want_tp_idx] = mdata["dec_id_cnt"]  # 记录该订单的tp时间{tp_time_idx: dec_id}，方便查询

            # ---- 处理tp和计算pnl，目前不区分订单是否normal ----
            # 检查当前时刻是否有订单需要tp，计算tp单pnl （tp后就锁定了，不会再更新）
            if i in mdata["tp_targets"]:
                tp_dec_id = mdata["tp_targets"][i]
                for dec in mdata["decisions"]:
                    if dec["dec_id"] == tp_dec_id:
                        dec["tp_time"] = current_ts
                        price_diff = new_price - dec["open_price"] if dec["direction"] == "LONG" else dec["open_price"] - new_price
                        dec["pnl"] = round(price_diff * dec["traded_vol"], 2)
                        dec["unrealized_pnl"] = 0.0  # 止盈后无unrealized pnl
                        break
                del mdata["tp_targets"][i]  # 移除已处理的tp目标
            # 根据当前价格更新所有未tp单的pnl
            for dec in mdata["decisions"]:
                if dec["tp_time"] is None:  # 未tp的单子
                    price_diff = new_price - dec["open_price"] if dec["direction"] == "LONG" else dec["open_price"] - new_price
                    dec["unrealized_pnl"] = round(price_diff * dec["traded_vol"], 2)
                    dec["pnl"] = dec["unrealized_pnl"]

            # ---- 计算汇总指标 ----
            # total_pnl = sum(d["pnl"] for d in mdata["decisions"])

            realized_pnl = sum(d["pnl"] for d in mdata["decisions"] if d["tp_time"] is not None)
            unrealized_pnl = sum(d["unrealized_pnl"] for d in mdata["decisions"] if d["tp_time"] is None)
            total_pnl = realized_pnl + unrealized_pnl
            net_exposure = sum(
                (
                    d["traded_vol"] * (1 if d["direction"] == "LONG" else -1)
                )
                for d in mdata["decisions"] if d["tp_time"] is None
            )

            # 构造 market_finace 结构
            market_finace = {
                "account_level": {
                    "total_pnl": round(total_pnl, 2),
                    "total_currency": round(total_pnl * 200, 2),
                    "realized_pnl": round(realized_pnl, 2),
                    "realized_currency": round(realized_pnl * 200, 2),
                    "unrealized_pnl": round(unrealized_pnl, 2),
                    "unrealized_currency": round(unrealized_pnl * 200, 2),
                    "net_exposure": net_exposure
                },
                "strategy_level": {
                    "total_pnl": round(total_pnl, 2),
                    "total_currency": round(total_pnl * 200, 2),
                    "realized_pnl": round(realized_pnl, 2),
                    "realized_currency": round(realized_pnl * 200, 2),
                    "unrealized_pnl": round(unrealized_pnl, 2),
                    "unrealized_currency": round(unrealized_pnl * 200, 2),
                    "net_exposure": net_exposure
                }
            }

            # total_exposure = sum(
            #     (
            #         (d["traded_vol"] * (1 if d["direction"] == "LONG" else -1))
            #         if d["tp_time"] is None
            #         else 0  # tp单敞口归零
            #     )
            #     for d in mdata["decisions"]
            # )
            if hhmm >= "11:10":
                h_lines = [
                    {"value": mdata["price_base"], "label": "Base", "color": "#666"},
                    {"value": mdata["price_base"] + 50, "label": "R1", "color": "#f44"},
                    {"value": mdata["price_base"] - 50, "label": "S1", "color": "#4f4"},
                    {"value": 6005.0, "label": "Break Even", "color": "#ff0000"}, # 红色
                    {"value": 5995.0, "label": "Alert", "color": "#00ff00"}, # 绿色
                ]
            else:
                h_lines = [{"value": mdata["price_base"], "label": "Base", "color": "#666"},
                    {"value": mdata["price_base"] + 50, "label": "R1", "color": "#f44"},
                    {"value": mdata["price_base"] - 50, "label": "S1", "color": "#4f4"},
                ]
            payload[f"{mkey}_market"] = {
                "symbol": mdata["symbol"].upper(),
                "multiplier": 200,
                "price_queue": mdata["prices"],
                "decisions": mdata["decisions"],
                "abnormal_decs": mdata["abnormal"],
                "h_lines": h_lines,
                "v_lines": [
                    {"value": "10:30", "label": "Vol Spike", "color": "#fa0"}
                ],
                "market_finace": market_finace
            }

            for level in ["account_level", "strategy_level"]:
                for field in payload["global_finace"][level]:
                    payload["global_finace"][level][field] += market_finace[level][field]

        for level in ["account_level", "strategy_level"]:
            for field in ["total_pnl", "total_currency", "realized_pnl", "realized_currency", "unrealized_pnl", "unrealized_currency"]:
                payload["global_finace"][level][field] = round(payload["global_finace"][level][field], 2)

        # ---- 发送 payload ----
        try:
            resp = requests.post(API_URL, json=payload, timeout=1)
            status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
            print(f"[{hhmm}] Update sent ({status}). IC-Prices: {len(market_trace['ic']['prices'])}, IC-Decs: {len(market_trace['ic']['decisions'])}, IM-Prices: {len(market_trace['im']['prices'])}, IM-Decs: {len(market_trace['im']['decisions'])}")
        except Exception as e:
            print(f"[{hhmm}] Connection failed: {e}")

        time.sleep(REFRESH_INTERVAL)


if __name__ == "__main__":
    # mock_display_price_queue(enable_decs=True)
    # mock_display_decision_cards(abnormal_prob=0.5, tp_prob=0.5)
    mock_display_banner()
    # mock_display_auxilary_lines()  # TODO
    # mock_real_day_quick_start()
