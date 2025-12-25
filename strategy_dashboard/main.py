from nicegui import ui
import random
import time


# ==========================================
# 1. Backend simulated state
# ==========================================
class TradingState:
    def __init__(self):
        self.balance = 100000.0
        self.trading_timeaxis = self.generate_trading_timeaxis()
        self.current_time_index = 0

        self.strategy_price_data = {
            "IC": [None] * len(self.trading_timeaxis),
            "IM": [None] * len(self.trading_timeaxis),
        }
        self.current_price = {"IC": 5200.0, "IM": 7000.0}

        self.strategies = {
            "IC": {"decisions": [], "pnl": 0.0, "last_pnl": 0.0, "exposure": 0.0},
            "IM": {"decisions": [], "pnl": 0.0, "last_pnl": 0.0, "exposure": 0.0},
        }

        self.decision_seq = {"IC": 0, "IM": 0}
        self.trade_seq = {"IC": 0, "IM": 0}

        self.notional_per_lot = 10000.0

    # --------------------------
    # Time axis
    # --------------------------
    def generate_trading_timeaxis(self):
        timeaxis = []
        for hour in range(9, 12):
            start_min = 30 if hour == 9 else 0
            end_min = 30 if hour == 11 else 60
            for minute in range(start_min, end_min, 5):
                timeaxis.append(f"{hour:02d}:{minute:02d}")
        for hour in range(13, 16):
            end_min = 0 if hour == 15 else 60
            for minute in range(0, end_min, 5):
                timeaxis.append(f"{hour:02d}:{minute:02d}")
        return timeaxis

    def get_current_time_slot(self):
        return self.trading_timeaxis[self.current_time_index]

    def advance_time(self):
        self.current_time_index = (self.current_time_index + 1) % len(self.trading_timeaxis)

    def time_to_index(self, t: str):
        try:
            return self.trading_timeaxis.index(t)
        except ValueError:
            return None

    def is_decision_time(self):
        current_time = self.get_current_time_slot()
        hour, minute = map(int, current_time.split(":"))
        morning_decision_time = (hour == 11 and minute >= 0)
        afternoon_decision_time = (hour == 13 and minute >= 30) or (hour == 14) or (hour == 15 and minute == 0)
        return morning_decision_time or afternoon_decision_time

    # --------------------------
    # Price simulation
    # --------------------------
    def simulate_tick_update_price(self, is_pre_decision_time: bool):
        base_vol = 3.2 if is_pre_decision_time else 2.0
        for sname in ["IC", "IM"]:
            scale = 1.0 if sname == "IC" else 1.25
            drift = 0.02 if sname == "IC" else 0.03
            shock = random.uniform(-base_vol, base_vol) * scale
            self.current_price[sname] = max(1.0, self.current_price[sname] + drift + shock)

    def update_strategy_price_at_current_time(self):
        for sname in ["IC", "IM"]:
            self.strategy_price_data[sname][self.current_time_index] = round(float(self.current_price[sname]), 2)

    # --------------------------
    # decisions / trades
    # --------------------------
    def add_decision(self, strategy: str, planned_lots: int, side: str, open_time: str, tp_time: str):
        planned_lots = int(planned_lots)
        self.decision_seq[strategy] += 1
        seq = self.decision_seq[strategy]

        decision = {
            "seq": seq,  # decision_id
            "strategy": strategy,
            "side": side,  # direction
            "planned_lots": planned_lots,  # planned_vol
            "actual_lots": 0,  # traded_vol
            "open_time": open_time,
            "tp_time": tp_time,
            "open_index": self.time_to_index(open_time),
            "tp_index": self.time_to_index(tp_time),
            "trades": [],
            "pnl": 0.0,
        }
        self.strategies[strategy]["decisions"].append(decision)
        return seq

    def get_decision(self, strategy: str, seq: int):
        for d in self.strategies[strategy]["decisions"]:
            if d["seq"] == seq:
                return d
        return None

    def add_trade_to_decision(self, strategy: str, decision_seq: int, lots: int, side: str, open_time: str):
        d = self.get_decision(strategy, decision_seq)
        if d is None:
            return None

        lots = int(lots)
        self.trade_seq[strategy] += 1
        trade_id = self.trade_seq[strategy]

        trade = {
            "trade_id": trade_id,  # order_id (display)
            "lots": lots,          # vol (display)
            "side": side,          # direction (display)
            "open_time": open_time,
            "open_price": round(float(self.current_price[strategy]), 2),
            "pnl": 0.0,
        }
        d["trades"].append(trade)
        return trade_id

    @staticmethod
    def split_int_into_k_parts(total: int, k: int) -> list[int]:
        """Split total into k positive integer parts (each >= 1)."""
        total = int(total)
        k = int(k)
        if k <= 1:
            return [total]
        if total <= 1:
            return [total]
        cuts = sorted(random.sample(range(1, total), k - 1))
        parts = [cuts[0]]
        for i in range(1, len(cuts)):
            parts.append(cuts[i] - cuts[i - 1])
        parts.append(total - cuts[-1])
        return parts

    def add_k_trades_at_decision_creation(self, strategy: str, decision_seq: int, planned_lots: int, side: str, open_time: str):
        """Create k trades at decision creation; integer-conserved: sum(trade_lots)=planned_lots."""
        total = int(abs(planned_lots))
        if total <= 0:
            return

        k = random.randint(1, min(10, total))
        parts = self.split_int_into_k_parts(total, k)

        for lots in parts:
            self.add_trade_to_decision(
                strategy=strategy,
                decision_seq=decision_seq,
                lots=lots,
                side=side,
                open_time=open_time,
            )

    # --------------------------
    # Metrics
    # --------------------------
    def recompute_strategy_metrics(self):
        for _, s in self.strategies.items():
            s["last_pnl"] = s["pnl"]
            for d in s["decisions"]:
                d["actual_lots"] = int(sum(int(t["lots"]) for t in d["trades"]))
                d["pnl"] = sum(float(t["pnl"]) for t in d["trades"])
            s["pnl"] = sum(float(d["pnl"]) for d in s["decisions"])
            s["exposure"] = (
                sum(abs(float(t["lots"])) for d in s["decisions"] for t in d["trades"])
                * self.notional_per_lot
            )

    def get_total_unrealized_pnl(self):
        return sum(s["pnl"] for s in self.strategies.values())

    def get_total_exposure(self):
        return sum(s["exposure"] for s in self.strategies.values())

    def get_equity(self):
        return self.balance + self.get_total_unrealized_pnl()

    def get_risk_ratio(self):
        eq = max(self.get_equity(), 1.0)
        return self.get_total_exposure() / eq

    # --------------------------
    # Sim: per-second trade pnl update
    # --------------------------
    def simulate_tick_update_trade_pnl(self, is_pre_decision_time: bool):
        base_amp = 120.0 if is_pre_decision_time else 60.0
        for sname, s in self.strategies.items():
            product_scale = 1.00 if sname == "IC" else 0.85
            for d in s["decisions"]:
                for t in d["trades"]:
                    lots = float(t["lots"])
                    lot_scale = max(0.6, min(2.5, abs(lots)))
                    amp = base_amp * product_scale * lot_scale
                    delta = random.uniform(-amp, amp)
                    t["pnl"] = round(float(t["pnl"]) + delta, 2)
        self.recompute_strategy_metrics()


