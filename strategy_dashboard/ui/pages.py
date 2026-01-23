from nicegui import ui
from loguru import logger
from ..backend.state import state, state_lock
from ..config.settings import settings
from .components import (
    pnl_class,
    make_chart_options,
    refresh_price_chart,
    refresh_mark_lines,
    refresh_strategy_decisions
)
from .styles import get_styles

def build_header(dm=None):
    """Builds the top HUD bar and returns handles for global metrics and theme toggle."""
    with ui.row().classes("w-full items-center q-pa-md shadow-2 body--dark:bg-grey-9 body--light:bg-white body--light:text-grey-9"):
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
                        lbl_exposure_account = ui.label("0 lots").classes("text-h6 font-mono")
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL PnL(R_PNL,U_PNL)").classes("text-caption text-grey")
                        lbl_total_pnl_account = ui.label("0.00(0.00,0.00)").classes("text-h6 text-bold font-mono")
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL Currency(¥)").classes("text-caption text-grey")
                        lbl_total_currency_account = ui.label("0.00(0.00,0.00)").classes("text-h6 text-bold font-mono")
            
            # STRATEGY 分组
            with ui.column().classes("gap-4"):
                ui.label("STRATEGY").classes("text-h5 text-bold")
                with ui.row().classes("items-center gap-6"):
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL EXPOSURE").classes("text-caption text-grey")
                        lbl_exposure_strategy = ui.label("0 lots").classes("text-h6 font-mono")
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL PnL(R_PNL,U_PNL)").classes("text-caption text-grey")
                        lbl_total_pnl_strategy = ui.label("0.00(0.00,0.00)").classes("text-h6 text-bold font-mono")
                    with ui.column().classes("items-end gap-0"):
                        ui.label("GLOBAL Currency(¥)").classes("text-caption text-grey")
                        lbl_total_currency_strategy = ui.label("0.00(0.00,0.00)").classes("text-h6 text-bold font-mono")

        ui.element("div").classes("flex-grow")

        with ui.row().classes("items-center gap-4"):
            btn_theme = ui.button(icon="dark_mode").props("flat round")
            ui.tooltip("切换深浅模式")

            with ui.column().classes("items-end gap-0"):
                ui.label("LAST UPDATE").classes("text-caption text-grey")
                lbl_last_update = ui.label("-").classes("text-h6 font-mono")

    return {
        "lbl_exposure_account": lbl_exposure_account,
        "lbl_total_pnl_account": lbl_total_pnl_account,
        "lbl_total_currency_account": lbl_total_currency_account,
        "lbl_exposure_strategy": lbl_exposure_strategy,
        "lbl_total_pnl_strategy": lbl_total_pnl_strategy,
        "lbl_total_currency_strategy": lbl_total_currency_strategy,
        "lbl_last_update": lbl_last_update,
        "btn_theme": btn_theme,
    }


def build_charts_section():
    """Builds the IC/IM price charts area."""
    with ui.row().classes("w-full q-mt-md gap-4"):
        with ui.card().classes(
            "flex flex-col flex-1 min-w-0 body--dark:bg-grey-10 body--light:bg-white no-shadow border body--dark:border-gray-800 body--light:border-grey-3"
        ).style("height: 50vh;"):
            ui.label("IC Price").classes("text-caption text-grey q-px-sm q-pt-xs q-mb-none")
            ic_chart = ui.echart(options=make_chart_options("IC")).classes("w-full flex-1")

        with ui.card().classes(
            "flex flex-col flex-1 min-w-0 body--dark:bg-grey-10 body--light:bg-white no-shadow border body--dark:border-gray-800 body--light:border-grey-3"
        ).style("height: 50vh;"):
            ui.label("IM Price").classes("text-caption text-grey q-px-sm q-pt-xs q-mb-none")
            im_chart = ui.echart(options=make_chart_options("IM")).classes("w-full flex-1")

    return ic_chart, im_chart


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
                                    ui.label("EXPOSURE").classes("hud-box-title db-mono")
                                    lbl_exposure_account = ui.label("0.0 lots").classes("hud-box-value db-mono")
                                with ui.element("div").classes("hud-box"):
                                    ui.label("PnL(R_Pnl,U_Pnl)").classes("hud-box-title db-mono")
                                    lbl_total_pnl_account = ui.label("+0.00(+0.00,+0.00)").classes("hud-box-value db-mono")
                                with ui.element("div").classes("hud-box"):
                                    ui.label("CURRENCY(¥)").classes("hud-box-title db-mono")
                                    lbl_total_currency_account = ui.label("+0.00(+0.00,+0.00)").classes("hud-box-value db-mono")
                        
                        with ui.column().classes("gap-4"):
                            ui.label("STRATEGY").classes("text-h5 text-bold")
                            with ui.element("div").classes("strategy-hud"):
                                with ui.element("div").classes("hud-box"):
                                    ui.label("EXPOSURE").classes("hud-box-title db-mono")
                                    lbl_exposure_strategy = ui.label("0.0 lots").classes("hud-box-value db-mono")
                                with ui.element("div").classes("hud-box"):
                                    ui.label("PnL(R_Pnl,U_Pnl)").classes("hud-box-title db-mono")
                                    lbl_total_pnl_strategy = ui.label("+0.00(+0.00,+0.00)").classes("hud-box-value db-mono")
                                with ui.element("div").classes("hud-box"):
                                    ui.label("CURRENCY(¥)").classes("hud-box-title db-mono")
                                    lbl_total_currency_strategy = ui.label("+0.00(+0.00,+0.00)").classes("hud-box-value db-mono")

                        ui.element("div").classes("flex-grow")

                decisions_container = ui.element("div").classes("w-full q-pa-sm decision-grid")
                abn_wrapper = ui.element("div").classes("w-full q-pa-md")
                abn_wrapper.visible = False
                with abn_wrapper:
                    ui.label("ABNORMAL Decisions").classes("text-subtitle2 text-bold db-mono")
                    abnormal_table = ui.table(
                        columns=[
                            {
                                "name": "dec_id",
                                "label": "dec_id",
                                "field": "dec_id",
                                "align": "left",
                                "sortable": True,
                            },
                            {"name": "status", "label": "status", "field": "status", "align": "left"},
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
                    "decisions_container": decisions_container,
                    "abnormal_wrapper": abn_wrapper,
                    "abnormal_table": abnormal_table,
                }
            )

    return strategy_ui


