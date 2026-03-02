import psycopg
from psycopg.rows import dict_row, DictRow
import time
from loguru import logger
from decimal import Decimal

import time
import random
import requests
from datetime import datetime, timedelta, time as dt_time


# 配置
API_URL = "http://localhost:8085/api/trade_state"
REFRESH_INTERVAL = 0.5  # 模拟每 0.5 秒更新一次“分钟”数据

GET_INTERVAL = 5
DB_URL = "postgresql://gts_readonly:GtsReadOnly@192.168.110.34:5432/gts"
logger.add("MOCK_payload.log", rotation="5 MB")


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
    print(
        f"Starting mock source feeding to {API_URL} with only price queue (decs enabled: {enable_decs})..."
    )

    market_trace = {
        "ic": {
            "symbol": "IC",
            "prices": [],
            "decisions": [],
            "price_base": base_prices["ic"],
        },
        "im": {
            "symbol": "IM",
            "prices": [],
            "decisions": [],
            "price_base": base_prices["im"],
        },
    }

    for hhmm in minutes_of_day:
        current_ts = f"2026-01-08T{hhmm}:00"
        payload = {
            "timestamp": current_ts,
            "global_finance": {
                "account_pnl": 0.0,
                "account_currency": 0.0,
                "account_net_exposure": 0,
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl": 0.0,
                "unrealized_currency": 0.0,
                "net_exposure": 0,
            },
        }
        for mkey, mdata in market_trace.items():
            # ---- 模拟价格变动 ----
            last_price = mdata["prices"][-1] if mdata["prices"] else mdata["price_base"]
            new_price = last_price + random.uniform(
                -price_change_volt, price_change_volt
            )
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
                    "dec_status": "NORMAL",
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
                "market_finance": {
                    "account_pnl": 0.0,
                    "account_currency": 0.0,
                    "account_net_exposure": 0,
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl": 0.0,
                    "unrealized_currency": 0.0,
                    "net_exposure": 0,
                },
            }

        # ---- 发送 payload ----
        try:
            resp = requests.post(API_URL, json=payload, timeout=1)
            status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
            print(
                f"[{hhmm}] Update sent ({status}). IC-Prices: {len(market_trace['ic']['prices'])}, IC-Decs: {len(market_trace['ic']['decisions'])}, IM-Prices: {len(market_trace['im']['prices'])}, IM-Decs: {len(market_trace['im']['decisions'])}"
            )
        except Exception as e:
            print(f"[{hhmm}] Connection failed: {e}")

        time.sleep(REFRESH_INTERVAL)


