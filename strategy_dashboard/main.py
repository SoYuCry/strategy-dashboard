from nicegui import ui, app
from fastapi import Body
from fastapi.responses import JSONResponse
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List
from collections import defaultdict
from loguru import logger


# ==========================================
# 1. Backend state (external feed)
#    - Store EXACTLY the last POSTed trade_state snapshot
# ==========================================
class TradingState:
    def __init__(self):
        self.trading_timeaxis = self.generate_trading_timeaxis()
        self.trade_state: Optional[Dict[str, Any]] = None

    def generate_trading_timeaxis(self) -> List[str]:
        timeaxis: List[str] = []
        for hour in range(9, 12):
            start_min = 30 if hour == 9 else 0
            end_min = 30 if hour == 11 else 60
            for minute in range(start_min, end_min, 1):
                timeaxis.append(f"{hour:02d}:{minute:02d}")
        for hour in range(13, 16):
            end_min = 0 if hour == 15 else 60
            for minute in range(0, end_min, 1):
                timeaxis.append(f"{hour:02d}:{minute:02d}")

        if timeaxis and timeaxis[-1] != "15:00":
            timeaxis.append("15:00")
        return timeaxis

    def time_to_index(self, t: Optional[str]) -> Optional[int]:
        if not t:
            return None
        try:
            return self.trading_timeaxis.index(t)
        except ValueError:
            return None


state = TradingState()
state_lock = asyncio.Lock()


# ==========================================
# 2. Helpers
# ==========================================
def iso_to_hhmm(s: Optional[str]) -> str:
    if not s:
        return ""
    try:
        dt = datetime.fromisoformat(s)
        return dt.strftime("%H:%M")
    except Exception:
        return ""

def build_series_from_price_queue(price_queue: List[Dict[str, Any]], timeaxis: List[str]) -> List[Optional[float]]:
    """
    New payload format:
      price_queue item: {"ts_idx": int, "price": float}

    We fill series by ts_idx directly.
    """
    series: List[Optional[float]] = [None] * len(timeaxis)
    if not price_queue:
        return series

    for item in price_queue:
        idx = item.get("ts_idx")
        px = item.get("price")
        if idx is None or px is None:
            continue
        try:
            idx_i = int(idx)
        except Exception:
            continue
        if 0 <= idx_i < len(series):
            series[idx_i] = float(px)
    return series

def last_price_from_queue(price_queue: List[Dict[str, Any]]) -> float:
    if not price_queue:
        return 0.0
    last = price_queue[-1] or {}
    px = last.get("price")
    return float(px) if px is not None else 0.0
        
def apply_payload_to_state(payload: Dict[str, Any]) -> None:
    state.trade_state = payload


# ==========================================
# 3. API: receive external trade_state (snapshot)
# ==========================================
@app.post("/api/trade_state")
async def post_trade_state(payload: dict = Body(...)):
    async with state_lock:
        apply_payload_to_state(payload)

    ts = payload.get("timestamp")
    gpnl = payload.get("global_pnl")
    gex = payload.get("global_exposure")
    logger.info(f"[API] Received trade_state update: ts={ts} global_pnl={gpnl} global_exposure={gex}")
    logger.debug(payload)
    return JSONResponse(content={"ok": True}, status_code=200)


