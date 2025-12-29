from nicegui import ui, app
from fastapi import Body
from fastapi.responses import JSONResponse
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List, Tuple
from collections import defaultdict


# ==========================================
# 1. Backend state (external feed)
#    - Store EXACTLY the last POSTed trade_state snapshot
#    - Trust upstream summary fields (no recompute of PnL/exposure)
# ==========================================
class TradingState:
    def __init__(self):
        self.balance = 100000.0

        self.trading_timeaxis = self.generate_trading_timeaxis()
        self.current_time_index = 0

        # The latest snapshot payload; keep it identical to POST body
        self.trade_state: Optional[Dict[str, Any]] = None

    # --------------------------
    # Time axis
    # --------------------------
    def generate_trading_timeaxis(self) -> List[str]:
        timeaxis = []
        for hour in range(9, 12):
            start_min = 30 if hour == 9 else 0
            end_min = 30 if hour == 11 else 60
            for minute in range(start_min, end_min, 1):
                timeaxis.append(f"{hour:02d}:{minute:02d}")
        for hour in range(13, 16):
            end_min = 0 if hour == 15 else 60
            for minute in range(0, end_min, 1):
                timeaxis.append(f"{hour:02d}:{minute:02d}")

        # ensure includes 15:00
        if len(timeaxis) > 0 and timeaxis[-1] != "15:00":
            timeaxis.append("15:00")
        return timeaxis

    def get_current_time_slot(self) -> str:
        return self.trading_timeaxis[self.current_time_index]

    def time_to_index(self, t: Optional[str]) -> Optional[int]:
        if not t:
            return None
        try:
            return self.trading_timeaxis.index(t)
        except ValueError:
            return None


state = TradingState()

# External push state (for display last update)
last_payload = {"v": None}
state_lock = asyncio.Lock()


# ==========================================
# 2. Helpers: snapshot -> UI view model
#    Requirements:
#    - Trust upstream summary fields (no recompute)
#    - No current_price
#    - "Current price" for chart fallback = last point in price_queue
#    - UI missing fields filled with 0 (or empty list where needed)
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
    series: List[Optional[float]] = [None] * len(timeaxis)
    if not price_queue:
        return series

    idx_map = {t: i for i, t in enumerate(timeaxis)}
    for item in price_queue:
        ts = item.get("ts")
        px = item.get("price")
        if ts in idx_map and px is not None:
            series[idx_map[ts]] = float(px)
    return series


def last_price_from_queue(price_queue: List[Dict[str, Any]]) -> float:
    if not price_queue:
        return 0.0
    last = price_queue[-1] or {}
    px = last.get("price")
    return float(px) if px is not None else 0.0


def price_at_ts(price_map: Dict[str, float], ts: str, fallback_last: float) -> float:
    if not ts:
        return fallback_last
    v = price_map.get(ts)
    return float(v) if v is not None else fallback_last


def build_decision_view(decisions: List[Dict[str, Any]], symbol: str) -> List[Dict[str, Any]]:
    """
    Build a UI-friendly decision list:
    - Keep ordering as upstream provided
    - Fill missing fields with 0 / empty
    - Provide a minimal 'trades' list for the UI table; open_price filled 0.0
      Note: trade_id must be unique per row_key; use dec_id (not 0) when possible.
    """
    out: List[Dict[str, Any]] = []
    decisions = decisions or []

    for i, d in enumerate(decisions, start=1):
        uid = int(d.get("dec_id", 0))
        side = str(d.get("direction", ""))

        planned = int(d.get("planned_vol", 0))
        traded = int(d.get("traded_vol", 0))
        pnl = float(d.get("pnl", 0.0))

        open_hhmm = iso_to_hhmm(d.get("open_time"))
        tp_hhmm = iso_to_hhmm(d.get("tp_time"))

        # UI fields not present upstream -> fill with 0
        # trades: keep empty if no traded volume; otherwise one placeholder row
        trades = []
        if traded != 0:
            trades = [{
                "trade_id": uid if uid != 0 else i,   # avoid duplicate 0 keys
                "lots": traded,
                "side": side,
                "open_time": open_hhmm,
                "open_price": 0.0,                    # missing -> 0
                "pnl": pnl,                           # align with decision pnl
            }]

        out.append({
            "uid": uid,
            "seq": i,
            "strategy": symbol,
            "side": side,
            "planned_lots": planned,
            "actual_lots": traded,
            "open_time": open_hhmm,
            "tp_time": tp_hhmm,
            "trades": trades,
            "pnl": pnl,
            "status": d.get("status", "NORMAL"),
            "unrealized_pnl": float(d.get("unrealized_pnl", 0.0)),
        })

    return out


