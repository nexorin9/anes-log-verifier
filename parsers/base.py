"""
麻醉机日志解析器基类
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional


@dataclass
class AnesEvent:
    """麻醉事件数据类"""
    event_time: datetime
    event_type: str  # ANEST_START, ANEST_END, INJECTION, ALARM, etc.
    event_code: str  # 事件代码，如 F1, ALARM, INJ
    raw_text: str    # 原始日志行
    device_id: str   # 设备ID


class AnesLogParser(ABC):
    """麻醉机日志解析器基类"""

    # 常见时间戳格式
    TIMESTAMP_FORMATS = [
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
        "%m/%d/%Y %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%d/%m/%Y %H:%M:%S.%f",
    ]

    def __init__(self):
        self.device_id = "UNKNOWN"

    @abstractmethod
    def _parse_line(self, line: str) -> Optional[AnesEvent]:
        """
        解析单行日志，，子类实现
        返回 None 表示该行不包含有效事件
        """
        pass

    def parse(self, file_path: str) -> List[AnesEvent]:
        """
        解析日志文件

        Args:
            file_path: 日志文件路径

        Returns:
            事件列表
        """
        events = []
        try:
            # 尝试不同编码
            for encoding in ['utf-8', 'gbk', 'gb2312', 'latin-1']:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        for line in f:
                            line = line.strip()
                            if not line:
                                continue
                            event = self._parse_line(line)
                            if event:
                                events.append(event)
                    break
                except UnicodeDecodeError:
                    continue
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
        return events

    def _normalize_timestamp(self, time_str: str) -> Optional[datetime]:
        """
        标准化时间戳字符串为 datetime 对象

        Args:
            time_str: 时间戳字符串

        Returns:
            datetime 对象，解析失败返回 None
        """
        time_str = time_str.strip()

        # 尝试 Unix timestamp
        try:
            if time_str.isdigit():
                return datetime.fromtimestamp(int(time_str))
        except (ValueError, OSError):
            pass

        # 尝试常见格式
        for fmt in self.TIMESTAMP_FORMATS:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                continue

        return None

    def _extract_device_id(self, line: str) -> str:
        """
        从日志行中提取设备ID
        默认实现，子类可覆盖
        """
        return self.device_id