# ==========================================
# 4. UI
# ==========================================
def make_chart_options(strategy: str):
    return {
        "backgroundColor": "transparent",
        "animation": False,
        "animationDuration": 0,
        "animationDurationUpdate": 0,
        "animationEasing": "linear",
        "animationEasingUpdate": "linear",
        "tooltip": {
            "show": True,
            "trigger": "item",
            "confine": True,
            "hideDelay": 3000,
            "showDelay": 80,
            "transitionDuration": 0.1,
            "backgroundColor": "rgba(45,45,45,0.96)",
            "borderColor": "#777",
            "borderWidth": 1,
            "textStyle": {"color": "#fff", "fontSize": 11},
            ":formatter": """function(params) {
                if (!params || !params.data || !params.data.meta) return '';
                const d = params.data;
                const m = d.meta;

                const xTime = (d.coord && d.coord.length >= 1) ? d.coord[0] : '';
                const isTP = (m.kind === 'TP');
                const kindLabel = isTP ? 'Take Profit' : 'Open';
                const sideIcon = (m.side === 'LONG') ? '📈' : '📉';

                const timeLineLabel = isTP ? 'tp_time' : 'open_time';
                const timeLineValue = xTime;

                const pnl = Number(m.pnl || 0);
                const pnlColor = pnl > 0 ? '#ef5350' : (pnl < 0 ? '#66bb6a' : '#bbb');
                const pnlText = pnl.toFixed(2);

                return `
                <div style="min-width:240px; padding:8px 10px;">
                    <div style="font-weight:700; margin-bottom:6px;">
                    ${sideIcon} ${kindLabel}  |  #${m.dec_id}
                    </div>

                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">Strategy</span><span>${m.strategy}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">direction</span><span>${m.side}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">planned_vol</span><span>${m.planned_vol}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">traded_vol</span><span>${m.traded_vol}</span>
                    </div>

                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">${timeLineLabel}</span><span>${timeLineValue}</span>
                    </div>

                    <div style="display:flex; justify-content:space-between; gap:12px; margin-top:6px;">
                    <span style="color:#bbb;">pnl</span>
                    <span style="color:${pnlColor}; font-weight:700;">
                        ${pnl >= 0 ? '+' : ''}${pnlText}
                    </span>
                    </div>
                </div>`;
            }""",
        },
        "grid": {
            "top": 10,
            "left": "3%",
            "right": "4%",
            "bottom": "10%",
            "containLabel": True,
        },
        "xAxis": {
            "type": "category",
            "data": state.trading_timeaxis,
            "axisLine": {"lineStyle": {"color": "#757575"}},
            "axisLabel": {"rotate": 45, "fontSize": 10, "color": "#999", "interval": "auto"},
            "splitLine": {"show": True, "lineStyle": {"color": "#333", "type": "dashed"}},
        },
        "yAxis": {
            "type": "value",
            "splitLine": {"lineStyle": {"color": "#333"}},
            "axisLine": {"lineStyle": {"color": "#757575"}},
            "scale": True,
        },
        "series": [
            {
                "name": f"{strategy} Price",
                "type": "line",
                "smooth": True,
                "showSymbol": True,
                "symbolSize": 4,
                "connectNulls": True,
                "areaStyle": {"opacity": 0.08},
                "itemStyle": {"color": "#5898d4"},
                "data": [None] * len(state.trading_timeaxis),
                # 恢复旧版：markPoint 默认 label 样式（双保险）
                "markPoint": {
                    "symbolSize": 12,
                    "label": {
                        "show": True,
                        "color": "#fff",
                        "fontSize": 9,
                        "fontWeight": "bold",
                        "backgroundColor": "rgba(0,0,0,0.78)",
                        "borderColor": "#333",
                        "borderWidth": 1,
                        "borderRadius": 4,
                        "padding": [3, 6],
                    },
                    "data": [],
                },
            }
        ],
    }


