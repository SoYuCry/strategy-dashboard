from nicegui import ui
from loguru import logger
from ..backend.state import state
from ..config.settings import settings
from .components import (
    pnl_class,
    make_chart_options,
    refresh_price_chart,
    refresh_mark_lines,
    refresh_strategy_decisions,
)
from .styles import get_styles

import math


def build_header(dm=None):
    """Builds the top HUD bar and returns handles for global metrics and theme toggle."""
    with ui.row().classes(
        "w-full items-center q-pa-md shadow-2 body--dark:bg-grey-9 body--light:bg-white body--light:text-grey-9"
    ):
        with ui.row().classes("items-center gap-6"):
            ui.icon("monitor_heart", size="32px", color="primary")
            ui.label(settings.title.upper()).classes("text-h5 text-bold")
        with ui.row().classes("items-start gap-12"):  # 改为items-start对齐，增大组间距
            # ACCOUNT 分组
            with ui.column().classes("gap-4"):
                ui.label("ACCOUNT").classes("text-h5 text-bold")
                with ui.row().classes("items-center gap-6"):
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL EXPOSURE").classes("text-caption text-grey")
                        lbl_exposure_account = ui.label("0 lots").classes(
                            "text-h6 font-mono"
                        )
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL PnL").classes("text-caption text-grey")
                        lbl_total_pnl_account = ui.label("0.00").classes(
                            "text-h6 text-bold font-mono"
                        )
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL Currency(¥)").classes("text-caption text-grey")
                        lbl_total_currency_account = ui.label("0.00").classes(
                            "text-h6 text-bold font-mono"
                        )
                    # with ui.column().classes("items-end gap-0"):
                    #     ui.label("MIN Currency(¥)").classes("text-caption text-grey")
                    #     lbl_min_currency_account = ui.label("0.00").classes("text-h6 text-bold font-mono")
                    # with ui.column().classes("items-end gap-0"):
                    #     ui.label("MAX Currency(¥)").classes("text-caption text-grey")
                    #     lbl_max_currency_account = ui.label("0.00").classes("text-h6 text-bold font-mono")

            # STRATEGY 分组
            with ui.column().classes("gap-4"):
                ui.label("STRATEGY").classes("text-h5 text-bold")
                with ui.row().classes("items-center gap-6"):
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL EXPOSURE").classes("text-caption text-grey")
                        lbl_exposure_strategy = ui.label("0 lots").classes(
                            "text-h6 font-mono"
                        )
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL PnL(R,U)").classes("text-caption text-grey")
                        lbl_total_pnl_strategy = ui.label("0.00(0.00,0.00)").classes(
                            "text-h6 text-bold font-mono"
                        )
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL Currency(¥)(R,U)").classes(
                            "text-caption text-grey"
                        )
                        lbl_total_currency_strategy = ui.label(
                            "0.00(0.00,0.00)"
                        ).classes("text-h6 text-bold font-mono")

        ui.element("div").classes("flex-grow")

        with ui.row().classes("items-center gap-4"):
            btn_theme = ui.button(icon="dark_mode").props("flat round")
            ui.tooltip("切换深浅模式")

            with ui.column().classes("items-end gap-0"):
                ui.label("LAST UPDATE").classes("text-caption text-grey")
                lbl_last_update = ui.label("-").classes("text-h6 font-mono")
            with ui.column().classes("items-end gap-0"):
                ui.label("DB UPDATE").classes("text-caption text-grey")
                lbl_db_update = ui.label("-").classes("text-h6 font-mono")

    return {
        "lbl_exposure_account": lbl_exposure_account,
        "lbl_total_pnl_account": lbl_total_pnl_account,
        "lbl_total_currency_account": lbl_total_currency_account,
        "lbl_exposure_strategy": lbl_exposure_strategy,
        "lbl_total_pnl_strategy": lbl_total_pnl_strategy,
        "lbl_total_currency_strategy": lbl_total_currency_strategy,
        # "lbl_min_currency_account": lbl_min_currency_account,
        # "lbl_max_currency_account": lbl_max_currency_account,
        "lbl_last_update": lbl_last_update,
        "lbl_db_update": lbl_db_update,
        "btn_theme": btn_theme,
    }


