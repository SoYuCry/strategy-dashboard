from nicegui import ui, app
from fastapi import Body
from fastapi.responses import JSONResponse
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List
from collections import defaultdict


# ==========================================
# 1. Backend state (external feed)
#    - Store EXACTLY the last POSTed trade_state snapshot
# ==========================================
class TradingState:
    def __init__(self):
        self.balance = 100000.0
        self.trading_timeaxis = self.generate_trading_timeaxis()
        self.current_time_index = 0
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


def update_time_index_from_payload(payload: Dict[str, Any]) -> None:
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


def apply_payload_to_state(payload: Dict[str, Any]) -> None:
    state.trade_state = payload
    update_time_index_from_payload(payload)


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
    print(f"[POST trade_state] ts={ts} global_pnl={gpnl} global_exposure={gex}")
    return JSONResponse(content={"ok": True}, status_code=200)


# ==========================================
# 4. UI
# ==========================================
def make_chart_options(strategy: str):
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
    ui.colors(primary="#5898d4", secondary="#26a69a", accent="#ef5350")
    ui.query("body").style("background-color: #121212; color: #e0e0e0")

    ui.add_head_html("""
    <style>
      .decision-header-row {
        width: 100%;
        display: flex;
        align-items: center;
        gap: 10px;
        white-space: nowrap;
      }
      .dh-col { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace; font-size: 12px; }

      .dh-id   { width: 90px;  text-align: right; }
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

    OPEN_LABEL_STYLE = {
        "show": True,
        "color": "#fff",
        "fontSize": 9,
        "fontWeight": "bold",
        "backgroundColor": "rgba(0,0,0,0.78)",
        "borderColor": "#333",
        "borderWidth": 1,
        "borderRadius": 4,
        "padding": [3, 6],
    }
    TP_LABEL_STYLE = dict(OPEN_LABEL_STYLE)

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
                lbl_exposure = ui.label("0 lots").classes("text-h6 font-mono")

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
        "IC": {"pnl_label": None, "decisions_container": None, "header_bar": None, "rows": []},
        "IM": {"pnl_label": None, "decisions_container": None, "header_bar": None, "rows": []},
    }

    def build_decisions_header_bar():
        bar = ui.element("div").classes("decisions-header-bar")
        with bar:
            row = ui.element("div").classes("decision-header-row")
            with row:
                ui.label("dec_id").classes("dh-col dh-id dh-head")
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

    def rebuild_strategy_decisions_from_payload(sname: str, payload_market: Dict[str, Any], max_keep: int = 30) -> None:
        """
        FULL REBUILD from raw payload decisions:
        - seq is computed per-market starting from 1
        - no build_decision_view; formatting happens here
        """
        ui_ref = strategy_ui[sname]
        container = ui_ref["decisions_container"]

        decisions = (payload_market.get("decisions") or [])[-max_keep:]

        # delete previous rows
        old_rows = ui_ref.get("rows") or []
        for el in old_rows:
            try:
                el.delete()
            except Exception:
                pass
        ui_ref["rows"] = []

        with container:
            for seq, d in enumerate(decisions, start=1):
                dec_id = int(d.get("dec_id", 0))
                direction = str(d.get("direction", ""))
                planned_vol = int(d.get("planned_vol", 0))
                traded_vol = int(d.get("traded_vol", 0))
                open_hhmm = iso_to_hhmm(d.get("open_time"))
                tp_hhmm = iso_to_hhmm(d.get("tp_time"))
                pnl = float(d.get("pnl", 0.0))

                anchor_id = f"dec-{sname}-{dec_id}"
                wrapper = ui.element("div").props(f'id="{anchor_id}"').classes(
                    "w-full bg-grey-10 border border-gray-800 rounded q-pa-xs"
                )
                ui_ref["rows"].append(wrapper)

                with wrapper:
                    row = ui.element("div").classes("decision-header-row")
                    with row:
                        ui.label(f"{dec_id}").classes("dh-col dh-id dh-val-main")
                        ui.label(direction).classes("dh-col dh-side dh-val-main")
                        ui.label(f"{planned_vol}").classes("dh-col dh-plan dh-val-muted")
                        ui.label(f"{traded_vol}").classes("dh-col dh-act dh-val-muted")
                        ui.label(open_hhmm).classes("dh-col dh-open dh-val-muted")
                        ui.label(tp_hhmm).classes("dh-col dh-tp dh-val-muted")
                        ui.label(f"{pnl:+.2f}").classes(f"dh-col dh-pnl {pnl_class(pnl)}")

    def build_mark_points_for_strategy_from_payload(strategy: str,
                                                payload_market: Dict[str, Any],
                                                price_queue: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Mark points built directly from payload decisions:
        - Only identifier is dec_id (no seq)
        - Tooltip/meta uses dec_id
        - Same-time points stacked vertically:
            order by dec_id asc, OPEN first then TP
        """
        mark_points: List[Dict[str, Any]] = []

        decisions = payload_market.get("decisions") or []
        recent = decisions[-60:]

        price_map = {
            str(p.get("ts")): float(p.get("price"))
            for p in (price_queue or [])
            if p.get("ts") and p.get("price") is not None
        }
        last_px = last_price_from_queue(price_queue or [])

        for d in recent:
            dec_id = int(d.get("dec_id", 0))
            side = str(d.get("direction", ""))
            planned_vol = int(d.get("planned_vol", 0))
            traded_vol = int(d.get("traded_vol", 0))
            open_time = iso_to_hhmm(d.get("open_time"))
            tp_time = iso_to_hhmm(d.get("tp_time"))
            pnl = float(d.get("pnl", 0.0))

            open_y = price_at_ts(price_map, open_time, fallback_last=last_px)
            mark_points.append({
                "name": f"#{dec_id}",
                "coord": [open_time, open_y],
                "symbol": "circle",
                "symbolSize": 12,
                "z": 20,
                "label": {**OPEN_LABEL_STYLE, "formatter": f"#{dec_id}"},
                "itemStyle": {
                    "color": "#66bb6a" if side == "LONG" else "#ef5350",
                    "borderColor": "#fff",
                    "borderWidth": 2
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

            if tp_time and (tp_time in state.trading_timeaxis):
                tp_y = price_at_ts(price_map, tp_time, fallback_last=last_px)
                mark_points.append({
                    "name": f"TP#{dec_id}",
                    "coord": [tp_time, tp_y],
                    "symbol": "diamond",
                    "symbolSize": 14,
                    "z": 30,  # TP on top
                    "label": {**TP_LABEL_STYLE, "formatter": f"TP#{dec_id}"},
                    "itemStyle": {
                        "color": "#66bb6a" if side == "LONG" else "#ef5350", 
                        "borderColor": "#fff", 
                        "borderWidth": 2
                    },
                    "meta": {
                        "kind": "TP",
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
        async with state_lock:
            payload = state.trade_state or {}

            # HUD
            lbl_last_update.text = str(payload.get("timestamp") or "-")

            global_pnl = float(payload.get("global_pnl", 0.0))
            global_exposure_lots = float(payload.get("global_exposure", 0.0))
            equity = float(state.balance) + global_pnl

            lbl_equity.text = f"${equity:,.2f}"
            lbl_exposure.text = f"{global_exposure_lots} lots"
            lbl_total_pnl.text = f"${global_pnl:+.2f}"
            lbl_total_pnl.classes(
                remove="text-green-400 text-red-400",
                add=("text-red-400" if global_pnl >= 0 else "text-green-400"),
            )

            ic = payload.get("ic_market") or {}
            im = payload.get("im_market") or {}

            ic_pq = ic.get("price_queue") or []
            im_pq = im.get("price_queue") or []

            ic_series = build_series_from_price_queue(ic_pq, state.trading_timeaxis)
            im_series = build_series_from_price_queue(im_pq, state.trading_timeaxis)

            # Strategy PnL labels (trust upstream total_pnl)
            ic_total_pnl = float(ic.get("total_pnl", 0.0))
            im_total_pnl = float(im.get("total_pnl", 0.0))

            for sname, spnl in [("IC", ic_total_pnl), ("IM", im_total_pnl)]:
                lbl = strategy_ui[sname]["pnl_label"]
                lbl.text = f"${spnl:+.2f}"
                lbl.classes(remove="text-red-400 text-green-400 text-grey-4", add=pnl_class(spnl))

            # Charts
            ic_chart.options["series"][0]["data"] = ic_series
            ic_chart.options["series"][0]["markPoint"]["data"] = build_mark_points_for_strategy_from_payload("IC", ic, ic_pq)
            ic_chart.update()

            im_chart.options["series"][0]["data"] = im_series
            im_chart.options["series"][0]["markPoint"]["data"] = build_mark_points_for_strategy_from_payload("IM", im, im_pq)
            im_chart.update()

            # Decisions (FULL REBUILD, direct payload formatting)
            rebuild_strategy_decisions_from_payload("IC", ic, max_keep=30)
            rebuild_strategy_decisions_from_payload("IM", im, max_keep=30)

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