def init_dashboard():
    # 1. Setup Environment // 设置环境
    client = ui.context.client # 获取当前客户端连接
    dm = ui.dark_mode() # 深浅模式切换器
    dm.enable() # 启用深浅模式切换功能
    ui.colors( 
        primary=settings.primary_color, # 主色调
        secondary=settings.secondary_color, # 次色调
        accent=settings.accent_color, # 强调色
    )   
    ui.add_head_html(get_styles()) # 注入自定义样式

    # 2. Build Permanent UI Structure //构建永久UI结构
    header_handles = build_header(dm)
    ic_chart, im_chart = build_charts_section()
    strategy_ui = build_strategy_cards_section()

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

        async with state_lock:
            payload = state.trade_state or {}
            if not payload:
                return

            # Update Header
            header_handles["lbl_last_update"].text = str(payload.get("timestamp") or "-")

            #依据最新的
            global_data = payload.get("global_finace")
            account_data = global_data.get("account_level")
            account_total_pnl = float(account_data.get("total_pnl",0.0))
            account_total_currency = float(account_data.get("total_currency",0.0))
            account_realized_pnl = float(account_data.get("realized_pnl",0.0))
            account_realized_currency = float(account_data.get("realized_currency",0.0))
            account_unrealized_pnl = float(account_data.get("unrealized_pnl",0.0))
            account_unrealized_currency = float(account_data.get("unrealized_currency",0.0))
            account_net_exposure = float(account_data.get("net_exposure",0.0))
            
            strategy_data = global_data.get("strategy_level")
            strategy_total_pnl = float(strategy_data.get("total_pnl",0.0))
            strategy_total_currency = float(strategy_data.get("total_currency",0.0))
            strategy_realized_pnl = float(strategy_data.get("realized_pnl",0.0))
            strategy_realized_currency = float(strategy_data.get("realized_currency",0.0))
            strategy_unrealized_pnl = float(strategy_data.get("unrealized_pnl",0.0))
            strategy_unrealized_currency = float(strategy_data.get("unrealized_currency",0.0))
            strategy_net_exposure = float(strategy_data.get("net_exposure",0.0))

            header_handles["lbl_exposure_account"].text = f"{account_net_exposure} lots"
            header_handles["lbl_total_pnl_account"].text = f"{account_total_pnl:+.2f}({account_realized_pnl:+.2f},{account_unrealized_pnl:+.2f})"
            header_handles["lbl_total_pnl_account"].classes(
                remove="text-green-400 text-red-400",
                add=("text-red-400" if account_total_pnl >= 0 else "text-green-400"),
            )
            header_handles["lbl_total_currency_account"].text = f"{account_total_currency:+.2f}({account_realized_currency:+.2f},{account_unrealized_currency:+.2f})"
            header_handles["lbl_total_currency_account"].classes(
                remove="text-green-400 text-red-400",
                add=("text-red-400" if account_total_currency >= 0 else "text-green-400"),
            )

            header_handles["lbl_exposure_strategy"].text = f"{strategy_net_exposure} lots"
            header_handles["lbl_total_pnl_strategy"].text = f"{strategy_total_pnl:+.2f}({strategy_realized_pnl:+.2f},{strategy_unrealized_pnl:+.2f})"
            header_handles["lbl_total_pnl_strategy"].classes(
                remove="text-green-400 text-red-400",
                add=("text-red-400" if strategy_total_pnl >= 0 else "text-green-400"),
            )
            header_handles["lbl_total_currency_strategy"].text = f"{strategy_total_currency:+.2f}({strategy_realized_currency:+.2f},{strategy_unrealized_currency:+.2f})"
            header_handles["lbl_total_currency_strategy"].classes(
                remove="text-green-400 text-red-400",
                add=("text-red-400" if strategy_total_currency >= 0 else "text-green-400"),
            )

            # Update Strategies TODO: 不要自己定义，来什么更新什么
            for sname in ["IC", "IM"]:
                try:  # try-catch 避免单个策略异常时阻塞
                    market_data = payload.get(f"{sname.lower()}_market")
                    price_queue = market_data.get("price_queue")

                    market_finace_data = market_data.get("market_finace")
                    market_account_data = market_finace_data.get("account_level")
                    market_strategy_data = market_finace_data.get("strategy_level")

                    ui_ref = strategy_ui[sname]

                    market_account_total_pul = float(market_account_data.get("total_pnl", 0.0))
                    market_account_total_cur = float(market_account_data.get("total_currency", 0.0))
                    market_account_realized_pnl = float(market_account_data.get("realized_pnl", 0.0))
                    market_account_realized_cur = float(market_account_data.get("realized_currency", 0.0))
                    market_account_unrealized_pnl = float(market_account_data.get("unrealized_pnl", 0.0))
                    market_account_unrealized_currency = float(market_account_data.get("unrealized_currency", 0.0))
                    market_account_net_exp = float(market_account_data.get("net_exposure", 0.0))

                    market_strategy_total_pul = float(market_strategy_data.get("total_pnl", 0.0))
                    market_strategy_total_cur = float(market_strategy_data.get("total_currency", 0.0))
                    market_strategy_realized_pnl = float(market_strategy_data.get("realized_pnl", 0.0))
                    market_strategy_realized_cur = float(market_strategy_data.get("realized_currency", 0.0))
                    market_strategy_unrealized_pnl = float(market_strategy_data.get("unrealized_pnl", 0.0))
                    market_strategy_unrealized_currency = float(market_strategy_data.get("unrealized_currency", 0.0))
                    market_strategy_net_exp = float(market_strategy_data.get("net_exposure", 0.0))

                    ui_ref["lbl_total_pnl_account"].text = f"{market_account_total_pul:+.2f}({market_account_realized_pnl:+.2f},{market_account_unrealized_pnl:+.2f})"
                    ui_ref["lbl_total_pnl_account"].classes(remove="pnl-pos pnl-neg pnl-zero", add=pnl_class(market_account_total_pul))
                    ui_ref["lbl_total_currency_account"].text = f"{market_account_total_cur:+.2f}({market_account_realized_cur:+.2f},{market_account_unrealized_currency:+.2f})"
                    ui_ref["lbl_total_currency_account"].classes(remove="pnl-pos pnl-neg pnl-zero", add=pnl_class(market_account_total_cur))
                    ui_ref["lbl_exposure_account"].text = f"{market_account_net_exp:g} lots"

                    ui_ref["lbl_total_pnl_strategy"].text = f"{market_strategy_total_pul:+.2f}({market_strategy_realized_pnl:+.2f},{market_strategy_unrealized_pnl:+.2f})"
                    ui_ref["lbl_total_pnl_strategy"].classes(remove="pnl-pos pnl-neg pnl-zero", add=pnl_class(market_strategy_total_pul))
                    ui_ref["lbl_total_currency_strategy"].text = f"{market_strategy_total_cur:+.2f}({market_strategy_realized_cur:+.2f},{market_strategy_unrealized_currency:+.2f})"
                    ui_ref["lbl_total_currency_strategy"].classes(remove="pnl-pos pnl-neg pnl-zero", add=pnl_class(market_strategy_total_cur))
                    ui_ref["lbl_exposure_strategy"].text = f"{market_strategy_net_exp:g} lots"

                    # Update Charts
                    chart = ic_chart if sname == "IC" else im_chart
                    
                    # 为确保辅助线在全天时间轴上可见，将价格数据补齐到时间轴长度
                    full_len = len(state.trading_timeaxis)
                    display_prices = [] if not price_queue else list(price_queue)
                    if len(display_prices) < full_len:
                        display_prices.extend([None] * (full_len - len(display_prices)))
                    
                    chart.options["series"][0]["data"] = display_prices 
                    chart.options["series"][0]["markPoint"]["data"] = (
                        refresh_price_chart(sname, market_data, price_queue)                        
                    )
                    chart.options["series"][0]["markLine"]["data"] = (
                        refresh_mark_lines(market_data)                        
                    )
                    chart.update()
                    # Update Decisions
                    refresh_strategy_decisions(sname, market_data, strategy_ui)
                    
                except Exception as e:
                    print(f"Error updating strategy {sname}: {e}")
                    logger.debug(f"Error updating strategy {sname}: {e}")

    # Trigger refresh based on configuration
    timer = ui.timer(settings.refresh_interval, refresh_ui_only)
    client.on_disconnect(lambda: timer.cancel())
