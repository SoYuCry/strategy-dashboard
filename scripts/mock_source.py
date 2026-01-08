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
                    {"value": mdata["base_price"], "label": "Base", "color": "#666"},
                    {"value": mdata["base_price"] + 50, "label": "R1", "color": "#f44"},
                    {"value": mdata["base_price"] - 50, "label": "S1", "color": "#4f4"},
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

if __name__ == "__main__":
    run_mock()
