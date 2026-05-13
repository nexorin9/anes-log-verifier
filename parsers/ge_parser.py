"""
GE/Datex-Ohmeda 麻醉机日志解析器
专门解析 GE/Datex-Ohmeda 麻醉机的 CSV 格式日志
"""
import re
import csv
from datetime import datetime
from typing import List, Optional
from io import StringIO
from .base import AnesLogParser, AnesEvent


class GEAnesLogParser(AnesLogParser):
    """GE/Datex-Ohmeda 麻醉机日志解析器"""

    # 事件代码映射（GE 格式）
    EVENT_CODE_MAP = {
        'F1': 'ANEST_START',   # 麻醉开始
        'F2': 'ANEST_END',      # 麻醉结束
        'F3': 'INTUBATION',     # 插管
        'F4': 'EXTUBATION',     # 拔管
        'ALARM': 'ALARM',
        'INJ': 'INJECTION',
        'INF': 'INFUSION',
        'RESP': 'RESPIRATION',
        'MON': 'MONITOR',
    }

    def __init__(self):
        super().__init__()
        self.device_id = "GE-OHMEDA"

    def can_parse(self, lines) -> bool:
        """
        判断是否可以使用本解析器解析

        Args:
            lines: 文件前几行样本（字符串或字符串列表）

        Returns:
            True 如果文件格式匹配 GE/Datex-Ohmeda
        """
        # 支持传入字符串或字符串列表
        if isinstance(lines, str):
            lines = [lines]

        if not lines:
            return False

        # 检查是否包含 GE/Datex-Ohmeda 标记
        ge_markers = ['OHMEDA', 'DATEX', 'GE HEALTHCARE', 'GE-', 'GE_']
        for line in lines:
            for marker in ge_markers:
                if marker in line.upper():
                    return True

            # 检查是否是 CSV 格式（包含典型的 GE CSV 列名）
            csv_markers = ['TIMESTAMP', 'EVENT_CODE', 'EVENT_TIME', 'VALUE', 'STATUS']
            line_upper = line.upper()
            if ',' in line:  # CSV 格式
                # 检查是否包含多数 CSV 标记列
                matched_markers = sum(1 for m in csv_markers if m in line_upper)
                if matched_markers >= 2:
                    return True

        return False

    def _parse_line(self, line: str) -> Optional[AnesEvent]:
        """
        解析单行 CSV 日志

        预期格式: timestamp, event_code, value, device_id
        示例: 2024-01-15 09:05:30, F1, ANESTHESIA START, DEV-001
        """
        line = line.strip()
        if not line:
            return None

        # 尝试解析 CSV 格式
        parts = self._parse_csv_line(line)
        if len(parts) < 2:
            return None

        # 提取时间戳
        timestamp_str = parts[0].strip()
        timestamp = self._normalize_timestamp(timestamp_str)
        if not timestamp:
            return None

        # 提取事件代码
        event_code = parts[1].strip().upper()
        event_type = self.EVENT_CODE_MAP.get(event_code, 'UNKNOWN')

        # 提取设备ID（如果有）
        device_id = self.device_id
        if len(parts) >= 4:
            device_id = parts[3].strip() or device_id

        return AnesEvent(
            event_time=timestamp,
            event_type=event_type,
            event_code=event_code,
            raw_text=line,
            device_id=device_id
        )

    def _parse_csv_line(self, line: str) -> List[str]:
        """
        解析 CSV 行，处理引号和转义

        Returns:
            字段列表
        """
        fields = []
        # 使用 csv reader 解析
        try:
            reader = csv.reader(StringIO(line))
            for row in reader:
                fields = row
                break
        except Exception:
            # 备用：按逗号分割
            fields = line.split(',')

        return fields

    def parse(self, file_path: str) -> List[AnesEvent]:
        """
        解析 GE CSV 日志文件

        Args:
            file_path: 日志文件路径

        Returns:
            事件列表
        """
        events = []

        for encoding in ['utf-8', 'gbk', 'gb2312', 'latin-1']:
            try:
                with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
                    # 跳过表头
                    first_line = f.readline()
                    if not self.can_parse([first_line]):
                        continue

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
                break

        return events