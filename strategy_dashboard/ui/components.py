from typing import Any, Dict, List, Optional
from datetime import datetime
from collections import defaultdict
from nicegui import ui
from loguru import logger

from ..backend.state import state
from ..config.settings import settings


# --- 基础工具方法 ---


DEFAULT_MARK_LINES = [
    {
        "xAxis": "11:00",
        "lineStyle": {"color": "#ec4899", "type": "dashed", "width": 2, "opacity": 0.8},
        "label": {
            "show": True,
            "formatter": "11:00",
            "position": "end",
            "opacity": 1,
            "color": "#e5d4d4",
        },
    },
    {
        "xAxis": "13:30",
        "lineStyle": {"color": "#ec4899", "type": "dashed", "width": 2, "opacity": 0.8},
        "label": {
            "show": True,
            "formatter": "13:30",
            "position": "end",
            "opacity": 1,
            "color": "#e5d4d4",
        },
    },
    {
        "xAxis": "09:30",
        "lineStyle": {"color": "#666", "type": "solid", "width": 1, "opacity": 0.4},
        "label": {"opacity": 1, "color": "#e5d4d4"},
    },
    {
        "xAxis": "15:00",
        "lineStyle": {"color": "#666", "type": "solid", "width": 1, "opacity": 0.4},
        "label": {"opacity": 1, "color": "#e5d4d4"},
    },
]


def iso_to_hhmm(s: Optional[str]) -> str:
    """将 ISO 格式的时间字符串 (2024-01-01T09:30:00) 转换为 HH:MM 格式。"""
    if not s:
        return ""
    try:
        dt = datetime.fromisoformat(s)
        return dt.strftime("%H:%M")
    except Exception:
        return ""


def pnl_class(v: float) -> str:
    """根据盈亏数值返回对应的 CSS 类名，用于前端颜色控制。"""
    if v > 0:
        return "pnl-pos"
    if v < 0:
        return "pnl-neg"
    return "pnl-zero"


def set_black_or_white_color_by_id(dec_id: int) -> str:
    """根据 ID 生成黑色或白色，用于边框等需要高对比度的场景。"""
    return "#000000" if (dec_id % 5 != 0) else "#0B59D6"


# --- 图表配置相关 ---