def mock_display_decision_cards(abnormal_prob: float = 0.5, tp_prob: float = 0.5):
    # 显示交易单卡片列表，仅关注UI表现，不在意数据合理性
    print(
        f"Starting mock source feeding to {API_URL} with only decision cards (abnormal_prob: {abnormal_prob}, tp_prob: {tp_prob})..."
    )
    fixed_price = {"ic": 6050.0, "im": 7050.0}
    minutes_of_day = generate_trading_minutes()
    market_trace = {
        "ic": {"symbol": "IC", "prices": [], "decisions": [], "abnormal": []},
        "im": {"symbol": "IM", "prices": [], "decisions": [], "abnormal": []},
    }
    for hhmm in minutes_of_day:
        current_ts = f"2026-01-08T{hhmm}:00"
        payload = {
            "timestamp": current_ts,
            "global_finance": {
                "account_pnl": 0.0,
                "account_currency": 0.0,
                "account_net_exposure": 0,
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl": 0.0,
                "unrealized_currency": 0.0,
                "net_exposure": 0,
            },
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
                    "dec_status": "ABNORMAL"
                    if random.random() < abnormal_prob
                    else "NORMAL",
                }
                mdata["decisions"].append(dec)
                if dec["dec_status"] == "ABNORMAL":
                    mdata["abnormal"].append(dec["dec_id"])

            payload[f"{mkey}_market"] = {
                "symbol": mdata["symbol"].upper(),
                "multiplier": 200,
                "price_queue": mdata["prices"],
                "decisions": mdata["decisions"],
                "abnormal_decs": mdata["abnormal"],
                "h_lines": [],
                "v_lines": [],
                "market_finance": {
                    "account_pnl": 0.0,
                    "account_currency": 0.0,
                    "account_net_exposure": 0,
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl": 0.0,
                    "unrealized_currency": 0.0,
                    "net_exposure": 0,
                },
            }

        # ---- 发送 payload ----
        try:
            resp = requests.post(API_URL, json=payload, timeout=1)
            status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
            print(
                f"[{hhmm}] Update sent ({status}). IC-Prices: {len(market_trace['ic']['prices'])}, IC-Decs: {len(market_trace['ic']['decisions'])}, IM-Prices: {len(market_trace['im']['prices'])}, IM-Decs: {len(market_trace['im']['decisions'])}"
            )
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
                "market_finance": {
                    "account_pnl": ic_pnl,
                    "account_currency": ic_pnl * 200,
                    "account_net_exposure": random.randint(-30, 30),
                    "total_pnl": ic_pnl,
                    "total_currency": ic_pnl * 200,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl": 0.0,
                    "unrealized_currency": 0.0,
                    "net_exposure": random.randint(-30, 30),
                },
                "decisions": [],
            },
            "im_market": {
                "symbol": "IM",
                "multiplier": 200,
                "market_finance": {
                    "account_pnl": im_pnl,
                    "account_currency": im_pnl * 200,
                    "account_net_exposure": random.randint(-30, 30),
                    "total_pnl": im_pnl,
                    "total_currency": im_pnl * 200,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl": 0.0,
                    "unrealized_currency": 0.0,
                    "net_exposure": random.randint(-30, 30),
                },
            },
        }
        payload["global_finance"] = {
            "account_pnl": round(
                payload["ic_market"]["market_finance"]["account_pnl"]
                + payload["im_market"]["market_finance"]["account_pnl"],
                2,
            ),
            "account_currency": round(
                payload["ic_market"]["market_finance"]["account_currency"]
                + payload["im_market"]["market_finance"]["account_currency"],
                2,
            ),
            "account_net_exposure": payload["ic_market"]["market_finance"][
                "account_net_exposure"
            ]
            + payload["im_market"]["market_finance"]["account_net_exposure"],
            "total_pnl": round(
                payload["ic_market"]["market_finance"]["account_pnl"]
                + payload["im_market"]["market_finance"]["account_pnl"],
                2,
            ),
            "total_currency": round(
                payload["ic_market"]["market_finance"]["account_currency"]
                + payload["im_market"]["market_finance"]["account_currency"],
                2,
            ),
            "realized_pnl": 0.0,
            "realized_currency": 0.0,
            "unrealized_pnl": 0.0,
            "unrealized_currency": 0.0,
            "net_exposure": payload["ic_market"]["market_finance"][
                "account_net_exposure"
            ]
            + payload["im_market"]["market_finance"]["account_net_exposure"],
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
        "ic": {
            "symbol": "IC",
            "prices": [],
            "decisions": [],
            "abnormal": [],
            "dec_id_cnt": -1,
            "tp_targets": {},
            "price_base": 6000.0,
        },
        "im": {
            "symbol": "IM",
            "prices": [],
            "decisions": [],
            "abnormal": [],
            "dec_id_cnt": -1,
            "tp_targets": {},
            "price_base": 7000.0,
        },
    }

    def mock_quick_start_to(time_str):
        # 快进到指定时刻（不包含该时刻），生成价格队列，不产生交易单
        time_idx = minutes_of_day.index(time_str)
        for _ in range(time_idx):
            for mdata in market_trace.values():
                last_price = (
                    mdata["prices"][-1] if mdata["prices"] else mdata["price_base"]
                )
                new_price = last_price + random.uniform(
                    -price_change_volt, price_change_volt
                )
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
            "global_finance": {
                "account_pnl": 0.0,
                "account_currency": 0.0,
                "account_net_exposure": 0,
                "total_pnl": 0.0,
                "total_currency": 0.0,
                "realized_pnl": 0.0,
                "realized_currency": 0.0,
                "unrealized_pnl": 0.0,
                "unrealized_currency": 0.0,
                "net_exposure": 0,
            },
        }
        for mkey, mdata in market_trace.items():
            # ---- 依据IC/IM选择开单概率 ----
            if mkey == "ic":
                trade_prob = ic_trade_prob
            elif mkey == "im":
                trade_prob = im_trade_prob
            # ---- 模拟价格变动 ----
            last_price = mdata["prices"][-1] if mdata["prices"] else mdata["price_base"]
            new_price = last_price + random.uniform(
                -price_change_volt, price_change_volt
            )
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
                    "traded_vol": vol
                    if not is_abnormal
                    else random.randint(0, vol - 1),
                    "open_price": new_price,
                    "open_time": current_ts,
                    "tp_time": None,
                    "pnl": 0,
                    "unrealized_pnl": 0.0,
                    "dec_status": "NORMAL" if not is_abnormal else "ABNORMAL",
                }
                mdata["decisions"].append(decision)
                if is_abnormal:
                    mdata["abnormal"].append(mdata["dec_id_cnt"])
                want_tp_idx = i + tp_duration
                mdata["tp_targets"][want_tp_idx] = mdata[
                    "dec_id_cnt"
                ]  # 记录该订单的tp时间{tp_time_idx: dec_id}，方便查询

            # ---- 处理tp和计算pnl，目前不区分订单是否normal ----
            # 检查当前时刻是否有订单需要tp，计算tp单pnl （tp后就锁定了，不会再更新）
            if i in mdata["tp_targets"]:
                tp_dec_id = mdata["tp_targets"][i]
                for dec in mdata["decisions"]:
                    if dec["dec_id"] == tp_dec_id:
                        dec["tp_time"] = current_ts
                        price_diff = (
                            new_price - dec["open_price"]
                            if dec["direction"] == "LONG"
                            else dec["open_price"] - new_price
                        )
                        dec["pnl"] = round(price_diff * dec["traded_vol"], 2)
                        dec["unrealized_pnl"] = 0.0  # 止盈后无unrealized pnl
                        break
                del mdata["tp_targets"][i]  # 移除已处理的tp目标
            # 根据当前价格更新所有未tp单的pnl
            for dec in mdata["decisions"]:
                if dec["tp_time"] is None:  # 未tp的单子
                    price_diff = (
                        new_price - dec["open_price"]
                        if dec["direction"] == "LONG"
                        else dec["open_price"] - new_price
                    )
                    dec["unrealized_pnl"] = round(price_diff * dec["traded_vol"], 2)
                    dec["pnl"] = dec["unrealized_pnl"]

            # ---- 计算汇总指标 ----
            # total_pnl = sum(d["pnl"] for d in mdata["decisions"])

            realized_pnl = sum(
                d["pnl"] for d in mdata["decisions"] if d["tp_time"] is not None
            )
            unrealized_pnl = sum(
                d["unrealized_pnl"] for d in mdata["decisions"] if d["tp_time"] is None
            )
            total_pnl = realized_pnl + unrealized_pnl
            net_exposure = sum(
                (d["traded_vol"] * (1 if d["direction"] == "LONG" else -1))
                for d in mdata["decisions"]
                if d["tp_time"] is None
            )

            # 构造 market_finance 结构
            market_finance = {
                "account_pnl": round(total_pnl, 2),
                "account_currency": round(total_pnl * 200, 2),
                "account_net_exposure": net_exposure,
                "total_pnl": round(total_pnl, 2),
                "total_currency": round(total_pnl * 200, 2),
                "realized_pnl": round(realized_pnl, 2),
                "realized_currency": round(realized_pnl * 200, 2),
                "unrealized_pnl": round(unrealized_pnl, 2),
                "unrealized_currency": round(unrealized_pnl * 200, 2),
                "net_exposure": net_exposure,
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
                    {
                        "value": 6005.0,
                        "label": "Break Even",
                        "color": "#ff0000",
                    },  # 红色
                    {"value": 5995.0, "label": "Alert", "color": "#00ff00"},  # 绿色
                ]
            else:
                h_lines = [
                    {"value": mdata["price_base"], "label": "Base", "color": "#666"},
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
                "v_lines": [{"value": "10:30", "label": "Vol Spike", "color": "#fa0"}],
                "market_finance": market_finance,
            }

            for field in payload["global_finance"]:
                payload["global_finance"][field] += market_finance[field]

        for field in [
            "account_pnl",
            "account_currency",
            "account_net_exposure",
            "total_pnl",
            "total_currency",
            "realized_pnl",
            "realized_currency",
            "unrealized_pnl",
            "unrealized_currency",
        ]:
            payload["global_finance"][field] = round(
                payload["global_finance"][field], 2
            )

        # ---- 发送 payload ----
        try:
            resp = requests.post(API_URL, json=payload, timeout=1)
            status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
            print(
                f"[{hhmm}] Update sent ({status}). IC-Prices: {len(market_trace['ic']['prices'])}, IC-Decs: {len(market_trace['ic']['decisions'])}, IM-Prices: {len(market_trace['im']['prices'])}, IM-Decs: {len(market_trace['im']['decisions'])}"
            )
        except Exception as e:
            print(f"[{hhmm}] Connection failed: {e}")

        time.sleep(REFRESH_INTERVAL)


