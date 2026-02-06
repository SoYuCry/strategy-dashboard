import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from loguru import logger


class TradingState:
    def __init__(self):
        # 把锁移到内部，不在外部操作
        self._lock = asyncio.Lock()

        def generate_trading_timeaxis():
            # 包含边界时间 (inclusive)，支持 11:30 和 15:00 的标注
            sessions = [("09:30", "11:30"), ("13:00", "15:00")]
            time_list = []
            for s, e in sessions:
                start_dt = datetime.strptime(s, "%H:%M")
                end_dt = datetime.strptime(e, "%H:%M")
                curr = start_dt
                while curr < end_dt:  # 11：30与15：00没有数据 左闭右开区间
                    time_list.append(curr.strftime("%H:%M"))
                    curr += timedelta(minutes=1)

            return time_list

        self.time_labels = generate_trading_timeaxis()
        self.time_to_idx = {t: i for i, t in enumerate(self.time_labels)}
        # 结构见readme.md/scriber，不绝对限制，留有扩展空间
        self.trade_state: Optional[Dict[str, Any]] = None

    async def update_trade_state(self, payload: Dict[str, Any]):
        """
        供 API Router 调用：封装上锁、数据更新和日志追踪逻辑
        """
        async with self._lock:
            self.trade_state = payload

            ts = payload.get("timestamp", "N/A")
            gpnl = payload.get("global_pnl", 0)
            gex = payload.get("global_exposure", 0)
            # 日志记录放在这里，确保数据更新和日志记录的一致性
            logger.info(
                f"{ts} Received trade_state update: global_pnl={gpnl} global_exposure={gex}"
            )

    async def get_trade_state(self) -> Optional[Dict[str, Any]]:
        """
        供 UI 文件调用：安全地获取当前数据的快照，避免读取时被修改
        """
        async with self._lock:
            return self.trade_state.copy() if self.trade_state else {}

    def time_to_index(self, t: Optional[str]) -> Optional[int]:
        return self.time_to_idx.get(t) if t else None

    @property
    def trading_timeaxis(self) -> List[str]:
        """供 ECharts 使用的横坐标标签列表"""
        return self.time_labels


state = TradingState()
# state_lock = asyncio.Lock()  # 锁已内置于 TradingState 类中