state = TradingState()


# ==========================================
# 2. UI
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

                // 当前悬停点在图上的真实时间（category label）
                const xTime = (d.coord && d.coord.length >= 1) ? d.coord[0] : '';

                const isTP = (m.kind === 'TP');
                const kindLabel = isTP ? 'Take Profit' : 'Open';
                const sideIcon = (m.side === 'LONG') ? '📈' : '📉';

                // 时间显示逻辑
                const timeLineLabel = isTP ? 'tp_time' : 'open_time';
                const timeLineValue = xTime;

                const refLabel = isTP ? 'open_time(plan)' : 'tp_time(plan)';
                const refValue = isTP ? m.open_time : m.tp_time;

                // pnl 显示（保留符号，颜色区分）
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
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">${refLabel}</span><span>${refValue}</span>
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
            "axisLabel": {"rotate": 45, "fontSize": 10, "color": "#999"},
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
                "connectNulls": False,
                "areaStyle": {"opacity": 0.08},
                "itemStyle": {"color": "#5898d4"},
                "data": state.strategy_price_data[strategy],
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

      .dh-seq  { width: 90px;  }               /* decision_id */
      .dh-side { width: 90px;  text-align: center; } /* direction */
      .dh-plan { width: 110px; text-align: right; }  /* planned_vol */
      .dh-act  { width: 110px; text-align: right; }  /* traded_vol */
      .dh-open { width: 90px;  text-align: center; } /* open_time */
      .dh-tp   { width: 90px;  text-align: center; } /* tp_time */
      .dh-pnl  { margin-left: auto; width: 120px; text-align: right; font-weight: 700; } /* pnl */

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

    # PnL color rule: profit red, loss green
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
                ui.label("TOTAL EQUITY").classes("text-caption text-grey")
                lbl_equity = ui.label("$0.00").classes("text-h6 font-mono")

            with ui.column().classes("items-end gap-0"):
                ui.label("TOTAL EXPOSURE").classes("text-caption text-grey")
                lbl_exposure = ui.label("$0").classes("text-h6 font-mono")

            with ui.column().classes("items-end gap-0"):
                ui.label("TOTAL UNREALIZED PnL").classes("text-caption text-grey")
                lbl_total_pnl = ui.label("$0.00").classes("text-h6 text-bold font-mono")

            with ui.column().classes("items-end gap-0"):
                ui.label("RISK RATIO").classes("text-caption text-grey")
                lbl_risk = ui.label("0.00x").classes("text-h6 font-mono")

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

    # Trade table columns in EN: order_id direction vol open_time open_price pnl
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
                spnl = float(state.strategies[sname]["pnl"])
                with ui.card().classes("w-full bg-grey-9 border-l-4 border-l-grey-7 p-0"):
                    with ui.row().classes("w-full justify-between items-center q-pa-md"):
                        ui.label(f"{sname} Strategy").classes("text-bold")
                        lbl_spnl = ui.label(f"${spnl:+.2f}").classes(f"text-lg font-mono text-bold {pnl_class(spnl)}")

                    decisions_container = ui.column().classes("w-full q-pa-sm gap-2")
                    with decisions_container:
                        header_bar = build_decisions_header_bar()

                strategy_ui[sname]["pnl_label"] = lbl_spnl
                strategy_ui[sname]["decisions_container"] = decisions_container
                strategy_ui[sname]["header_bar"] = header_bar

    build_strategy_cards()

    def ensure_decision_widget(d):
        sname = d["strategy"]
        seq = d["seq"]
        ui_ref = strategy_ui[sname]
        if seq in ui_ref["widgets"]:
            return

        expanded_map = ui_ref["expanded_map"]
        widgets = ui_ref["widgets"]
        container = ui_ref["decisions_container"]
        initial_value = bool(expanded_map.get(seq, False))
        anchor_id = f"dec-{sname}-{seq}"

        with container:
            wrapper = ui.element("div").props(f'id="{anchor_id}"').classes("w-full")
            with wrapper:
                exp = ui.expansion(value=initial_value).classes("w-full bg-grey-10 border border-gray-800 rounded")

                def _on_toggle(e, _seq=seq, _map=expanded_map):
                    _map[_seq] = bool(e.value)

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
                    if len(d["trades"]) == 0:
                        empty_label = ui.label("No trades under this decision yet.").classes("text-grey q-pa-sm")
                        tbl = None
                    else:
                        empty_label = None
                        tbl = ui.table(columns=trade_columns, rows=d["trades"], row_key="trade_id").classes(
                            "w-full bg-black text-white"
                        )
                        tbl.props("dense flat bordered")
                        tbl.style("font-family: monospace; font-size: 12px;")

        widgets[seq] = {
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

    def refresh_decision_widget(d):
        sname = d["strategy"]
        seq = d["seq"]
        w = strategy_ui[sname]["widgets"].get(seq)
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

        if len(d["trades"]) == 0:
            return

        if tbl is None:
            if empty_label is not None:
                empty_label.delete()
                w["empty_label"] = None
            with w["exp"]:
                tbl = ui.table(columns=trade_columns, rows=d["trades"], row_key="trade_id").classes(
                    "w-full bg-black text-white"
                )
                tbl.props("dense flat bordered")
                tbl.style("font-family: monospace; font-size: 12px;")
            w["table"] = tbl
        else:
            tbl.rows = d["trades"]
            tbl.update()

    def sync_strategy_decisions(max_keep=30):
        for sname in ["IC", "IM"]:
            decisions = state.strategies[sname]["decisions"][-max_keep:]

            for d in decisions:
                ensure_decision_widget(d)

            for d in decisions:
                refresh_decision_widget(d)

            widgets = strategy_ui[sname]["widgets"]
            keep_seqs = {d["seq"] for d in decisions}
            drop_seqs = [x for x in list(widgets.keys()) if x not in keep_seqs]

            for x in drop_seqs:
                try:
                    widgets[x]["wrapper"].delete()
                except Exception:
                    pass
                widgets.pop(x, None)

    # --------------------------
    # Jump to decision
    # --------------------------
    def jump_to_decision(strategy: str, seq: int):
        ui_ref = strategy_ui.get(strategy)
        if not ui_ref:
            return
        w = ui_ref["widgets"].get(seq)
        if not w:
            return

        ui_ref["expanded_map"][seq] = True
        try:
            w["exp"].value = True
            w["exp"].update()
        except Exception:
            pass

        anchor_id = w.get("anchor_id", f"dec-{strategy}-{seq}")
        ui.run_javascript(
            f"""
            (function(){{
              const el = document.getElementById({anchor_id!r});
              if (!el) return;
              el.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
              el.classList.add('jump-highlight');
              setTimeout(() => el.classList.remove('jump-highlight'), 1200);
            }})();
            """
        )

    # --------------------------
    # Chart events
    # --------------------------
    last_click = {"IC": {"t": 0.0, "seq": None}, "IM": {"t": 0.0, "seq": None}}
    DOUBLE_CLICK_WINDOW = 0.45

    def _extract_seq_from_event(e):
        args = getattr(e, "args", None) or {}
        data = args.get("data") or {}
        meta = data.get("meta") or {}
        return meta.get("seq")

    def on_chart_dblclick(strategy: str, e):
        seq = _extract_seq_from_event(e)
        if seq is None:
            return
        jump_to_decision(strategy, int(seq))

    def on_chart_click(strategy: str, e):
        seq = _extract_seq_from_event(e)
        if seq is None:
            return
        now = time.time()
        prev = last_click[strategy]
        if prev["seq"] == seq and (now - prev["t"]) <= DOUBLE_CLICK_WINDOW:
            prev["t"] = 0.0
            prev["seq"] = None
            jump_to_decision(strategy, int(seq))
        else:
            prev["t"] = now
            prev["seq"] = seq

    ic_chart.on("dblclick", lambda e: on_chart_dblclick("IC", e))
    im_chart.on("dblclick", lambda e: on_chart_dblclick("IM", e))
    ic_chart.on("click", lambda e: on_chart_click("IC", e))
    im_chart.on("click", lambda e: on_chart_click("IM", e))

    # ==========================================
    # 3. Heartbeat
    # ==========================================
    def price_at_time_index(strategy: str, idx: int, fallback_value: float):
        if idx is None:
            return fallback_value
        v = state.strategy_price_data[strategy][idx]
        return fallback_value if v is None else v

    def build_mark_points_for_strategy(strategy: str, current_strategy_price: float):
        mark_points = []
        recent = state.strategies[strategy]["decisions"][-60:]
        for d in recent:
            seq = d["seq"]
            side = d["side"]
            planned_lots = int(d.get("planned_lots", 0))
            actual_lots = int(d.get("actual_lots", 0))
            open_time = d["open_time"]
            tp_time = d["tp_time"]

            open_y = price_at_time_index(strategy, d["open_index"], fallback_value=current_strategy_price)
            tp_y = price_at_time_index(strategy, d["tp_index"], fallback_value=current_strategy_price)

            mark_points.append(
                {
                    "name": f"#{seq}",
                    "coord": [open_time, open_y],
                    "symbol": "circle",
                    "symbolSize": 12,
                    "label": {"formatter": f"#{seq}"},
                    "itemStyle": {"color": "#66bb6a" if side == "LONG" else "#ef5350", "borderColor": "#fff", "borderWidth": 2},
                    "meta": {
                        "kind": "OPEN",
                        "seq": seq,
                        "strategy": strategy,
                        "side": side,
                        "planned_lots": planned_lots,
                        "actual_lots": actual_lots,
                        "open_time": open_time,
                        "tp_time": tp_time,
                        "pnl": float(d.get("pnl", 0.0)),
                    },
                }
            )
            mark_points.append(
                {
                    "name": f"TP#{seq}",
                    "coord": [tp_time, tp_y],
                    "symbol": "diamond",
                    "symbolSize": 14,
                    "label": {"formatter": f"TP#{seq}"},
                    "itemStyle": {"color": "#ffa726", "borderColor": "#fff", "borderWidth": 2},
                    "meta": {
                        "kind": "TP",
                        "seq": seq,
                        "strategy": strategy,
                        "side": side,
                        "planned_lots": planned_lots,
                        "actual_lots": actual_lots,
                        "open_time": open_time,
                        "tp_time": tp_time,
                        "pnl": float(d.get("pnl", 0.0)),
                    },
                }
            )
        return mark_points

    async def update_ticker():
        current_time = state.get_current_time_slot()
        hour, minute = map(int, current_time.split(":"))
        is_pre_decision_time = (hour < 11) or (hour == 13 and minute < 30)

        # 1) price + pnl
        state.simulate_tick_update_price(is_pre_decision_time=is_pre_decision_time)
        state.simulate_tick_update_trade_pnl(is_pre_decision_time=is_pre_decision_time)
        state.recompute_strategy_metrics()

        # 2) HUD
        equity = state.get_equity()
        exposure = state.get_total_exposure()
        total_pnl = state.get_total_unrealized_pnl()
        risk = state.get_risk_ratio()

        lbl_equity.text = f"${equity:,.2f}"
        lbl_exposure.text = f"${exposure:,.0f}"
        lbl_total_pnl.text = f"${total_pnl:+.2f}"
        lbl_risk.text = f"{risk:.2f}x"

        hud_pnl_color = "text-green-400" if total_pnl >= 0 else "text-red-400"
        lbl_total_pnl.classes(remove="text-green-400 text-red-400", add=hud_pnl_color)

        risk_color = "text-green-400" if risk < 1.0 else "text-orange-400" if risk < 2.0 else "text-red-400"
        lbl_risk.classes(remove="text-green-400 text-orange-400 text-red-400", add=risk_color)

        # 3) strategy pnl
        for sname in ["IC", "IM"]:
            spnl = float(state.strategies[sname]["pnl"])
            lbl = strategy_ui[sname]["pnl_label"]
            lbl.text = f"${spnl:+.2f}"
            lbl.classes(remove="text-red-400 text-green-400 text-grey-4", add=pnl_class(spnl))

        # 4) create decision + trades (integer-conserved)
        if state.is_decision_time() and random.random() < 0.65:
            strategy_name = random.choice(["IC", "IM"])
            side = random.choice(["LONG", "SHORT"])
            planned_lots = random.randint(1, 10)
            open_time = state.get_current_time_slot()
            tp_time = "13:30" if strategy_name == "IC" else "14:30"

            seq = state.add_decision(strategy=strategy_name, planned_lots=planned_lots, side=side, open_time=open_time, tp_time=tp_time)
            state.add_k_trades_at_decision_creation(strategy=strategy_name, decision_seq=seq, planned_lots=planned_lots, side=side, open_time=open_time)

            ui.notify(f"{strategy_name} Decision Added: #{seq} {side} planned={planned_lots}", type="positive")

        # 5) chart refresh
        state.update_strategy_price_at_current_time()
        ic_price = float(state.current_price["IC"])
        im_price = float(state.current_price["IM"])

        ic_chart.options["series"][0]["data"] = [v if v is not None else None for v in state.strategy_price_data["IC"]]
        ic_chart.options["series"][0]["markPoint"]["data"] = build_mark_points_for_strategy("IC", ic_price)
        ic_chart.update()

        im_chart.options["series"][0]["data"] = [v if v is not None else None for v in state.strategy_price_data["IM"]]
        im_chart.options["series"][0]["markPoint"]["data"] = build_mark_points_for_strategy("IM", im_price)
        im_chart.update()

        # 6) decisions UI refresh
        sync_strategy_decisions(max_keep=30)

        # 7) advance time
        state.advance_time()

    ui.timer(3.0, update_ticker)


def main():
    ui.run(
        title="NiceGUI Trading Dashboard (Decision+Trade Columns in English)",
        dark=True,
        reload=False,
        show=True,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