def make_chart_options(strategy: str):
    """
    生成 ECharts 的完整 Option 配置。
    包含：透明背景、禁用动画（提升实时刷新性能）、自定义 Tooltip 格式。
    """
    return {
        "backgroundColor": "transparent",
        "animation": False,
        "animationDuration": 0,
        "animationDurationUpdate": 0,
        "animationEasing": "linear",
        "animationEasingUpdate": "linear",
        "tooltip": {
            "show": False,  # 因更新刷新问题以及tooltip显示数据大多无用暂时屏蔽
            "trigger": "item",
            "confine": True,
            "hideDelay": 3000,
            "showDelay": 80,
            "transitionDuration": 0.1,
            "backgroundColor": "rgba(45,45,45,0.96)",
            "borderColor": "#777",
            "borderWidth": 1,
            "textStyle": {"color": "#fff", "fontSize": 11},
            ":formatter": f"""function(params) {{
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
                const pnlColor = pnl > 0 ? '{settings.colors.up}' : (pnl < 0 ? '{settings.colors.down}' : '#bbb');
                const pnlText = pnl.toFixed(2);

                return `
                <div style="min-width:240px; padding:8px 10px;">
                    <div style="font-weight:700; margin-bottom:6px;">
                    ${{sideIcon}} ${{kindLabel}}  |  #${{m.dec_id}}
                    </div>

                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">Strategy</span><span>${{m.strategy}}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">direction</span><span>${{m.side}}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">planned_vol</span><span>${{m.planned_vol}}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">traded_vol</span><span>${{m.traded_vol}}</span>
                    </div>

                    <div style="display:flex; justify-content:space-between; gap:12px;">
                    <span style="color:#bbb;">${{timeLineLabel}}</span><span>${{timeLineValue}}</span>
                    </div>

                    <div style="display:flex; justify-content:space-between; gap:12px; margin-top:6px;">
                    <span style="color:#bbb;">pnl</span>
                    <span style="color:${{pnlColor}}; font-weight:700;">
                        ${{pnl >= 0 ? '+' : ''}}${{pnlText}}
                    </span>
                    </div>
                </div>`;
            }}""",
        },
        "grid": {
            "top": 20,
            "left": "3%",
            "right": "6%",
            "bottom": "10%",
            "containLabel": True,
        },
        "xAxis": {
            "type": "category",
            "data": state.trading_timeaxis,
            "axisLine": {"lineStyle": {"color": "#757575"}},
            "axisLabel": {
                "rotate": 45,
                "fontSize": 10,
                "color": "#999",
                "interval": "auto",
            },
            "splitLine": {
                "show": True,
                "lineStyle": {"color": "#333", "type": "dashed"},
            },
        },
        "yAxis": {
            "type": "value",
            "splitLine": {"lineStyle": {"color": "#333"}},
            "axisLine": {"lineStyle": {"color": "#757575"}},
            "scale": True,
            "interval": 30,
        },
        "series": [
            {
                "name": f"{strategy} Price",
                "type": "line",
                "clip": False, 
                "z": 10, # z值设定为10，确保线条在除了markpoint元素之外上层显示 z值越大越靠上
                "smooth": True,
                "showSymbol": True,
                "symbolSize": 4,
                "connectNulls": True,
                "areaStyle": {"opacity": 0.08},
                "itemStyle": {"color": settings.colors.chart_line},
                "endLabel": {
                    "show": True,
                    "color": "#fff",
                    "distance": 5,
                    "fontSize": 10,
                    "fontWeight": "normal",
                    "padding": [2, 4],
                    "borderRadius": 4,
                    "formatter": "{c}",
                },
                "data": [None] * len(state.trading_timeaxis),
                "markPoint": {
                    "symbolSize": 12,
                    "z": 20, # z值设定为20，确保markpoint在价格线之上显示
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
                "markLine": {
                    "symbol": ["none", "none"],
                    "label": {
                        "show": True,
                        "position": "end",
                        "fontSize": 10,
                        "opacity": 1,
                        "color": "#e5d4d4",
                    },
                    "lineStyle": {"type": "dashed", "width": 1, "opacity": 0.6},
                    "data": list(DEFAULT_MARK_LINES),
                },
            }
        ],
    }


def refresh_mark_lines(payload_market: Dict[str, Any]) -> List[Dict[str, Any]]:
    """从 Payload 中提取并构建横向/纵向辅助线 (MarkLines)。"""
    # 默认包含固定垂直边界线
    mark_lines = list(DEFAULT_MARK_LINES)
    # 横向线 (Horizontal Lines) - yAxis
    h_lines = payload_market.get("h_lines") or []
    valid_h_lines = sorted(
        [hl for hl in h_lines if hl.get("value") is not None],
        key=lambda x: float(x["value"]),
    )

    label_height = 17  # 每次偏移像素，避免重叠过于严重。可以根据实际情况调整这个值。
    price_threshold = 15.0

    final_offsets = [0] * len(valid_h_lines)

    for i in range(1, len(valid_h_lines)):
        prev_val = float(valid_h_lines[i - 1]["value"])
        curr_val = float(valid_h_lines[i]["value"])
        diff = curr_val - prev_val

        # 如果两条线在价格上非常接近
        if diff < price_threshold:
            # ECharts offset [x, y] 中，y 负值表示向上偏移
            final_offsets[i] = final_offsets[i - 1] - label_height

    for i, hl in enumerate(valid_h_lines):
        val = hl.get("value")
        label = hl.get("label")
        color = hl.get("color") or "#aaa"

        offset_y = final_offsets[i]

        if val is not None:
            mark_lines.append(
                {
                    "yAxis": round(float(val), 2),
                    "label": {
                        "formatter": str(label) if label else "",
                        "opacity": 1,
                        "color": color,
                        "offset": [0, offset_y],
                    },
                    "lineStyle": {"color": color, "width": 1},
                }
            )

    # 纵向线 (Vertical Lines) - xAxis
    v_lines = payload_market.get("v_lines") or []
    for vl in v_lines:
        val = vl.get("value")  # 期望 ISO 或 HH:MM
        label = vl.get("label")
        color = vl.get("color") or "#aaa"
        if val:
            hhmm = iso_to_hhmm(val) if "T" in val else val
            if hhmm in state.trading_timeaxis:
                mark_lines.append(
                    {
                        "xAxis": hhmm,
                        "label": {
                            "show": True,
                            "formatter": str(label) if label else "",
                            "opacity": 1,
                            "color": "#e5d4d4",
                        },
                        "lineStyle": {"color": color, "width": 1.5},
                    }
                )

    return mark_lines


def refresh_price_chart(
    strategy: str, payload_market: Dict[str, Any], price_queue: List[float]
) -> List[Dict[str, Any]]:
    """
    在图表上构建标记点 (MarkPoints)。
    1. 处理开仓 (Open) 和 止盈 (TP) 动作。
    2. 计算标记点的 Y 轴坐标（寻找对应时间点价格）。
    3. 自动处理标记点重叠：如果同一分钟内有多个动作，会进行垂直偏移堆叠。
    """
    mark_points: List[Dict[str, Any]] = []
    decisions = payload_market.get("decisions") or []
    logger.debug(
        f"Decisions count: {len(decisions)}, won't process all. Selecting recent 60."
    )
    recent_decs = decisions[-60:]

    def _y_at_hhmm(hhmm: str) -> float:
        idx = state.time_to_index(hhmm)
        # even in test, don't allow missing timeaxis
        assert idx is not None and 0 <= idx < len(price_queue), (
            f"Time {hhmm}({idx}) not in trading timeaxis or index out of range."
        )
        return round(float(price_queue[idx]), 2)

    for d in recent_decs:
        dec_id = int(d.get("dec_id", 0))
        side = str(d.get("direction", ""))
        planned_vol = int(d.get("planned_vol", 0))
        traded_vol = int(d.get("traded_vol", 0))
        open_time = iso_to_hhmm(d.get("open_time"))
        tp_time = iso_to_hhmm(d.get("tp_time"))
        pnl = round(float(d.get("pnl", 0.0)), 2)

        id_color = set_black_or_white_color_by_id(dec_id)

        if open_time:
            mark_points.append(
                {
                    "name": f"#{dec_id}",
                    "coord": [open_time, _y_at_hhmm(open_time)],
                    "symbol": "triangle",
                    "symbolRotate": 0 if side == "LONG" else 180,
                    "symbolSize": 10,
                    "z": 20,
                    "label": {"show": False},
                    "itemStyle": {
                        "color": settings.colors.down
                        if side == "SHORT"
                        else settings.colors.up,
                        "opacity": 1.0,
                        "borderColor": id_color,  # 根据id配置markpoint边框颜色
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
                }
            )
        if tp_time and (tp_time in state.trading_timeaxis):
            mark_points.append(
                {
                    "name": f"TP#{dec_id}",
                    "coord": [tp_time, _y_at_hhmm(tp_time)],
                    "symbol": "triangle",
                    "symbolRotate": 0 if side == "SHORT" else 180,
                    "symbolSize": 10,
                    "z": 30,
                    "label": {"show": False},
                    "itemStyle": {
                        "color": settings.colors.down
                        if side == "LONG"
                        else settings.colors.up,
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
                }
            )

    # stack vertically
    groups = defaultdict(list)
    for p in mark_points:
        t = (p.get("coord") or ["", None])[0]
        if t:
            groups[t].append(p)

    def _order_key(p: Dict[str, Any]) -> tuple:
        meta = p.get("meta") or {}
        dec_id = int(meta.get("dec_id", 0))
        kind = str(meta.get("kind", ""))
        kind_rank = 0 if kind == "OPEN" else 1
        return (dec_id, kind_rank)

    dy_step = 14
    for _, pts in groups.items():
        if len(pts) <= 1:
            continue
        pts.sort(key=_order_key)
        base_dy = -dy_step * (len(pts) - 1) / 2.0
        for i, p in enumerate(pts):
            dy = int(round(base_dy + i * dy_step))
            p["symbolOffset"] = [0, dy]
            p.setdefault("label", {})
            p["label"]["offset"] = [0, dy - 10]

    return mark_points


# --- UI 组件构建器 ---


def refresh_strategy_decisions(
    sname: str, payload_market: Dict[str, Any], strategy_ui: Dict[str, Any]
) -> None:
    """
    全量更新 UI 中的策略运行状态展示。
    1. Decision Blocks: 以小卡片形式展示每个交易指令（包含方向、盈亏、状态）。
    2. Abnormal Table: 如果存在状态为 ABNORMAL 的交易，则显示详细的数据表格。
    """

    def _fmt_ts(ts: Any) -> str:
        if not ts:
            return "-"
        return str(ts).replace("T", " ")

    def _fmt_cell(v: Any) -> Any:
        if v is None:
            return "-"
        if isinstance(v, str):
            if "-" in v and ":" in v:
                return v.replace("T", " ")
            return v
        if isinstance(v, float):
            return f"{v:.2f}"
        return v

    ui_ref = strategy_ui[sname]
    container = ui_ref["decisions_container"]
    decisions = payload_market.get("decisions") or []
    container.clear()

    with container:
        for d in decisions:
            dec_id = int(d.get("dec_id", 0))
            direction = str(d.get("direction", "")).upper()
            planned_vol = int(d.get("planned_vol", 0))
            traded_vol = int(d.get("traded_vol", 0))
            open_hhmm = iso_to_hhmm(d.get("open_time"))
            pnl = round(float(d.get("pnl", 0.0)), 2)
            unrealized_pnl = round(float(d.get("unrealized_pnl", 0.0)), 2)
            dec_status = str(d.get("dec_status") or "-").upper()
            is_abnormal = dec_status == "ABNORMAL"
            tp_time = d.get("tp_time")
            tp_vol = int(d.get("tp_vol") or 0)
            tp_status = str(d.get("tp_status") or "-").upper()

            side_cls = "dec-long" if direction == "LONG" else "dec-short"
            abn_cls = " dec-abnormal" if is_abnormal else ""

            with ui.element("div").classes(f"decision-block {side_cls}{abn_cls}"):
                # with ui.tooltip().classes("db-qtip"): #因更新刷新问题以及tooltip显示数据大多无用暂时屏蔽
                # with ui.element("div").classes("db-tip db-mono"):
                #     ui.label(f"{sname}  #{dec_id}{' ✓' if is_tp else ''}").classes(
                #         "db-tip-title"
                #     )
                # with ui.element("div").classes("db-tip-grid"):
                #     ui.label("Direction").classes("db-tip-k")
                #     ui.label(direction or "-").classes("db-tip-v")
                #     ui.label("dec_status").classes("db-tip-k")
                #     ui.label(dec_status).classes("db-tip-v")
                #     ui.label("Planned Vol").classes("db-tip-k")
                #     ui.label(str(planned_vol)).classes("db-tip-v")
                #     ui.label("Traded Vol").classes("db-tip-k")
                #     ui.label(str(traded_vol)).classes("db-tip-v")
                #     ui.label("Open Time").classes("db-tip-k")
                #     ui.label(_fmt_ts(d.get("open_time"))).classes("db-tip-v")
                #     ui.label("TP Time").classes("db-tip-k")
                #     ui.label(_fmt_ts(tp_time)).classes("db-tip-v")
                #     ui.label("PnL").classes("db-tip-k")
                #     ui.label(f"{pnl:+.2f}").classes(
                #         f"db-tip-v {pnl_class(pnl)}"
                #     )
                #     ui.label("Unrealized").classes("db-tip-k")
                #     ui.label(f"{unrealized_pnl:+.2f}").classes(
                #         f"db-tip-v {pnl_class(unrealized_pnl)}"
                #     )

                with ui.row().classes("db-id db-mono items-center"):
                    ui.label(f"#{dec_id}")
                    if tp_status == "FULL_TP":
                        ui.label("✓").classes("tp-check")
                    elif tp_status == "PART_TP":
                        ui.label("!").classes("tp-check")

                ui.label(open_hhmm).classes("db-open db-mono")
                ui.label(f"{traded_vol}/{planned_vol} lots").classes("db-vol db-mono")
                ui.label(f"{pnl:+.2f}").classes(f"db-pnl db-mono {pnl_class(pnl)}")

    # abnormal table
    wrapper = ui_ref.get("abnormal_wrapper")
    table = ui_ref.get("abnormal_table")
    if wrapper is None or table is None:
        return

    abnormal_ids = set(payload_market.get("abnormal_decs") or [])
    abnormal_decisions = [
        d for d in decisions if int(d.get("dec_id", 0)) in abnormal_ids
    ]

    if not abnormal_decisions:
        wrapper.visible = False
        table.rows = []
        table.update()
        return

    wrapper.visible = True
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
                "sortable": (
                    k
                    in (
                        "dec_id",
                        "open_time",
                        "tp_time",
                        "tp_vol",
                        "open_price",
                        "pnl",
                        "unrealized_pnl",
                        "planned_vol",
                        "traded_vol",
                        "dec_status",
                        "tp_status",
                        "direction",
                    )
                ),
            }
            for k in keys
        ]

    table.rows = [{k: _fmt_cell(d.get(k)) for k in keys} for d in abnormal_decisions]
    table.rows.sort(key=lambda r: int(r.get("dec_id", 0)))
    table.update()
