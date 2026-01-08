from fastapi import Body, APIRouter, Header, HTTPException
from fastapi.responses import JSONResponse
from loguru import logger
from .state import state, state_lock
from ..config.settings import settings

router = APIRouter()

# acutally is /api/trade_state
@router.post("/trade_state")
async def post_trade_state(
    payload: dict = Body(...),
    x_token: str | None = Header(None, alias="X-Token")
):
    if settings.event_auth_token and x_token != settings.event_auth_token:
        raise HTTPException(status_code=403, detail="Invalid token")

    async with state_lock:
        state.trade_state = payload

    ts = payload.get("timestamp")
    gpnl = payload.get("global_pnl")
    gex = payload.get("global_exposure")
    logger.info(f"[API] Received trade_state update: ts={ts} global_pnl={gpnl} global_exposure={gex}")
    logger.debug(payload)
    return JSONResponse(content={"ok": True}, status_code=200)
