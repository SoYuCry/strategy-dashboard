from fastapi import Body, APIRouter, Header, HTTPException
from fastapi.responses import JSONResponse
from .state import state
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

    await state.update_trade_state(payload)

    return JSONResponse(content={"ok": True}, status_code=200)