def update_time_index_from_payload(payload: Dict[str, Any]) -> None:
    """
    Move current_time_index to latest ts seen in either market's price_queue (if present).
    """
    latest_idx: Optional[int] = None
    for key in ("ic_market", "im_market"):
        market = payload.get(key) or {}
        pq = market.get("price_queue") or []
        for item in pq:
            ts = item.get("ts")
            if ts:
                idx = state.time_to_index(ts)
                if idx is not None:
                    latest_idx = idx if (latest_idx is None or idx > latest_idx) else latest_idx
    if latest_idx is not None:
        state.current_time_index = int(latest_idx)


# ==========================================
# 3. API: receive external trade_state (snapshot)
# ==========================================
def apply_payload_to_state(payload: Dict[str, Any]) -> None:
    # Snapshot, identical to POST body
    state.trade_state = payload
    update_time_index_from_payload(payload)


@app.post("/api/trade_state")
async def post_trade_state(payload: dict = Body(...)):
    async with state_lock:
        last_payload["v"] = payload
        apply_payload_to_state(payload)

    # Small console summary
    ts = payload.get("timestamp")
    gpnl = payload.get("global_pnl")
    gex = payload.get("global_exposure")
    print(f"[POST trade_state] ts={ts} global_pnl={gpnl} global_exposure={gex}")
    return JSONResponse(content={"ok": True}, status_code=200)


