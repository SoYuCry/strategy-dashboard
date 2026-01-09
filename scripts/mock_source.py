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

minutes_of_day = generate_trading_minutes()

def run_mock():
    print(f"Starting mock source feeding to {API_URL}...")
    all_minutes = generate_trading_minutes()
    
    # 状态追踪
    markets = {
        "ic": {"symbol": "IC", "prices": [], "decisions": [], "abnormal": [], "price_base": 6000.0},
        "im": {"symbol": "IM", "prices": [], "decisions": [], "abnormal": [], "price_base": 7000.0}
    }
    
    dec_id_counter = 5000

    for hhmm in all_minutes:
        # 模拟当前 ISO 时间戳
        current_ts = f"2026-01-08T{hhmm}:00"
        
        payload = {
            "timestamp": current_ts,
            "global_pnl": 0.0,
            "global_currency": 0.0,
            "global_exposure": 0.0
        }

        for mkey, mdata in markets.items():
            # 1. 模拟价格逐渐增多
            last_price = mdata["prices"][-1] if mdata["prices"] else mdata["price_base"]
            new_price = last_price + random.uniform(-5, 5)
            mdata["prices"].append(float(new_price))
            
            # 2. 逐渐多加决策 (约 8% 概率)
            if random.random() < 0.08:
                dec_id_counter += 1
                is_abnormal = random.random() < 0.1  # 10% 概率为异常
                
                direction = random.choice(["LONG", "SHORT"])
                vol = random.randint(1, 10)
                
                decision = {
                    "dec_id": dec_id_counter,
                    "direction": direction,
                    "planned_vol": vol,
                    "traded_vol": vol if not is_abnormal else random.randint(0, vol-1),
                    "open_time": current_ts,
                    "pnl": round(random.uniform(-100, 200), 2),
                    "status": "NORMAL" if not is_abnormal else "ABNORMAL"
                }
                mdata["decisions"].append(decision)
                
                if is_abnormal:
                    mdata["abnormal"].append(dec_id_counter)

            # 3. 计算该市场汇总指标
            total_pnl = sum(d["pnl"] for d in mdata["decisions"])
            total_exposure = sum(d["traded_vol"] * (1 if d["direction"] == "LONG" else -1) for d in mdata["decisions"])
            
            payload[f"{mkey}_market"] = {
                "symbol": mdata["symbol"].upper(),
                "multipler": 200,
                "price_queue": mdata["prices"],
                "decisions": mdata["decisions"],
                "abnormal_decs": mdata["abnormal"],
                "h_lines": [
                    {"value": mdata["price_base"], "label": "Base", "color": "#666"},
                    {"value": mdata["price_base"] + 50, "label": "R1", "color": "#f44"},
                    {"value": mdata["price_base"] - 50, "label": "S1", "color": "#4f4"},
                ],
                "v_lines": [
                    {"value": "10:30", "label": "Vol Spike", "color": "#fa0"}
                ],
                "total_pnl": round(total_pnl, 2),
                "total_currency": round(total_pnl * 200, 2),
                "net_exposure": total_exposure
            }
            
            payload["global_pnl"] += total_pnl
            payload["global_currency"] += total_pnl * 200
            payload["global_exposure"] += total_exposure

        # 保留精度并调用接口
        payload["global_pnl"] = round(payload["global_pnl"], 2)
        payload["global_currency"] = round(payload["global_currency"], 2)

        try:
            resp = requests.post(API_URL, json=payload, timeout=1)
            status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
            print(f"[{hhmm}] Update sent ({status}). Prices: {len(markets['ic']['prices'])}, Decs: {len(markets['ic']['decisions'])}")
        except Exception as e:
            print(f"[{hhmm}] Connection failed: {e}")

        time.sleep(REFRESH_INTERVAL)

def mock_real_day_quick_start():
    global minutes_of_day
    # 配置项
    trade_prob = 0.5  # 每分钟的开单概率
    abnormal_prob = 0.1  # 交易单异常的概率
    price_change_volt = 3.0  # 每分钟价格变动幅度
    trade_start_time = "11:00"  # 起始开单时间，会快进到该时刻
    trade_stop_time = "13:10"  # 结束开单时间
    tp_duration = 60  # tp间隔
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
            "global_pnl": 0.0,
            "global_currency": 0.0,
            "global_exposure": 0.0
        }
        for mkey, mdata in market_trace.items():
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
                    "status": "NORMAL" if not is_abnormal else "ABNORMAL"
                }
                mdata["decisions"].append(decision)
                if is_abnormal:
                    mdata["abnormal"].append(mdata["dec_id_cnt"])
                want_tp_idx = i + tp_duration
                mdata["tp_targets"][want_tp_idx] = mdata["dec_id_cnt"]  # 记录该订单的tp时间，方便查询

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
            total_pnl = sum(d["pnl"] for d in mdata["decisions"])
            # tp单敞口归零
            total_exposure = sum((d["traded_vol"] * (1 if d["direction"] == "LONG" else -1)) if d["tp_time"] is None else 0 for d in mdata["decisions"])
            payload[f"{mkey}_market"] = {
                "symbol": mdata["symbol"].upper(),
                "multipler": 200,
                "price_queue": mdata["prices"],
                "decisions": mdata["decisions"],
                "abnormal_decs": mdata["abnormal"],
                "h_lines": [
                    {"value": mdata["price_base"], "label": "Base", "color": "#666"},
                    {"value": mdata["price_base"] + 50, "label": "R1", "color": "#f44"},
                    {"value": mdata["price_base"] - 50, "label": "S1", "color": "#4f4"},
                ],
                "v_lines": [
                    {"value": "10:30", "label": "Vol Spike", "color": "#fa0"}
                ],
                "total_pnl": round(total_pnl, 2),
                "total_currency": round(total_pnl * 200, 2),
                "net_exposure": total_exposure
            }

            payload["global_pnl"] += total_pnl
            payload["global_currency"] += total_pnl * 200
            payload["global_exposure"] += total_exposure

        payload["global_pnl"] = round(payload["global_pnl"], 2)
        payload["global_currency"] = round(payload["global_currency"], 2)

        # ---- 发送 payload ----
        try:
            resp = requests.post(API_URL, json=payload, timeout=1)
            status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
            print(f"[{hhmm}] Update sent ({status}). IC-Prices: {len(market_trace['ic']['prices'])}, IC-Decs: {len(market_trace['ic']['decisions'])}, IM-Prices: {len(market_trace['im']['prices'])}, IM-Decs: {len(market_trace['im']['decisions'])}")
        except Exception as e:
            print(f"[{hhmm}] Connection failed: {e}")

        time.sleep(REFRESH_INTERVAL)



if __name__ == "__main__":
    # run_mock()
    mock_real_day_quick_start()
