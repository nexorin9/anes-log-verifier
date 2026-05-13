"""
麻醉事件数据模型
"""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, List, Dict, Any


@dataclass
class AnesEvent:
    """麻醉事件"""
    event_time: datetime
    event_type: str  # ANEST_START, ANEST_END, INJECTION, ALARM, etc.
    event_code: str  # 事件代码，如 F1, ALARM, INJ
    raw_text: str    # 原始日志行
    device_id: str   # 设备ID
    vendor: Optional[str] = None  # 厂商标识

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "event_time": self.event_time.isoformat() if self.event_time else None,
            "event_type": self.event_type,
            "event_code": self.event_code,
            "raw_text": self.raw_text,
            "device_id": self.device_id,
            "vendor": self.vendor
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AnesEvent":
        """从字典创建"""
        event_time = data.get("event_time")
        if isinstance(event_time, str):
            event_time = datetime.fromisoformat(event_time)
        return cls(
            event_time=event_time,
            event_type=data.get("event_type", ""),
            event_code=data.get("event_code", ""),
            raw_text=data.get("raw_text", ""),
            device_id=data.get("device_id", ""),
            vendor=data.get("vendor")
        )