# ==========================================
# 4. UI
# ==========================================
def make_chart_options(strategy: str):
    # Initial empty options; actual data injected on refresh
    return {
        "backgroundColor": "transparent",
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
                    ${sideIcon} ${kindLabel}  |  #${m.seq}
                    </div>

                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">Strategy</span><span>${m.strategy}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">direction</span><span>${m.side}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">planned_vol</span><span>${m.planned_lots}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">traded_vol</span><span>${m.actual_lots}</span>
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
        "grid": {"left": "3%", "right": "4%", "bottom": "10%", "containLabel": True},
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
                "markLine": {
                    "silent": True,
                    "symbol": "none",
                    "lineStyle": {"color": "rgba(255, 167, 38, 0.6)", "width": 2, "type": "dashed"},
                    "label": {
                        "show": True,
                        "position": "start",
                        "formatter": "{b}",
                        "color": "rgba(255, 167, 38, 0.9)",
                        "fontSize": 10,
                        "backgroundColor": "rgba(255, 167, 38, 0.05)",
                        "padding": [2, 5],
                        "borderRadius": 2,
                    },
                    "data": [{"name": "Trade Start", "xAxis": "11:00"}, {"name": "TP Start", "xAxis": "13:30"}],
                },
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
    ui.colors(primary="#5898d4", secondary="#26a69a", accent="#ef5350")
    ui.query("body").style("background-color: #121212; color: #e0e0e0")

    ui.add_head_html("""
    <style>
      .jump-highlight {
        outline: 2px solid rgba(255, 167, 38, 0.9);
        outline-offset: 4px;
        border-radius: 8px;
      }

      .decision-header-row {
        width: 100%;
        display: flex;
        align-items: center;
        gap: 10px;
        white-space: nowrap;
      }
      .dh-col { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace; font-size: 12px; }

      .dh-seq  { width: 90px;  }
      .dh-side { width: 90px;  text-align: center; }
      .dh-plan { width: 110px; text-align: right; }
      .dh-act  { width: 110px; text-align: right; }
      .dh-open { width: 90px;  text-align: center; }
      .dh-tp   { width: 90px;  text-align: center; }
      .dh-pnl  { margin-left: auto; width: 120px; text-align: right; font-weight: 700; }

      .dh-head { color: #9e9e9e; font-weight: 700; letter-spacing: 0.5px; }
      .dh-val-muted { color: #bdbdbd; }
      .dh-val-main { color: #e0e0e0; }

      .decisions-header-bar {
        width: 100%;
        padding: 6px 8px;
        border: 1px solid #2d2d2d;
        border-radius: 6px;
        background: rgba(255,255,255,0.03);
      }
    </style>
    """)

    def pnl_class(v: float) -> str:
        if v > 0:
            return "text-red-400"
        if v < 0:
            return "text-green-400"
        return "text-grey-4"

    # --------------------------
    # HUD
    # --------------------------
    with ui.row().classes("w-full justify-between items-center q-pa-md bg-grey-9 shadow-2"):
        with ui.row().classes("items-center gap-4"):
            ui.icon("monitor_heart", size="32px", color="primary")
            ui.label("QUANT OBSERVER").classes("text-h5 text-bold")

        with ui.row().classes("gap-10"):
            with ui.column().classes("items-end gap-0"):
                ui.label("LAST UPDATE").classes("text-caption text-grey")
                lbl_last_update = ui.label("-").classes("text-h6 font-mono")

            with ui.column().classes("items-end gap-0"):
                ui.label("TOTAL EQUITY").classes("text-caption text-grey")
                lbl_equity = ui.label("$0.00").classes("text-h6 font-mono")

            with ui.column().classes("items-end gap-0"):
                ui.label("TOTAL EXPOSURE").classes("text-caption text-grey")
                lbl_exposure = ui.label("$0").classes("text-h6 font-mono")

            with ui.column().classes("items-end gap-0"):
                ui.label("GLOBAL PnL").classes("text-caption text-grey")
                lbl_total_pnl = ui.label("$0.00").classes("text-h6 text-bold font-mono")

    # --------------------------
    # Charts
    # --------------------------
    with ui.row().classes("w-full q-mt-md gap-4"):
        with ui.card().classes("w-1/2 h-64 bg-grey-10 no-shadow border border-gray-800"):
            ui.label("IC Price").classes("text-subtitle2 text-grey q-pa-sm")
            ic_chart = ui.echart(options=make_chart_options("IC")).classes("w-full h-full")

        with ui.card().classes("w-1/2 h-64 bg-grey-10 no-shadow border border-gray-800"):
            ui.label("IM Price").classes("text-subtitle2 text-grey q-pa-sm")
            im_chart = ui.echart(options=make_chart_options("IM")).classes("w-full h-full")

    # --------------------------
    # Strategy cards + decisions
    # --------------------------
    cards_container = ui.column().classes("w-full q-mt-md gap-4")

    strategy_ui = {
        "IC": {"pnl_label": None, "decisions_container": None, "expanded_map": {}, "widgets": {}, "header_bar": None},
        "IM": {"pnl_label": None, "decisions_container": None, "expanded_map": {}, "widgets": {}, "header_bar": None},
    }

    trade_columns = [
        {"name": "order_id", "label": "order_id", "field": "trade_id", "align": "left"},
        {"name": "direction", "label": "direction", "field": "side", "align": "left"},
        {"name": "vol", "label": "vol", "field": "lots", "align": "right"},
        {"name": "open_time", "label": "open_time", "field": "open_time", "align": "left"},
        {"name": "open_price", "label": "open_price", "field": "open_price", "align": "right"},
        {"name": "pnl", "label": "pnl", "field": "pnl", "align": "right"},
    ]

    def build_decisions_header_bar():
        bar = ui.element("div").classes("decisions-header-bar")
        with bar:
            row = ui.element("div").classes("decision-header-row")
            with row:
                ui.label("decision_id").classes("dh-col dh-seq dh-head")
                ui.label("direction").classes("dh-col dh-side dh-head")
                ui.label("planned_vol").classes("dh-col dh-plan dh-head")
                ui.label("traded_vol").classes("dh-col dh-act dh-head")
                ui.label("open_time").classes("dh-col dh-open dh-head")
                ui.label("tp_time").classes("dh-col dh-tp dh-head")
                ui.label("pnl").classes("dh-col dh-pnl dh-head")
        return bar

    def build_strategy_cards():
        with cards_container:
            ui.label("STRATEGY CARDS").classes("text-subtitle2 text-grey q-mb-xs")

            for sname in ["IC", "IM"]:
                with ui.card().classes("w-full bg-grey-9 border-l-4 border-l-grey-7 p-0"):
                    with ui.row().classes("w-full justify-between items-center q-pa-md"):
                        ui.label(f"{sname} Market").classes("text-bold")
                        lbl_spnl = ui.label("$+0.00").classes("text-lg font-mono text-bold text-grey-4")

                    decisions_container = ui.column().classes("w-full q-pa-sm gap-2")
                    with decisions_container:
                        header_bar = build_decisions_header_bar()

                strategy_ui[sname]["pnl_label"] = lbl_spnl
                strategy_ui[sname]["decisions_container"] = decisions_container
                strategy_ui[sname]["header_bar"] = header_bar

    build_strategy_cards()

    def ensure_decision_widget(d: Dict[str, Any]):
        sname = d["strategy"]
        uid = d["uid"]
        seq = d["seq"]

        ui_ref = strategy_ui[sname]
        if uid in ui_ref["widgets"]:
            return

        expanded_map = ui_ref["expanded_map"]
        widgets = ui_ref["widgets"]
        container = ui_ref["decisions_container"]

        initial_value = bool(expanded_map.get(uid, False))
        anchor_id = f"dec-{sname}-{uid}"

        with container:
            wrapper = ui.element("div").props(f'id="{anchor_id}"').classes("w-full")
            with wrapper:
                exp = ui.expansion(value=initial_value).classes("w-full bg-grey-10 border border-gray-800 rounded")

                def _on_toggle(e, _uid=uid, _map=expanded_map):
                    _map[_uid] = bool(e.value)

                exp.on_value_change(_on_toggle)

                with exp.add_slot("header"):
                    row = ui.element("div").classes("decision-header-row")
                    with row:
                        lbl_seq = ui.label(f"{seq}").classes("dh-col dh-seq dh-val-main")
                        lbl_side = ui.label(d["side"]).classes("dh-col dh-side dh-val-main")

                        planned = int(d.get("planned_lots", 0))
                        actual = int(d.get("actual_lots", 0))
                        lbl_plan = ui.label(f"{planned}").classes("dh-col dh-plan dh-val-muted")
                        lbl_act = ui.label(f"{actual}").classes("dh-col dh-act dh-val-muted")

                        lbl_open = ui.label(d["open_time"]).classes("dh-col dh-open dh-val-muted")
                        lbl_tp = ui.label(d["tp_time"]).classes("dh-col dh-tp dh-val-muted")

                        dpnl = float(d.get("pnl", 0.0))
                        lbl_pnl = ui.label(f"{dpnl:+.2f}").classes(f"dh-col dh-pnl {pnl_class(dpnl)}")

                with exp:
                    if len(d.get("trades", [])) == 0:
                        empty_label = ui.label("No trades under this decision yet.").classes("text-grey q-pa-sm")
                        tbl = None
                    else:
                        empty_label = None
                        tbl = ui.table(columns=trade_columns, rows=d["trades"], row_key="trade_id").classes(
                            "w-full bg-black text-white"
                        )
                        tbl.props("dense flat bordered")
                        tbl.style("font-family: monospace; font-size: 12px;")

        widgets[uid] = {
            "wrapper": wrapper,
            "exp": exp,
            "table": tbl,
            "empty_label": empty_label,
            "anchor_id": anchor_id,
            "lbl_seq": lbl_seq,
            "lbl_side": lbl_side,
            "lbl_plan": lbl_plan,
            "lbl_act": lbl_act,
            "lbl_open": lbl_open,
            "lbl_tp": lbl_tp,
            "lbl_pnl": lbl_pnl,
        }

    def refresh_decision_widget(d: Dict[str, Any]):
        sname = d["strategy"]
        uid = d["uid"]
        seq = d["seq"]

        w = strategy_ui[sname]["widgets"].get(uid)
        if not w:
            return

        w["lbl_seq"].text = f"{seq}"
        w["lbl_side"].text = d["side"]
        w["lbl_plan"].text = f"{int(d.get('planned_lots', 0))}"
        w["lbl_act"].text = f"{int(d.get('actual_lots', 0))}"
        w["lbl_open"].text = d["open_time"]
        w["lbl_tp"].text = d["tp_time"]

        dpnl = float(d.get("pnl", 0.0))
        w["lbl_pnl"].text = f"{dpnl:+.2f}"
        w["lbl_pnl"].classes(remove="text-red-400 text-green-400 text-grey-4", add=pnl_class(dpnl))

        tbl = w["table"]
        empty_label = w["empty_label"]

        trades = d.get("trades", []) or []
        if len(trades) == 0:
            # if previously had table, you may choose to remove it; keep simple here
            return

        if tbl is None:
            if empty_label is not None:
                empty_label.delete()
                w["empty_label"] = None
            with w["exp"]:
                tbl = ui.table(columns=trade_columns, rows=trades, row_key="trade_id").classes(
                    "w-full bg-black text-white"
                )
                tbl.props("dense flat bordered")
                tbl.style("font-family: monospace; font-size: 12px;")
            w["table"] = tbl
        else:
            tbl.rows = trades
            tbl.update()

    def sync_strategy_decisions(view_decisions_by_symbol: Dict[str, List[Dict[str, Any]]], max_keep=30):
        for sname in ["IC", "IM"]:
            decisions = (view_decisions_by_symbol.get(sname) or [])[-max_keep:]

            for d in decisions:
                ensure_decision_widget(d)

            for d in decisions:
                refresh_decision_widget(d)

            widgets = strategy_ui[sname]["widgets"]
            keep_uids = {d["uid"] for d in decisions}
            drop_uids = [x for x in list(widgets.keys()) if x not in keep_uids]

            for x in drop_uids:
                try:
                    widgets[x]["wrapper"].delete()
                except Exception:
                    pass
                widgets.pop(x, None)

    def build_mark_points_for_strategy(strategy: str,
                                      decisions_view: List[Dict[str, Any]],
                                      price_queue: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Mark points:
        - y-value comes from price at the same HH:MM if available; otherwise fallback to last price in price_queue
        - tp point drawn only if tp_time exists and is on xAxis (HH:MM in timeaxis)
        - If no prices at all, fallback last price is 0.0
        """
        mark_points: List[Dict[str, Any]] = []
        price_map = {str(p.get("ts")): float(p.get("price")) for p in (price_queue or []) if p.get("ts") and p.get("price") is not None}
        last_px = last_price_from_queue(price_queue or [])

        recent = (decisions_view or [])[-60:]
        for d in recent:
            uid = d["uid"]
            seq = d["seq"]
            side = d.get("side", "")
            planned_lots = int(d.get("planned_lots", 0))
            actual_lots = int(d.get("actual_lots", 0))
            open_time = d.get("open_time", "")
            tp_time = d.get("tp_time", "")

            open_y = price_at_ts(price_map, open_time, fallback_last=last_px)

            mark_points.append({
                "name": f"#{seq}",
                "coord": [open_time, open_y],
                "symbol": "circle",
                "symbolSize": 12,
                "label": {"formatter": f"#{seq}"},
                "itemStyle": {
                    "color": "#66bb6a" if side == "LONG" else "#ef5350",
                    "borderColor": "#fff",
                    "borderWidth": 2
                },
                "meta": {
                    "kind": "OPEN",
                    "uid": uid,
                    "seq": seq,
                    "strategy": strategy,
                    "side": side,
                    "planned_lots": planned_lots,
                    "actual_lots": actual_lots,
                    "open_time": open_time,
                    "tp_time": tp_time,
                    "pnl": float(d.get("pnl", 0.0)),
                },
            })

            if tp_time and (tp_time in state.trading_timeaxis):
                tp_y = price_at_ts(price_map, tp_time, fallback_last=last_px)
                mark_points.append({
                    "name": f"TP#{seq}",
                    "coord": [tp_time, tp_y],
                    "symbol": "diamond",
                    "symbolSize": 14,
                    "label": {"formatter": f"TP#{seq}"},
                    "itemStyle": {"color": "#ffa726", "borderColor": "#fff", "borderWidth": 2},
                    "meta": {
                        "kind": "TP",
                        "uid": uid,
                        "seq": seq,
                        "strategy": strategy,
                        "side": side,
                        "planned_lots": planned_lots,
                        "actual_lots": actual_lots,
                        "open_time": open_time,
                        "tp_time": tp_time,
                        "pnl": float(d.get("pnl", 0.0)),
                    },
                })

        # avoid overlap: same kind+time => horizontal pixel offset
        groups = defaultdict(list)
        for p in mark_points:
            kind = (p.get("meta") or {}).get("kind", "")
            t = (p.get("coord") or ["", None])[0]
            groups[(kind, t)].append(p)

        dx_step = 14
        for (_, _), pts in groups.items():
            if len(pts) <= 1:
                continue
            mid = (len(pts) - 1) / 2.0
            for i, p in enumerate(pts):
                dx = int(round((i - mid) * dx_step))
                p["symbolOffset"] = [dx, 0]
                p.setdefault("label", {})
                p["label"]["offset"] = [dx, -10]

        return mark_points

    async def refresh_ui_only():
        async with state_lock:
            payload = state.trade_state

            # --------------------------
            # HUD (trust upstream)
            # --------------------------
            if payload and payload.get("timestamp"):
                lbl_last_update.text = str(payload.get("timestamp"))
            else:
                lbl_last_update.text = "-"

            global_pnl = float((payload or {}).get("global_pnl", 0.0))
            global_exposure_lots = float((payload or {}).get("global_exposure", 0.0))

            # Equity is not provided upstream; display a derived figure (balance + global_pnl)
            equity = float(state.balance) + global_pnl

            lbl_equity.text = f"${equity:,.2f}"
            lbl_exposure.text = f"{global_exposure_lots}"
            lbl_total_pnl.text = f"${global_pnl:+.2f}"
            lbl_total_pnl.classes(remove="text-green-400 text-red-400", add=("text-red-400" if global_pnl >= 0 else "text-green-400"))

            # --------------------------
            # Build per-market view models
            # --------------------------
            ic = (payload or {}).get("ic_market") or {}
            im = (payload or {}).get("im_market") or {}

            ic_pq = ic.get("price_queue") or []
            im_pq = im.get("price_queue") or []

            ic_series = build_series_from_price_queue(ic_pq, state.trading_timeaxis)
            im_series = build_series_from_price_queue(im_pq, state.trading_timeaxis)

            ic_decisions_view = build_decision_view(ic.get("decisions") or [], "IC")
            im_decisions_view = build_decision_view(im.get("decisions") or [], "IM")

            # Strategy "PnL" labels: use upstream total_pnl if present; otherwise 0
            ic_total_pnl = float(ic.get("total_pnl", 0.0))
            im_total_pnl = float(im.get("total_pnl", 0.0))

            for sname, spnl in [("IC", ic_total_pnl), ("IM", im_total_pnl)]:
                lbl = strategy_ui[sname]["pnl_label"]
                lbl.text = f"${spnl:+.2f}"
                lbl.classes(remove="text-red-400 text-green-400 text-grey-4", add=pnl_class(spnl))

            # --------------------------
            # Chart refresh
            # --------------------------
            ic_chart.options["series"][0]["data"] = ic_series
            ic_chart.options["series"][0]["markPoint"]["data"] = build_mark_points_for_strategy(
                "IC", ic_decisions_view, ic_pq
            )
            ic_chart.update()

            im_chart.options["series"][0]["data"] = im_series
            im_chart.options["series"][0]["markPoint"]["data"] = build_mark_points_for_strategy(
                "IM", im_decisions_view, im_pq
            )
            im_chart.update()

            # --------------------------
            # Decisions UI refresh
            # --------------------------
            sync_strategy_decisions({"IC": ic_decisions_view, "IM": im_decisions_view}, max_keep=30)

    # Refresh once per second
    ui.timer(1.0, refresh_ui_only)


def main():
    ui.run(
        title="NiceGUI Trading Dashboard (Snapshot TradeState)",
        dark=True,
        reload=False,
        show=True,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