def build_charts_section():
    with ui.row().classes(
        "w-full q-mt-md gap-4 items-start no-wrap"
    ):  # no-wrap 避免过窄时换行
        with ui.card().classes("w-1/2 no-shadow border").style("min-height: 400px;"):
            ic_title = ui.label("IC Price(30, 0)").classes("text-caption text-grey")
            ic_chart = ui.echart(options=make_chart_options("IC")).classes(
                "w-full flex-1"
            )

        with ui.card().classes("w-1/2 no-shadow border").style("min-height: 400px;"):
            im_title = ui.label("IM Price(30,0)").classes("text-caption text-grey")
            im_chart = ui.echart(options=make_chart_options("IM")).classes(
                "w-full flex-1"
            )
    return ic_chart, im_chart, ic_title, im_title


def build_strategy_cards_section():
    """Builds the strategy cards and returns a dictionary of UI handles."""
    ui.label("STRATEGY CARDS").classes("text-subtitle2 text-grey q-mb-xs")
    container = ui.row().classes("w-full q-mt-md gap-4")

    strategy_ui = {"IC": {}, "IM": {}}

    with container:
        for sname in ["IC", "IM"]:
            with ui.card().classes(
                "flex-1 min-w-0 body--dark:bg-grey-9 body--light:bg-white border-l-4 border-l-grey-7 p-0 shadow-sm"
            ):
                with ui.row().classes("w-full items-center no-wrap q-pa-md gap-4"):
                    ui.label(f"{sname}").classes("text-h5 text-bold")
                    with ui.column().classes("flex-grow gap-4"):
                        with ui.column().classes("gap-4"):
                            ui.label("ACCOUNT").classes("text-h5 text-bold")
                            with ui.element("div").classes("strategy-hud"):
                                with ui.element("div").classes("hud-box"):
                                    ui.label("EXPOSURE").classes(
                                        "hud-box-title db-mono"
                                    )
                                    lbl_exposure_account = ui.label("0.0 lots").classes(
                                        "hud-box-value db-mono"
                                    )
                                with ui.element("div").classes("hud-box"):
                                    ui.label("PnL").classes("hud-box-title db-mono")
                                    lbl_total_pnl_account = ui.label("+0.00").classes(
                                        "hud-box-value db-mono"
                                    )
                                with ui.element("div").classes("hud-box"):
                                    ui.label("CURRENCY(¥)").classes(
                                        "hud-box-title db-mono"
                                    )
                                    lbl_total_currency_account = ui.label(
                                        "+0.00"
                                    ).classes("hud-box-value db-mono")
                                with ui.element("div").classes("hud-box"):
                                    ui.label("MIN CURRENCY(¥)").classes(
                                        "hud-box-title db-mono"
                                    )
                                    lbl_min_currency_account = ui.label(
                                        "+0.00(-)"
                                    ).classes("hud-box-value db-mono")
                                with ui.element("div").classes("hud-box"):
                                    ui.label("MAX CURRENCY(¥)").classes(
                                        "hud-box-title db-mono"
                                    )
                                    lbl_max_currency_account = ui.label(
                                        "+0.00(-)"
                                    ).classes("hud-box-value db-mono")

                        with ui.column().classes("gap-4"):
                            ui.label("STRATEGY").classes("text-h5 text-bold")
                            with ui.element("div").classes("strategy-hud"):
                                with ui.element("div").classes("hud-box"):
                                    ui.label("EXPOSURE").classes(
                                        "hud-box-title db-mono"
                                    )
                                    lbl_exposure_strategy = ui.label(
                                        "0.0 lots"
                                    ).classes("hud-box-value db-mono")
                                with ui.element("div").classes("hud-box"):
                                    ui.label("PnL(R,U)").classes(
                                        "hud-box-title db-mono"
                                    )
                                    lbl_total_pnl_strategy = ui.label(
                                        "+0.00(+0.00,+0.00)"
                                    ).classes("hud-box-value db-mono")
                                with ui.element("div").classes("hud-box"):
                                    ui.label("CURRENCY(¥)(R,U)").classes(
                                        "hud-box-title db-mono"
                                    )
                                    lbl_total_currency_strategy = ui.label(
                                        "+0.00(+0.00,+0.00)"
                                    ).classes("hud-box-value db-mono")

                        ui.element("div").classes("flex-grow")

                decisions_container = ui.element("div").classes(
                    "w-full q-pa-sm decision-grid"
                )
                abn_wrapper = ui.element("div").classes("w-full q-pa-md")
                abn_wrapper.visible = False
                with abn_wrapper:
                    ui.label("ABNORMAL Decisions").classes(
                        "text-subtitle2 text-bold db-mono"
                    )
                    abnormal_table = ui.table(
                        columns=[
                            {
                                "name": "dec_id",
                                "label": "dec_id",
                                "field": "dec_id",
                                "align": "left",
                                "sortable": True,
                            },
                            {
                                "name": "status",
                                "label": "status",
                                "field": "status",
                                "align": "left",
                            },
                        ],
                        rows=[],
                        row_key="dec_id",
                    ).classes("w-full")
                    abnormal_table.props("dense flat bordered wrap-cells dark")

            strategy_ui[sname].update(
                {
                    "lbl_total_pnl_account": lbl_total_pnl_account,
                    "lbl_exposure_account": lbl_exposure_account,
                    "lbl_total_currency_account": lbl_total_currency_account,
                    "lbl_total_pnl_strategy": lbl_total_pnl_strategy,
                    "lbl_exposure_strategy": lbl_exposure_strategy,
                    "lbl_total_currency_strategy": lbl_total_currency_strategy,
                    "lbl_min_currency_account": lbl_min_currency_account,
                    "lbl_max_currency_account": lbl_max_currency_account,
                    "decisions_container": decisions_container,
                    "abnormal_wrapper": abn_wrapper,
                    "abnormal_table": abnormal_table,
                }
            )

    return strategy_ui


