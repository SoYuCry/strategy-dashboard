import asyncio
import os
import signal
from datetime import datetime

# 使用异步调度器
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from playwright.async_api import async_playwright
from nicegui import ui, app
from loguru import logger

from .backend.router import router as api_router
from .ui.pages import init_dashboard
from .config.settings import settings

LOG_BASE_DIR = "logs/{time:YYYYMMDD}"  # 按天生成文件夹 存放日志


async def take_screenshot_task(label: str = "manual"):
    logger.info(f"🚀 开始执行定时截图任务: {label}")
    browser = None
    try:
        async with async_playwright() as p:
            # 启动无头浏览器
            browser = await p.chromium.launch(headless=True, timeout=30000)
            context = await browser.new_context(
                viewport={"width": 2560, "height": 1600}
            )
            page = await context.new_page()

            url = f"http://localhost:{settings.port}/"

            # 探测服务状态
            success = False
            for attempt in range(10):
                try:
                    # wait_until="networkidle" 确保图表数据加载完成
                    response = await page.goto(
                        url, wait_until="networkidle", timeout=10000
                    )
                    if response and response.status == 200:
                        success = True
                        break
                except Exception:
                    pass
                await asyncio.sleep(2)

            if not success:
                logger.error(f"❌ 截图失败: 无法访问页面 {url}")
                return

            # 给 ECharts 渲染留一点缓冲时间
            await asyncio.sleep(5)

            today_str = datetime.now().strftime("%Y%m%d")
            target_dir = f"logs/{today_str}"

            time_str = datetime.now().strftime("%Y%m%d_%H%M")
            filename = f"{target_dir}/{time_str}_{label}.png"

            await page.screenshot(path=filename, full_page=True)
            logger.info(f"✅ 截图保存成功: {os.path.abspath(filename)}")

            await page.close()
            await context.close()
    except Exception as e:
        logger.error(f"❌ 截图任务异常: {e}")
    finally:
        if browser:
            await browser.close()


def setup_scheduler():
    """在 NiceGUI 启动后配置并启动调度器"""
    scheduler = AsyncIOScheduler()

    # 每天 11:30 (上午收盘)
    scheduler.add_job(
        take_screenshot_task, "cron", hour=11, minute=30, second=5, args=["morning"]
    )

    # 每天 15:00 (全天收盘)
    scheduler.add_job(
        take_screenshot_task, "cron", hour=15, minute=0, second=5, args=["close"]
    )

    # 测试：
    # scheduler.add_job(take_screenshot_task, 'cron', hour=17, minute=13, second=5, args=['test'])

    scheduler.start()


# Include API routes
app.include_router(api_router, prefix="/api")

# 将调度器启动绑定到 NiceGUI 的启动钩子上
app.on_startup(setup_scheduler)


@ui.page("/")
def dashboard():
    init_dashboard()


def main(reload=False):
    logger.add(
        f"{LOG_BASE_DIR}/strategy_dashboard.log",
        rotation="5 MB",
        encoding="utf-8",
        filter=lambda record: record["extra"].get("is_audit_log") is not True,
    )

    logger.add(
        f"{LOG_BASE_DIR}/audit.log",
        level="INFO",
        rotation="5 MB",
        encoding="utf-8",
        filter=lambda record: record["extra"].get("is_audit_log")
        is True,  # 仅接收 payload 日志
    )

    # Windows 下处理 Ctrl+C 信号
    if os.name == "nt":
        signal.signal(signal.SIGINT, signal.SIG_DFL)

    ui.run(
        host="0.0.0.0",
        title=settings.title,
        port=settings.port,
        dark=True,
        reload=reload,
        show=True,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main(settings.reload)