def mock_query_db_payload():
    multiplier = 200

    def get_minute_index(dt):
        """计算给定时间在交易时间序列中的索引位置"""
        t = dt.time()
        if dt_time(9, 30) <= t < dt_time(11, 30):
            delta = datetime.combine(dt.date(), t) - datetime.combine(
                dt.date(), dt_time(9, 30)
            )
            return int(delta.total_seconds() // 60)
        elif dt_time(13, 0) <= t < dt_time(15, 0):
            delta = datetime.combine(dt.date(), t) - datetime.combine(
                dt.date(), dt_time(13, 0)
            )
            return 120 + int(delta.total_seconds() // 60)
        return None

    for conn_attempt in range(1, 4):
        conn = None
        try:
            query_start_time = time.perf_counter()
            conn = psycopg.connect(DB_URL, row_factory=dict_row, connect_timeout=10)

            for data_attempt in range(1, 4):
                with conn.cursor() as cur:
                    sql = """
                        WITH hourly_data AS (
                            SELECT 
                                account_id,
                                -- 1. 时间处理
                                DATE_TRUNC('minute', created_at AT TIME ZONE 'Asia/Shanghai') AS minute_time,
                                last_price,
                                even_price,
                                net_position,
                                total_pnl,
                                total_currency,
                                created_at,
                                
                                -- 【这里修改】直接解析 json。
                                -- 既然前一天数据都一样，每行解析出来的值是相同的。
                                -- 后续 DISTINCT ON 选出的那一行自然会带有这个值。
                                (market_data->0->>'PreSettlementPrice')::NUMERIC AS pre_settlement
                            FROM 
                                account_data
                            WHERE 
                                -- 3. 日期粗筛
                                created_at AT TIME ZONE 'Asia/Shanghai' >= DATE_TRUNC('day', NOW() AT TIME ZONE 'Asia/Shanghai')
                                AND created_at AT TIME ZONE 'Asia/Shanghai' < DATE_TRUNC('day', NOW() AT TIME ZONE 'Asia/Shanghai') + INTERVAL '1 day'
                        )
                        SELECT DISTINCT ON (account_id, minute_time)
                            account_id,
                            minute_time,
                            last_price,
                            even_price,
                            net_position,
                            total_pnl,
                            total_currency,
                            
                            -- 输出该字段
                            pre_settlement,
                            
                            created_at,
                            NOW() as now
                        FROM 
                            hourly_data
                        WHERE 
                            -- 4. 时间段精筛
                            (minute_time::time >= '09:30:00' AND minute_time::time < '11:30:00')
                            OR
                            (minute_time::time >= '13:00:00' AND minute_time::time < '15:00:00')
                        ORDER BY 
                            account_id, 
                            minute_time, 
                            created_at DESC; -- 这里的 DESC 保证了取到的是该分钟内最新的一条记录
                    """
                    cur.execute(sql)
                    rows = cur.fetchall()

                    if not rows:
                        logger.warning(f"数据读取尝试 {data_attempt}/3: 未产生数据")
                        time.sleep(1)
                        continue

                    price_queue = [None] * 240  # 初始化240分钟的价格队列

                    trade_data = {
                        "timestamp": "",
                        "db_timestamp": "",
                        "ic_market": {
                            "symbol": "IC",
                            "multiplier": multiplier,
                            "price_queue": price_queue[:],
                            "cur_price": 0.0,
                            "price_change_pct": -0.03,
                            "h_lines": [],
                            "market_finance": {
                                "account_pnl": 0.0,
                                "account_currency": 0.0,
                                "account_net_exposure": 0,
                            },
                        },
                        "im_market": {
                            "symbol": "IM",
                            "multiplier": multiplier,
                            "price_queue": price_queue[:],
                            "h_lines": [],
                            "cur_price": 0.0,
                            "price_change_pct": -0.03,
                            "market_finance": {
                                "account_pnl": 0.0,
                                "account_currency": 0.0,
                                "account_net_exposure": 0,
                            },
                        },
                        "global_finance": {
                            "account_pnl": 0.0,
                            "account_currency": 0.0,
                            "account_net_exposure": 0,
                        },
                    }

                    timestamp_mm = None
                    timestamp_now = None

                    for row in rows:
                        if row["net_position"] is None:
                            logger.warning(
                                f"检测到 net_position 为 None (尝试 第{data_attempt}次)，准备重读..."
                            )
                            break
                        idx = get_minute_index(row["minute_time"])
                        if idx is None or idx >= 240:
                            continue
                        account_id = row["account_id"]
                        local_time = row["created_at"] + timedelta(hours=8)
                        trade_data["db_timestamp"] = local_time.strftime(
                            "%Y-%m-%dT%H:%M"
                        )
                        timestamp_mm = local_time.strftime("%Y-%m-%dT%H:%M:%S")

                        now_time = row["now"] + timedelta(hours=8)
                        timestamp_now = now_time.strftime("%Y-%m-%dT%H:%M:%S")

                        price = float(row["last_price"]) if row["last_price"] else 0.0
                        even = float(row["even_price"]) if row["even_price"] else 0.0
                        pnl = float(row["total_pnl"]) if row["total_pnl"] else 0.0
                        currency = (
                            float(row["total_currency"])
                            if row["total_currency"]
                            else 0.0
                        )
                        net = int(row["net_position"])
                        pre_settlement = (
                            float(row["pre_settlement"])
                            if row["pre_settlement"]
                            else 0.0
                        )

                        if "RTYG01" in account_id:
                            target = trade_data["ic_market"]
                        elif "RTYG02" in account_id:
                            target = trade_data["im_market"]
                        else:
                            continue

                        target["price_queue"][idx] = price
                        target["h_lines"] = [
                            {
                                "value": pre_settlement,
                                "label": f"0.00%({pre_settlement})",
                                "color": "#575555",
                            },
                            {"value": even, "label": "even", "color": "#ff0000"},
                            {
                                "value": even,
                                "label": f"stra_even\n{even}",
                                "color": "#00ff66",
                            },
                        ]
                        target["market_finance"] = {
                            "account_pnl": pnl,
                            "account_currency": currency,
                            "account_net_exposure": net,
                            "cur_price": price,
                        }

                    ic_f = trade_data["ic_market"]["market_finance"]
                    im_f = trade_data["im_market"]["market_finance"]
                    trade_data["global_finance"] = {
                        "account_pnl": ic_f["account_pnl"] + im_f["account_pnl"],
                        "account_currency": ic_f["account_currency"]
                        + im_f["account_currency"],
                        "account_net_exposure": ic_f["account_net_exposure"]
                        + im_f["account_net_exposure"],
                    }

                    logger.info(
                        f"成功 | Timestamp: {trade_data['timestamp']} | Global PnL: {trade_data['global_finance']['account_pnl']}"
                    )

                    now = datetime.now()
                    trade_data["timestamp"] = timestamp_now
                    logger.info(
                        f"Db_now: {trade_data['timestamp']} timestamp_db: {timestamp_mm} 本地时间: {now.strftime('%Y-%m-%d %H:%M:%S')} \n| Global PnL: {trade_data['global_finance']['account_pnl']}"
                    )

                    query_duration = time.perf_counter() - query_start_time
                    logger.info(
                        f"SQL 查询执行完毕，耗时: {query_duration:.3f} 秒，返回行数: {len(rows)}"
                    )
                    try:
                        resp = requests.post(API_URL, json=trade_data, timeout=1)
                        status = (
                            "OK"
                            if resp.status_code == 200
                            else f"Err:{resp.status_code}"
                        )
                        print(f"[{timestamp_mm}] Update sent ({status})")
                    except Exception as e:
                        print(f"[{timestamp_mm}] HTTP Post Error: {e}")

                    return True  # 成功完成查询，退出 query_Db

            logger.error("连续3次重读数据均发现 None 或无数据，跳过本轮")
            return False

        except (psycopg.OperationalError, Exception) as e:
            logger.warning(f"网络连接异常 (尝试 {conn_attempt}/3): {e}")
            if conn_attempt < 3:
                time.sleep(2)
            else:
                logger.error("3次网络重连失败")
        finally:
            if conn:
                conn.close()
    return False


def mock_send_payload():
    try:
        payload = {
            "timestamp": "2026-02-04T15:30:00",
            "ic_market": {
                "symbol": "IC",
                "multiplier": 200,
                "price_queue": [
                    8000.0,
                    8050.0,
                    8100.0,
                    8150.0,
                    8200.0,
                    8250.0,
                    8300.0,
                    8350.0,
                    8400.0,
                    8450.0,
                    8500.0,
                    8550.0,
                    8600.0,
                    8650.0,
                    8700.0,
                    8750.0,
                    8800.0,
                    8850.0,
                    8900.0,
                    8950.0,
                    9000.0,
                    9050.0,
                    9100.0,
                    9150.0,
                    9200.0,
                    9250.0,
                    9300.0,
                    9350.0,
                    9400.0,
                    9450.0,
                    9500.0,
                    9550.0,
                    9600.0,
                    9580.0,
                    9560.0,
                ]
                + [None] * (240 - 33),
                "decisions": [
                    {
                        "dec_id": 2001,
                        "direction": "LONG",
                        "planned_vol": 5,
                        "traded_vol": 5,
                        "open_time": "2026-02-04T09:35:00",
                        "tp_time": "2026-02-04T10:00:00",
                        "tp_vol": 5,
                        "open_price": 8100.0,
                        "pnl": 450.0,
                        "unrealized_pnl": 0.0,
                        "tp_status": "FULL_TP",
                        "dec_status": "NORMAL",
                    },
                    {
                        "dec_id": 2002,
                        "direction": "SHORT",
                        "planned_vol": 3,
                        "traded_vol": 3,
                        "open_time": "2026-02-04T10:04:00",
                        "tp_time": None,
                        "tp_vol": 0,
                        "open_price": 9500.0,
                        "pnl": -120.0,
                        "unrealized_pnl": -120.0,
                        "tp_status": "NOT_TP",
                        "dec_status": "NORMAL",
                    },
                ],
                "abnormal_decs": [],
                "h_lines": [
                    {"value": 8310.0, "label": "Break", "color": "#ff0000"},
                    {"value": 9560.0, "label": "Alert", "color": "#00ff00"},
                    {"value": 8800.0, "label": "Support", "color": "#ffff00"},
                ],
                "v_lines": [
                    {"value": "09:45", "label": "Open Spike", "color": "#ff00ff"},
                    {"value": "10:15", "label": "Vol Spike", "color": "#00ffff"},
                ],
                "market_finance": {
                    "account_pnl": 330.0,
                    "account_currency": 66000.0,
                    "account_net_exposure": 3,
                    "total_pnl": 330.0,
                    "total_currency": 66000.0,
                    "realized_pnl": 450.0,
                    "realized_currency": 90000.0,
                    "unrealized_pnl": -120.0,
                    "unrealized_currency": -24000.0,
                    "net_exposure": 3,
                },
            },
            "im_market": {
                "symbol": "IM",
                "multiplier": 200,
                "price_queue": [],
                "decisions": [],
                "abnormal_decs": [],
                "market_finance": {
                    "account_pnl": 0.0,
                    "account_currency": 0.0,
                    "account_net_exposure": 0,
                    "total_pnl": 0.0,
                    "total_currency": 0.0,
                    "realized_pnl": 0.0,
                    "realized_currency": 0.0,
                    "unrealized_pnl": 0.0,
                    "unrealized_currency": 0.0,
                    "net_exposure": 0,
                },
            },
            "global_finance": {
                "account_pnl": 330.0,
                "account_currency": 66000.0,
                "account_net_exposure": 3,
                "total_pnl": 330.0,
                "total_currency": 66000.0,
                "realized_pnl": 450.0,
                "realized_currency": 90000.0,
                "unrealized_pnl": -120.0,
                "unrealized_currency": -24000.0,
                "net_exposure": 3,
            },
        }
        resp = requests.post(API_URL, json=payload, timeout=1)
        status = "OK" if resp.status_code == 200 else f"Err:{resp.status_code}"
        print(f"Payload sent ({status})")
    except Exception as e:
        print(f"Connection failed: {e}")


if __name__ == "__main__":
    # mock_display_price_queue(enable_decs=True)
    # mock_display_decision_cards(abnormal_prob=0.5, tp_prob=0.5)
    # mock_display_banner()
    # mock_display_auxilary_lines()  # TODO
    # mock_real_day_quick_start()

    # mock_send_payload()

    while True:
        mock_query_db_payload()
        time.sleep(GET_INTERVAL)
