import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta


class TradingState:
    def __init__(self):
        def generate_trading_timeaxis():
            # 包含边界时间 (inclusive)，支持 11:30 和 15:00 的标注
            sessions = [("09:30", "11:30"), ("13:00", "15:00")]
            time_list = []
            for s, e in sessions:
                start_dt = datetime.strptime(s, "%H:%M")
                end_dt = datetime.strptime(e, "%H:%M")
                curr = start_dt
                while curr < end_dt: #去除= 11：30与15：00没有数据 左闭右开区间
                    time_list.append(curr.strftime("%H:%M"))
                    curr += timedelta(minutes=1)
                    
            return time_list

        self.time_labels = generate_trading_timeaxis()
        self.time_to_idx = {t: i for i, t in enumerate(self.time_labels)}
        # 结构见readme.md/scriber，不绝对限制，留有扩展空间
        self.trade_state: Optional[Dict[str, Any]] = None

    def time_to_index(self, t: Optional[str]) -> Optional[int]:
        return self.time_to_idx.get(t) if t else None

    @property
    def trading_timeaxis(self) -> List[str]:
        """供 ECharts 使用的横坐标标签列表"""
        return self.time_labels

state = TradingState()
state_lock = asyncio.Lock()