def init_dashboard():
    # 1. Setup Environment // 设置环境
    client = ui.context.client  # 获取当前客户端连接
    dm = ui.dark_mode()  # 深浅模式切换器
    dm.enable()  # 启用深浅模式切换功能
    ui.colors(
        primary=settings.primary_color,  # 主色调
        secondary=settings.secondary_color,  # 次色调
        accent=settings.accent_color,  # 强调色
    )
    ui.add_head_html(get_styles())  # 注入自定义样式

    # 2. Build Permanent UI Structure //构建永久UI结构
    header_handles = build_header(dm)
    ic_chart, im_chart, ic_title, im_title = build_charts_section()
    # strategy_ui = build_strategy_cards_section()

    with ui.row().classes("w-full no-wrap items-start gap-4 q-mt-md"):
        # 左侧：策略卡片区域
        with ui.column().classes("flex-grow"):
            strategy_ui = build_strategy_cards_section()

        # 右侧：临时备注输入框
        with ui.column().classes("w-[300px] shrink-0"):
            ui.label("TEMP NOTES").classes("text-subtitle2 text-grey")
            ui.textarea(placeholder="input...").classes(
                "w-full font-mono text-sm"
            ).props("outlined autogrow dark").style(
                "min-height: 400px; background: rgba(255,255,255,0.05);"
            )

    # 3. Define Interactions // 定义交互行为
    def toggle_theme():
        dm.toggle()
        for s in ["IC", "IM"]:
            if s in strategy_ui and "abnormal_table" in strategy_ui[s]:
                strategy_ui[s]["abnormal_table"].props(f"dark={str(dm.value).lower()}")
        ic_chart.update()
        im_chart.update()

    header_handles["btn_theme"].on_click(toggle_theme)

    # 4. Data Refresh Loop
    async def refresh_ui_only():
        if not client.connected:
            return

        # 同步 QTable 暗色模式属性
        is_dark = dm.value
        for s in ["IC", "IM"]:
            if (s in strategy_ui) and ("abnormal_table" in strategy_ui[s]):
                strategy_ui[s]["abnormal_table"].props(f"dark={str(is_dark).lower()}")

        payload = await state.get_trade_state()
        if not payload:
            return

        # Update Header
        header_handles["lbl_last_update"].text = str(payload.get("timestamp") or "-")
        header_handles["lbl_db_update"].text = str(payload.get("db_timestamp") or "-")

        # 依据最新的
        global_data = payload.get("global_finance")
        account_total_pnl = round(float(global_data.get("account_pnl", 0.0)), 2)
        account_total_currency = round(
            float(global_data.get("account_currency", 0.0)), 2
        )
        account_net_exposure = round(
            float(global_data.get("account_net_exposure", 0.0)), 2
        )
        # account_min_currency = round(float(global_data.get("min_currency",0.0)), 2)
        # account_max_currency = round(float(global_data.get("max_currency",0.0)), 2)

        strategy_total_pnl = round(float(global_data.get("total_pnl", 0.0)), 2)
        strategy_total_currency = round(
            float(global_data.get("total_currency", 0.0)), 2
        )
        strategy_realized_pnl = round(float(global_data.get("realized_pnl", 0.0)), 2)
        strategy_realized_currency = round(
            float(global_data.get("realized_currency", 0.0)), 2
        )
        strategy_unrealized_pnl = round(
            float(global_data.get("unrealized_pnl", 0.0)), 2
        )
        strategy_unrealized_currency = round(
            float(global_data.get("unrealized_currency", 0.0)), 2
        )
        strategy_net_exposure = round(float(global_data.get("net_exposure", 0.0)), 2)

        header_handles["lbl_exposure_account"].text = f"{account_net_exposure} lots"
        header_handles["lbl_total_pnl_account"].text = f"{account_total_pnl:+.2f}"
        header_handles["lbl_total_pnl_account"].classes(
            remove="text-green-400 text-red-400",
            add=("text-red-400" if account_total_pnl >= 0 else "text-green-400"),
        )
        header_handles[
            "lbl_total_currency_account"
        ].text = f"{account_total_currency:+.2f}"
        header_handles["lbl_total_currency_account"].classes(
            remove="text-green-400 text-red-400",
            add=("text-red-400" if account_total_currency >= 0 else "text-green-400"),
        )

        header_handles["lbl_exposure_strategy"].text = f"{strategy_net_exposure} lots"
        header_handles[
            "lbl_total_pnl_strategy"
        ].text = f"{strategy_total_pnl:+.2f}({strategy_realized_pnl:+.2f},{strategy_unrealized_pnl:+.2f})"
        header_handles["lbl_total_pnl_strategy"].classes(
            remove="text-green-400 text-red-400",
            add=("text-red-400" if strategy_total_pnl >= 0 else "text-green-400"),
        )
        header_handles[
            "lbl_total_currency_strategy"
        ].text = f"{strategy_total_currency:+.2f}({strategy_realized_currency:+.2f},{strategy_unrealized_currency:+.2f})"
        header_handles["lbl_total_currency_strategy"].classes(
            remove="text-green-400 text-red-400",
            add=("text-red-400" if strategy_total_currency >= 0 else "text-green-400"),
        )

        # header_handles["lbl_min_currency_account"].text = f"{account_min_currency:+.2f}"
        # header_handles["lbl_min_currency_account"].classes(
        #     remove="text-green-400 text-red-400",
        #     add=("text-red-400" if account_min_currency >= 0 else "text-green-400"),
        # )

        # header_handles["lbl_max_currency_account"].text = f"{account_max_currency:+.2f}"
        # header_handles["lbl_max_currency_account"].classes(
        #     remove="text-green-400 text-red-400",
        #     add=("text-red-400" if account_max_currency >= 0 else "text-green-400"),
        # )

        # Update Strategies TODO: 不要自己定义，来什么更新什么
        for sname in ["IC", "IM"]:
            try:  # try-catch 避免单个策略异常时阻塞
                ui_ref = strategy_ui[sname]

                market_data = payload.get(f"{sname.lower()}_market")
                price_queue = market_data.get("price_queue")

                h_lines = market_data.get("h_lines") or []

                # 1. 寻找昨结价 pre_settlement 作为锚点
                anchor_val = None
                for hl in h_lines:
                    if "0.00%" in hl.get("label", ""):
                        anchor_val = float(hl.get("value"))
                        break

                # 2. 收集所有需要“包络”在内的数值
                focus_points = []
                if price_queue:
                    focus_points.extend([p for p in price_queue if p is not None])

                if anchor_val is not None:
                    # 核心逻辑：强制包含锚点上下各 4 个格子 (4 * 30 = 120)
                    focus_points.append(anchor_val - 120)
                    focus_points.append(anchor_val + 120)

                if focus_points:
                    # 3. 计算最终的 Y 轴网格边界
                    p_min, p_max = min(focus_points), max(focus_points)

                    if (p_max - p_min) < 120:  # 最小跨度为 120，避免过于紧凑
                        center = (p_max + p_min) / 2
                        p_min = center - 120
                        p_max = center + 120

                    # 对齐到 30 的倍数
                    grid_min = math.floor(p_min / 30) * 30
                    grid_max = math.ceil(p_max / 30) * 30
                    num_intervals = (grid_max - grid_min) / 30

                    # 4. 计算并应用高度
                    pixel_per_interval = 60  # 每一格 60 像素
                    base_padding = 80  # 基础留白
                    new_height = int(num_intervals * pixel_per_interval + base_padding)

                    chart = ic_chart if sname == "IC" else im_chart
                    # 更新容器高度
                    chart.parent_slot.parent.style(f"height: {new_height}px;")

                    # 同步更新 ECharts 的 yAxis 范围
                    # 直接在 Python 端指定 min/max，覆盖组件里的默认设置
                    chart.options["yAxis"]["min"] = grid_min
                    chart.options["yAxis"]["max"] = grid_max

                market_account_min_currency = round(
                    float(market_data.get("account_min_currency", 0.0)), 2
                )
                market_account_min_time = str(market_data.get("min_touch_time") or "-")
                market_account_max_currency = round(
                    float(market_data.get("account_max_currency", 0.0)), 2
                )
                market_account_max_time = str(market_data.get("max_touch_time") or "-")
                market_finance_data = market_data.get("market_finance")

                market_account_total_pul = round(
                    float(market_finance_data.get("account_pnl", 0.0)), 2
                )
                market_account_total_cur = round(
                    float(market_finance_data.get("account_currency", 0.0)), 2
                )
                market_account_net_exp = round(
                    float(market_finance_data.get("account_net_exposure", 0.0)), 2
                )

                market_strategy_total_pul = round(
                    float(market_finance_data.get("total_pnl", 0.0)), 2
                )
                market_strategy_total_cur = round(
                    float(market_finance_data.get("total_currency", 0.0)), 2
                )
                market_strategy_realized_pnl = round(
                    float(market_finance_data.get("realized_pnl", 0.0)), 2
                )
                market_strategy_realized_cur = round(
                    float(market_finance_data.get("realized_currency", 0.0)), 2
                )
                market_strategy_unrealized_pnl = round(
                    float(market_finance_data.get("unrealized_pnl", 0.0)), 2
                )
                market_strategy_unrealized_currency = round(
                    float(market_finance_data.get("unrealized_currency", 0.0)), 2
                )
                market_strategy_net_exp = round(
                    float(market_finance_data.get("net_exposure", 0.0)), 2
                )

                ui_ref[
                    "lbl_min_currency_account"
                ].text = (
                    f"{market_account_min_currency:+.2f}({market_account_min_time})"
                )
                ui_ref["lbl_min_currency_account"].classes(
                    remove="pnl-pos pnl-neg pnl-zero",
                    add=pnl_class(market_account_min_currency),
                )
                ui_ref[
                    "lbl_max_currency_account"
                ].text = (
                    f"{market_account_max_currency:+.2f}({market_account_max_time})"
                )
                ui_ref["lbl_max_currency_account"].classes(
                    remove="pnl-pos pnl-neg pnl-zero",
                    add=pnl_class(market_account_max_currency),
                )

                ui_ref[
                    "lbl_total_pnl_account"
                ].text = f"{market_account_total_pul:+.2f}"
                ui_ref["lbl_total_pnl_account"].classes(
                    remove="pnl-pos pnl-neg pnl-zero",
                    add=pnl_class(market_account_total_pul),
                )
                ui_ref[
                    "lbl_total_currency_account"
                ].text = f"{market_account_total_cur:+.2f}"
                ui_ref["lbl_total_currency_account"].classes(
                    remove="pnl-pos pnl-neg pnl-zero",
                    add=pnl_class(market_account_total_cur),
                )
                ui_ref["lbl_exposure_account"].text = f"{market_account_net_exp:g} lots"

                ui_ref[
                    "lbl_total_pnl_strategy"
                ].text = f"{market_strategy_total_pul:+.2f}({market_strategy_realized_pnl:+.2f},{market_strategy_unrealized_pnl:+.2f})"
                ui_ref["lbl_total_pnl_strategy"].classes(
                    remove="pnl-pos pnl-neg pnl-zero",
                    add=pnl_class(market_strategy_total_pul),
                )
                ui_ref[
                    "lbl_total_currency_strategy"
                ].text = f"{market_strategy_total_cur:+.2f}({market_strategy_realized_cur:+.2f},{market_strategy_unrealized_currency:+.2f})"
                ui_ref["lbl_total_currency_strategy"].classes(
                    remove="pnl-pos pnl-neg pnl-zero",
                    add=pnl_class(market_strategy_total_cur),
                )
                ui_ref[
                    "lbl_exposure_strategy"
                ].text = f"{market_strategy_net_exp:g} lots"

                if sname == "IC":
                    ic_val = abs(market_strategy_net_exp) * 200 * 30
                    ic_title.set_text(f"IC Price(30, {int(ic_val)})")
                elif sname == "IM":
                    im_val = abs(market_strategy_net_exp) * 200 * 30
                    im_title.set_text(f"IM Price(30, {int(im_val)})")

                # Update Charts
                chart = ic_chart if sname == "IC" else im_chart

                # 为确保辅助线在全天时间轴上可见，将价格数据补齐到时间轴长度
                full_len = len(state.trading_timeaxis)
                display_prices = [] if not price_queue else list(price_queue)
                pcp = float(market_data.get("price_change_pct", 0.0))

                if pcp is not None:
                    label_format = f"{{c}}\n({pcp:+.2f}%)"
                else:
                    label_format = "{c}"
                base_color = settings.colors.up if pcp >= 0 else settings.colors.down
                try:
                    h = base_color.lstrip("#")
                    r, g, b = tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))
                    bg_color = f"rgba({r}, {g}, {b}, 0.3)"
                except Exception:
                    bg_color = base_color
                if len(display_prices) < full_len:
                    display_prices.extend([None] * (full_len - len(display_prices)))

                chart.options["series"][0]["data"] = display_prices
                chart.options["series"][0]["endLabel"].update(
                    {"formatter": label_format, "backgroundColor": bg_color}
                )
                chart.options["series"][0]["markPoint"]["data"] = refresh_price_chart(
                    sname, market_data, price_queue
                )
                chart.options["series"][0]["markLine"]["data"] = refresh_mark_lines(
                    market_data
                )
                chart.update()
                # Update Decisions
                refresh_strategy_decisions(sname, market_data, strategy_ui)

            except Exception as e:
                print(f"Error updating strategy {sname}: {e}")
                logger.error(f"Error updating strategy {sname}: {e}")

    # Trigger refresh based on configuration
    timer = ui.timer(settings.refresh_interval, refresh_ui_only)
    client.on_disconnect(lambda: timer.cancel())