@ui.page("/")
def dashboard():
    client = ui.context.client
    dm = ui.dark_mode()
    dm.enable() # 默认开启深色模式
    # 移除硬编码的 body 样式，让 dark_mode 自动管理背景
    ui.colors(primary="#5898d4", secondary="#26a69a", accent="#ef5350")

    ui.add_head_html("""
    <style>
    /* 让决策块在不同模式下都有合理的透明度或背景 */
    .decision-block{position:relative;height:56px;border-radius:6px;background:rgba(120,120,120,0.1);border:2px solid #666;padding:4px 8px;overflow:hidden;}
    .decision-block.dec-abnormal{background: rgba(255, 152, 0, 0.18);box-shadow: 0 6px 16px rgba(255, 152, 0, 0.22);}
    /* ...其余样式保持不变... */
    .decision-grid{display:grid;grid-template-columns:repeat(auto-fill, minmax(120px, 1fr));gap:8px;}
    .dec-long{border-color:#ef5350!important;}
    .dec-short{border-color:#66bb6a!important;}
    .db-mono{font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono","Courier New",monospace; white-space: nowrap;}
    .db-id{position:absolute;left:8px;top:4px;font-size:13px;font-weight:900;}
    .db-open{position:absolute;right:8px;top:4px;font-size:11px;opacity: 0.8;}
    .db-vol{position:absolute;left:8px;bottom:4px;font-size:11px;opacity: 0.8;}
    .db-pnl{position:absolute;right:8px;bottom:4px;font-size:14px;font-weight:900;}
    .strategy-hud{display:flex;align-items:flex-end;gap:28px;}
    /* 适配文字颜色 */
    .body--dark .db-id { color: #f2f2f2; }
    .body--light .db-id { color: #333; }
    .body--dark .db-open, .body--dark .db-vol { color: #cfcfcf; }
    .body--light .db-open, .body--light .db-vol { color: #666; }
    
    .hud-box-title{font-size:12px;letter-spacing:1px;opacity: 0.6;}
    .hud-box-value{font-size:28px;line-height:28px;font-weight:900;color:inherit;}
    .pnl-pos{color:#ef5350!important;}
    .pnl-neg{color:#66bb6a!important;}
    .pnl-zero{opacity: 0.8!important;}
    /* ...existing code... */

    .tp-check{
        margin-left:6px;
        font-size:12px;
        font-weight:900;
        color:rgba(255,255,255,0.70);
        line-height:1;
    }
    .db-qtip,.db-qtip .q-tooltip,.db-qtip .q-tooltip__content{
        background:transparent!important;
        padding:0!important;
        margin:0!important;
        border:none!important;
        box-shadow:none!important;
        border-radius:0!important;
        filter:none!important;
    }
    .db-tip{
        min-width:220px;max-width:340px;
        padding:10px 12px;
        border-radius:10px;
        background:rgba(120,120,120);
        border:none;
        box-shadow:0 4px 10px rgba(0,0,0,0.22);
    }
    .db-tip-title{font-size:12px;font-weight:900;color:rgba(255,255,255,0.92);margin-bottom:6px;}
    .db-tip-grid{display:grid;grid-template-columns:auto 1fr;gap:6px 10px;align-items:baseline;}
    .db-tip-k{font-size:11px;letter-spacing:.6px;color:rgba(255,255,255,0.65);white-space:nowrap;}
    .db-tip-v{font-size:12px;color:rgba(255,255,255,0.92);text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
    .body--dark .db-tip-title { color: #5898d4; }
    .body--light .db-tip-title { color: #1976d2; }
    .body--dark .db-tip-v { color: #f2f2f2; }
    .body--light .db-tip-v { color: #333; }
    </style>
    """)

    def pnl_class(v: float) -> str:
        if v > 0:
            return "pnl-pos"
        if v < 0:
            return "pnl-neg"
        return "pnl-zero"

    # --------------------------
    # HUD
    # --------------------------
    with ui.row().classes("w-full items-center q-pa-md shadow-2 body--dark:bg-grey-9 body--light:bg-white body--light:text-grey-9"):
        # Left group: icon + title + pnl + exposure
        with ui.row().classes("items-center gap-6"):
            ui.icon("monitor_heart", size="32px", color="primary")
            ui.label("QUANT OBSERVER").classes("text-h5 text-bold")

            with ui.column().classes("items-end gap-0"):
                ui.label("GLOBAL EXPOSURE").classes("text-caption text-grey")
                lbl_exposure = ui.label("0 lots").classes("text-h6 font-mono")
            
            with ui.column().classes("items-end gap-0"):
                ui.label("GLOBAL PnL").classes("text-caption text-grey")
                lbl_total_pnl = ui.label("0.00").classes("text-h6 text-bold font-mono")
            
            with ui.column().classes("items-end gap-0"):
                ui.label("GLOBAL Currency").classes("text-caption text-grey")
                lbl_total_currency = ui.label("¥0.00").classes("text-h6 text-bold font-mono")

        # Spacer: push right content to far right
        ui.element("div").classes("flex-grow")

        # Right group: dark mode toggle + last update
        with ui.row().classes("items-center gap-4"):
            def toggle_theme():
                dm.toggle()
                for s in ["IC", "IM"]:
                    if s in strategy_ui and "abnormal_table" in strategy_ui[s]:
                        strategy_ui[s]["abnormal_table"].props(f'dark={str(dm.value).lower()}')
                # 触发图表重新绘制以适配背景切换
                ic_chart.update()
                im_chart.update()

            with ui.button(icon='dark_mode', on_click=toggle_theme).props('flat round'):
                ui.tooltip('切换深浅模式')

            with ui.column().classes("items-end gap-0"):
                ui.label("LAST UPDATE").classes("text-caption text-grey")
                lbl_last_update = ui.label("-").classes("text-h6 font-mono")

    # --------------------------
    # Charts
    # --------------------------
    with ui.row().classes("w-full q-mt-md gap-4"):      
        with ui.card().classes("flex flex-col flex-1 min-w-0 body--dark:bg-grey-10 body--light:bg-white no-shadow border body--dark:border-gray-800 body--light:border-grey-3").style("height: 50vh;"):
            ui.label("IC Price").classes("text-caption text-grey q-px-sm q-pt-xs q-mb-none")
            ic_chart = ui.echart(options=make_chart_options("IC")).classes("w-full flex-1")
        
        with ui.card().classes("flex flex-col flex-1 min-w-0 body--dark:bg-grey-10 body--light:bg-white no-shadow border body--dark:border-gray-800 body--light:border-grey-3").style("height: 50vh;"):
            ui.label("IM Price").classes("text-caption text-grey q-px-sm q-pt-xs q-mb-none")
            im_chart = ui.echart(options=make_chart_options("IM")).classes("w-full flex-1")

    # --------------------------
    # Strategy cards + decisions
    # --------------------------
    ui.label("STRATEGY CARDS").classes("text-subtitle2 text-grey q-mb-xs")
    cards_container = ui.row().classes("w-full q-mt-md gap-4")

    strategy_ui = {
        "IC": {"pnl_label": None, "currency_label": None, "exp_label": None, "decisions_container": None, "abnormal_wrapper": None, "abnormal_table": None,},
        "IM": {"pnl_label": None, "currency_label": None, "exp_label": None, "decisions_container": None, "abnormal_wrapper": None, "abnormal_table": None,},
    }
    
    def build_strategy_cards():
        with cards_container:
            for sname in ["IC", "IM"]:
                with ui.card().classes("flex-1 min-w-0 body--dark:bg-grey-9 body--light:bg-white border-l-4 border-l-grey-7 p-0 shadow-sm"):
                    with ui.row().classes("w-full items-center q-pa-md gap-4"):
                        ui.label(f"{sname} Market").classes("text-h5 text-bold")

                        with ui.element("div").classes("strategy-hud"):
                            with ui.element("div").classes("hud-box"):
                                ui.label("EXPOSURE").classes("hud-box-title db-mono")
                                lbl_exp = ui.label("0.0 lots").classes("hud-box-value db-mono")

                            with ui.element("div").classes("hud-box"):
                                ui.label("PnL").classes("hud-box-title db-mono")
                                lbl_spnl = ui.label("+0.00").classes("hud-box-value db-mono")

                            with ui.element("div").classes("hud-box"):
                                ui.label("CURRENCY").classes("hud-box-title db-mono")
                                lbl_cur = ui.label("¥+0.00").classes("hud-box-value db-mono")

                        ui.element("div").classes("flex-grow")

                    # 决策卡片区域
                    decisions_container = ui.element("div").classes("w-full q-pa-sm decision-grid")

                    # ✅ ABNORMAL 表格区域：默认隐藏（只在有 abnormal 时显示）
                    abn_wrapper = ui.element("div").classes("w-full q-pa-md")
                    abn_wrapper.visible = False

                    with abn_wrapper:
                        ui.label("ABNORMAL Decisions").classes("text-subtitle2 text-bold db-mono")

                        # 先给最小列；后续在 rebuild 中用 decision keys 动态重建 columns
                        abnormal_table = ui.table(
                            columns=[
                                {"name": "dec_id", "label": "dec_id", "field": "dec_id", "align": "left", "sortable": True},
                                {"name": "status", "label": "status", "field": "status", "align": "left"},
                            ],
                            rows=[],
                            row_key="dec_id",
                        ).classes("w-full")
                        # 初始同步 dark 属性，后续由 handle_toggle 或 refresh 循环动态控制
                        abnormal_table.props("dense flat bordered wrap-cells dark")

                # ✅ 注册句柄（供刷新逻辑使用）
                strategy_ui[sname]["pnl_label"] = lbl_spnl
                strategy_ui[sname]["exp_label"] = lbl_exp
                strategy_ui[sname]["currency_label"] = lbl_cur
                strategy_ui[sname]["decisions_container"] = decisions_container
                strategy_ui[sname]["abnormal_wrapper"] = abn_wrapper
                strategy_ui[sname]["abnormal_table"] = abnormal_table


    build_strategy_cards()

    def rebuild_strategy_decisions_from_payload(sname: str, payload_market: Dict[str, Any]) -> None:
        """
        FULL REBUILD from payload decisions into decision blocks.

        - Border color: LONG red / SHORT green (dec-long / dec-short)
        - ABNORMAL: orange background (dec-abnormal), keep direction border color
        - PnL text color: profit red / loss green (pnl_class)
        - TP state: ✓ inline after decision id
        - Hover: Quasar tooltip styled like ECharts (dark box + key/value grid)
        - Below cards: ABNORMAL decisions table (only visible if abnormal exists)
        * Use abnormal_infos dec_id to filter decisions
        * Columns = all current decision keys (dynamic)
        """
        def _fmt_ts(ts: Any) -> str:
            if not ts:
                return "-"
            return str(ts).replace("T", " ")

        def _fmt_cell(v: Any) -> Any:
            if v is None:
                return "-"
            if isinstance(v, str):
                return v.replace("T", " ")
            if isinstance(v, float):
                return f"{v:.2f}"
            return v

        ui_ref = strategy_ui[sname]
        container = ui_ref["decisions_container"]
        decisions = payload_market.get("decisions") or []

        container.clear()

        # ---------------------------
        # decision blocks
        # ---------------------------
        with container:
            for d in decisions:
                dec_id = int(d.get("dec_id", 0))
                direction = str(d.get("direction", "")).upper()  # LONG / SHORT
                planned_vol = int(d.get("planned_vol", 0))
                traded_vol = int(d.get("traded_vol", 0))
                open_hhmm = iso_to_hhmm(d.get("open_time"))
                pnl = float(d.get("pnl", 0.0))
                unrealized_pnl = float(d.get("unrealized_pnl", 0.0))

                status = str(d.get("status") or "-").upper()
                is_abnormal = (status == "ABNORMAL")

                tp_time = d.get("tp_time")
                is_tp = tp_time is not None

                side_cls = "dec-long" if direction == "LONG" else "dec-short"
                abn_cls = " dec-abnormal" if is_abnormal else ""

                with ui.element("div").classes(f"decision-block {side_cls}{abn_cls}"):
                    # Custom tooltip (ECharts-like)
                    with ui.tooltip().classes("db-qtip"):
                        with ui.element("div").classes("db-tip db-mono"):
                            ui.label(f"{sname}  #{dec_id}{' ✓' if is_tp else ''}").classes("db-tip-title")
                            with ui.element("div").classes("db-tip-grid"):
                                ui.label("Direction").classes("db-tip-k")
                                ui.label(direction or "-").classes("db-tip-v")

                                ui.label("Status").classes("db-tip-k")
                                ui.label(status).classes("db-tip-v")

                                ui.label("Planned Vol").classes("db-tip-k")
                                ui.label(str(planned_vol)).classes("db-tip-v")

                                ui.label("Traded Vol").classes("db-tip-k")
                                ui.label(str(traded_vol)).classes("db-tip-v")

                                ui.label("Open Time").classes("db-tip-k")
                                ui.label(_fmt_ts(d.get("open_time"))).classes("db-tip-v")

                                ui.label("TP Time").classes("db-tip-k")
                                ui.label(_fmt_ts(tp_time)).classes("db-tip-v")

                                ui.label("PnL").classes("db-tip-k")
                                ui.label(f"{pnl:+.2f}").classes(f"db-tip-v {pnl_class(pnl)}")

                                ui.label("Unrealized").classes("db-tip-k")
                                ui.label(f"{unrealized_pnl:+.2f}").classes(f"db-tip-v {pnl_class(unrealized_pnl)}")

                    # ID + ✓ inline (no overlap)
                    with ui.row().classes("db-id db-mono items-center"):
                        ui.label(f"#{dec_id}")
                        if is_tp:
                            ui.label("✓").classes("tp-check")

                    ui.label(open_hhmm).classes("db-open db-mono")
                    ui.label(f"{planned_vol} lots").classes("db-vol db-mono")
                    ui.label(f"{pnl:+.2f}").classes(f"db-pnl db-mono {pnl_class(pnl)}")

        # ---------------------------
        # abnormal table (only show if abnormal exists)
        # ---------------------------
        wrapper = ui_ref.get("abnormal_wrapper")
        table = ui_ref.get("abnormal_table")

        if wrapper is None or table is None:
            return

        abnormal_ids = set(payload_market.get("abnormal_infos") or [])
        abnormal_decisions = []
        for d in decisions:
            dec_id = int(d.get("dec_id", 0))
            if dec_id in abnormal_ids:
                abnormal_decisions.append(d)

        if not abnormal_decisions:
            wrapper.visible = False
            table.rows = []
            table.update()
            return

        wrapper.visible = True

        # columns = all keys of current decision
        sample = abnormal_decisions[0]
        keys = list(sample.keys())

        prev_names = [c.get("name") for c in (table.columns or [])]
        if prev_names != keys:
            table.columns = [
                {
                    "name": k,
                    "label": k,
                    "field": k,
                    "align": "left",
                    "sortable": (k in ("dec_id", "open_time", "tp_time", "pnl", "unrealized_pnl", "planned_vol", "traded_vol", "status", "direction")),
                }
                for k in keys
            ]

        # rows: keep all fields
        rows = []
        for d in abnormal_decisions:
            row = {k: _fmt_cell(d.get(k)) for k in keys}
            rows.append(row)

        # sort by dec_id
        rows.sort(key=lambda r: int(r.get("dec_id", 0)))

        table.rows = rows
        table.update()
                
    def build_mark_points_for_strategy_from_payload(strategy: str,
                                                payload_market: Dict[str, Any],
                                                price_queue: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Mark points built directly from payload decisions.

        New payload format:
        price_queue item: {"ts_idx": int, "price": float}

        - coord x uses HH:MM (because xAxis is category timeaxis)
        - coord y uses price at that time index if available, else fallback last_px
        - Same-time points stacked vertically:
            order by dec_id asc, OPEN first then TP
        """
        mark_points: List[Dict[str, Any]] = []

        decisions = payload_market.get("decisions") or []
        recent = decisions[-60:]

        # Build idx -> price map for quick lookup
        idx_price_map: Dict[int, float] = {}
        for p in (price_queue or []):
            idx = p.get("ts_idx")
            px = p.get("price")
            if idx is None or px is None:
                continue
            try:
                idx_i = int(idx)
                idx_price_map[idx_i] = float(px)
            except Exception:
                continue

        last_px = last_price_from_queue(price_queue or [])

        def _y_at_hhmm(hhmm: str) -> float:
            """
            Convert HH:MM to index via state.time_to_index, then lookup price by idx.
            """
            if not hhmm:
                return last_px
            idx = state.time_to_index(hhmm)
            if idx is None:
                return last_px
            v = idx_price_map.get(int(idx))
            return float(v) if v is not None else last_px

        for d in recent:
            dec_id = int(d.get("dec_id", 0))
            side = str(d.get("direction", ""))
            planned_vol = int(d.get("planned_vol", 0))
            traded_vol = int(d.get("traded_vol", 0))
            open_time = iso_to_hhmm(d.get("open_time"))
            tp_time = iso_to_hhmm(d.get("tp_time"))
            pnl = float(d.get("pnl", 0.0))

            # OPEN point
            open_y = _y_at_hhmm(open_time)
            if open_time:  # only plot if x exists
                mark_points.append({
                    "name": f"#{dec_id}",
                    "coord": [open_time, open_y],
                    "symbol": "triangle",
                    "symbolRotate": 0 if side == "LONG" else 180,
                    "symbolSize": 10,
                    "z": 20,
                    "label": {"show": False},
                    "itemStyle": {
                        "color": "#66bb6a" if side == "SHORT" else "#ef5350",
                        "opacity": 1.0,
                        "borderColor": "#000000",
                        "borderWidth": 1.0,
                    },
                    "meta": {
                        "kind": "OPEN",
                        "dec_id": dec_id,
                        "strategy": strategy,
                        "side": side,
                        "planned_vol": planned_vol,
                        "traded_vol": traded_vol,
                        "open_time": open_time,
                        "tp_time": tp_time,
                        "pnl": pnl,
                    },
                })

            # TP point (only if tp_time is valid HH:MM on xAxis)
            if tp_time and (tp_time in state.trading_timeaxis):
                tp_y = _y_at_hhmm(tp_time)
                mark_points.append({
                    "name": f"TP#{dec_id}",
                    "coord": [tp_time, tp_y],
                    "symbol": "triangle",
                    "symbolRotate": 0 if side == "SHORT" else 180,
                    "symbolSize": 10,
                    "z": 30,  # TP on top
                    "label": {"show": False},
                    "itemStyle": {
                        "color": "#66bb6a" if side == "LONG" else "#ef5350",
                        "opacity": 1.0,
                        "borderColor": "#ffffff",
                        "borderWidth": 1.0,
                    },
                    "meta": {
                        "kind": "TP",
                        "dec_id": dec_id,
                        "strategy": strategy,
                        "side": "SHORT" if side == "LONG" else "LONG",
                        "planned_vol": planned_vol,
                        "traded_vol": traded_vol,
                        "open_time": open_time,
                        "tp_time": tp_time,
                        "pnl": pnl,
                    },
                })

        # --- stack vertically by time (OPEN+TP together) ---
        groups = defaultdict(list)
        for p in mark_points:
            t = (p.get("coord") or ["", None])[0]
            if t:
                groups[t].append(p)

        def _order_key(p: Dict[str, Any]) -> tuple:
            meta = p.get("meta") or {}
            dec_id = int(meta.get("dec_id", 0))
            kind = str(meta.get("kind", ""))
            kind_rank = 0 if kind == "OPEN" else 1  # OPEN first
            return (dec_id, kind_rank)

        dy_step = 14
        for _, pts in groups.items():
            if len(pts) <= 1:
                continue
            pts.sort(key=_order_key)

            base_dy = -dy_step * (len(pts) - 1) / 2.0  # center around true coord
            for i, p in enumerate(pts):
                dy = int(round(base_dy + i * dy_step))
                p["symbolOffset"] = [0, dy]
                p.setdefault("label", {})
                p["label"]["offset"] = [0, dy - 10]

        return mark_points

    async def refresh_ui_only():
        if not client.connected:
            return
        
        # 同步表格暗色模式
        is_dark = dm.value
        for s in ["IC", "IM"]:
            if (s in strategy_ui) and ("abnormal_table" in strategy_ui[s]):
                strategy_ui[s]["abnormal_table"].props(f'dark={str(is_dark).lower()}')

        async with state_lock:
            payload = state.trade_state or {}

            # HUD
            lbl_last_update.text = str(payload.get("timestamp") or "-")

            global_pnl = float(payload.get("global_pnl", 0.0))
            global_currency = float(payload.get("global_currency", 0.0))
            global_exposure_lots = float(payload.get("global_exposure", 0.0))

            lbl_exposure.text = f"{global_exposure_lots} lots"
            lbl_total_pnl.text = f"{global_pnl:+.2f}"
            lbl_total_pnl.classes(
                remove="text-green-400 text-red-400",
                add=("text-red-400" if global_pnl >= 0 else "text-green-400"),
            )
            lbl_total_currency.text = f"¥{global_currency:+.2f}"
            lbl_total_currency.classes(
                remove="text-green-400 text-red-400",
                add=("text-red-400" if global_currency >= 0 else "text-green-400"),
            )

            ic = payload.get("ic_market") or {}
            im = payload.get("im_market") or {}

            ic_pq = ic.get("price_queue") or []
            im_pq = im.get("price_queue") or []

            ic_series = build_series_from_price_queue(ic_pq, state.trading_timeaxis)
            im_series = build_series_from_price_queue(im_pq, state.trading_timeaxis)

            # Strategy PnL labels (trust upstream total_pnl)
            ic_total_pnl = float(ic.get("total_pnl", 0.0))
            ic_total_currency = float(ic.get("total_currency", 0.0))
            im_total_pnl = float(im.get("total_pnl", 0.0))
            im_total_currency = float(im.get("total_currency", 0.0))
            ic_exp = float(ic.get("net_exposure", 0.0))
            im_exp = float(im.get("net_exposure", 0.0))

            for sname, spnl, scur, exp in [("IC", ic_total_pnl, ic_total_currency, ic_exp), ("IM", im_total_pnl, im_total_currency, im_exp)]:
                lbl_pnl = strategy_ui[sname]["pnl_label"]
                lbl_pnl.text = f"{spnl:+.2f}"
                lbl_pnl.classes(remove="pnl-pos pnl-neg pnl-zero")
                lbl_pnl.classes(add=pnl_class(spnl))
                
                lbl_currency = strategy_ui[sname]["currency_label"]
                lbl_currency.text = f"¥{scur:+.2f}"
                lbl_currency.classes(remove="pnl-pos pnl-neg pnl-zero")
                lbl_currency.classes(add=pnl_class(scur))

                strategy_ui[sname]["exp_label"].text = f"{exp:g} lots"
            
            # Charts
            ic_chart.options["series"][0]["data"] = ic_series
            ic_chart.options["series"][0]["markPoint"]["data"] = build_mark_points_for_strategy_from_payload("IC", ic, ic_pq)
            ic_chart.update()

            im_chart.options["series"][0]["data"] = im_series
            im_chart.options["series"][0]["markPoint"]["data"] = build_mark_points_for_strategy_from_payload("IM", im, im_pq)
            im_chart.update()

            # Decisions (FULL REBUILD, direct payload formatting)
            rebuild_strategy_decisions_from_payload("IC", ic)
            rebuild_strategy_decisions_from_payload("IM", im)

    timer = ui.timer(2.0, refresh_ui_only)
    client.on_disconnect(lambda: timer.cancel())


def main():
    ui.run(
        title="NiceGUI Trading Dashboard (Snapshot TradeState)",
        dark=True,
        reload=False,
        show=True,
    )


if __name__ in {"__main__", "__mp_main__"}:
    # setup logger
    logger.add("strategy_dashboard.log", rotation="5 MB")
    main()
