from nicegui import ui, app
from loguru import logger

from .backend.router import router as api_router
from .ui.pages import init_dashboard
from .config.settings import settings

# Include API routes
app.include_router(api_router, prefix="/api")

@ui.page("/")
def dashboard():
    init_dashboard()


def main(reload=False):
    logger.add("strategy_dashboard.log", rotation="5 MB")
    ui.run(
        title=settings.title,
        port=settings.port,
        dark=True, # dark theme by default
        reload=reload, # don't use settings.reload directly when uv script
        show=True,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main(settings.reload)
