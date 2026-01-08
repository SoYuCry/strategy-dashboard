from ..config.settings import settings

def get_styles() -> str:
    """
    返回全局 CSS 样式字符串。
    包含：
    - 交易指令块 (decision-block) 的布局与动画
    - 盈亏颜色 (pnl-pos/neg)
    - 策略 HUD 信息栏样式
    - 悬浮提示框 (tooltip) 的自定义样式
    """
    return f"""
    <style>
    .decision-block{{position:relative;height:56px;border-radius:6px;background:rgba(120,120,120,0.1);border:2px solid #666;padding:4px 8px;overflow:hidden;}}
    .decision-block.dec-abnormal{{background: rgba(255, 152, 0, 0.18);box-shadow: 0 6px 16px rgba(255, 152, 0, 0.22);}}
    .decision-grid{{display:grid;grid-template-columns:repeat(auto-fill, minmax(120px, 1fr));gap:8px;}}
    .dec-long{{border-color:{settings.colors.up}!important;}}
    .dec-short{{border-color:{settings.colors.down}!important;}}
    .db-mono{{font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono","Courier New",monospace; white-space: nowrap;}}
    .db-id{{position:absolute;left:8px;top:4px;font-size:13px;font-weight:900;}}
    .db-open{{position:absolute;right:8px;top:4px;font-size:11px;opacity: 0.8;}}
    .db-vol{{position:absolute;left:8px;bottom:4px;font-size:11px;opacity: 0.8;}}
    .db-pnl{{position:absolute;right:8px;bottom:4px;font-size:14px;font-weight:900;}}
    .strategy-hud{{display:flex;align-items:flex-end;gap:28px;}}
    .body--dark .db-id {{ color: #f2f2f2; }}
    .body--light .db-id {{ color: #333; }}
    .body--dark .db-open, .body--dark .db-vol {{ color: #cfcfcf; }}
    .body--light .db-open, .body--light .db-vol {{ color: #666; }}
    .hud-box-title{{font-size:12px;letter-spacing:1px;opacity: 0.6;}}
    .hud-box-value{{font-size:28px;line-height:28px;font-weight:900;color:inherit;}}
    .pnl-pos{{color:{settings.colors.up}!important;}}
    .pnl-neg{{color:{settings.colors.down}!important;}}
    .pnl-zero{{opacity: 0.8!important;}}
    .tp-check{{margin-left:6px;font-size:12px;font-weight:900;color:rgba(255,255,255,0.70);line-height:1;}}
    .db-qtip,.db-qtip .q-tooltip,.db-qtip .q-tooltip__content{{background:transparent!important;padding:0!important;margin:0!important;border:none!important;box-shadow:none!important;border-radius:0!important;filter:none!important;}}
    .db-tip{{min-width:220px;max-width:340px;padding:10px 12px;border-radius:10px;background:rgba(120,120,120);border:none;box-shadow:0 4px 10px rgba(0,0,0,0.22);}}
    .db-tip-title{{font-size:12px;font-weight:900;color:rgba(255,255,255,0.92);margin-bottom:6px;}}
    .db-tip-grid{{display:grid;grid-template-columns:auto 1fr;gap:6px 10px;align-items:baseline;}}
    .db-tip-k{{font-size:11px;letter-spacing:.6px;color:rgba(255,255,255,0.65);white-space:nowrap;}}
    .db-tip-v{{font-size:12px;color:rgba(255,255,255,0.92);text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}}
    .body--dark .db-tip-title {{ color: {settings.colors.chart_line}; }}
    .body--light .db-tip-title {{ color: #1976d2; }}
    .body--dark .db-tip-v {{ color: #f2f2f2; }}
    .body--light .db-tip-v {{ color: #333; }}
    </style>
    """

