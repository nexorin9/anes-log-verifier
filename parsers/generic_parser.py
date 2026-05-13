"""
通用麻醉机日志解析器
支持无特定厂商格式的通用日志文件
"""
import re
from datetime import datetime
from typing import List, Optional, Tuple
from .base import AnesLogParser, AnesEvent


class GenericAnesLogParser(AnesLogParser):
    """通用麻醉机日志解析器，使用正则匹配常见格式"""

    # 事件类型关键词映射
    EVENT_KEYWORDS = {
        'ANEST_START': ['麻醉开始', 'ANEST START', 'INDUCTION START', 'ANESTHESIA START'],
        'ANEST_END': ['麻醉结束', 'ANEST END', 'INDUCTION END', 'ANESTHESIA END'],
        'INDUCTION': ['INDUCTION', '诱导', '诱导阶段'],  # 独立的诱导阶段关键词
        'INTUBATION': ['插管', 'INTUBATION', 'INTUBATE', '气管插管'],
        'EXTUBATION': ['拔管', 'EXTUBATION', 'EXTUBATE', '拔除气管'],
        'INJECTION': ['注射', 'INJECTION', 'INJ', '用药', '静注', '追加'],
        'INFUSION': ['输注', 'INFUSION', 'INFUSE', '静脉输注'],
        'ALARM': ['报警', 'ALARM', 'WARNING', '警告', 'ALERT'],
        'RESPIRATION': ['呼吸', 'RESPIR', 'BREATH', '呼吸机'],
        'MONITOR': ['监护', 'MONITOR', '监测'],
    }

    # 事件代码映射
    EVENT_CODE_MAP = {
        'ANEST_START': 'F1',
        'ANEST_END': 'F2',
        'INTUBATION': 'F3',
        'EXTUBATION': 'F4',
        'INJECTION': 'INJ',
        'INFUSION': 'INF',
        'ALARM': 'ALM',
        'RESPIRATION': 'RESP',
        'MONITOR': 'MON',
    }

    # 时间戳正则模式
    TIMESTAMP_PATTERNS = [
        # YYYY-MM-DD HH:MM:SS
        (r'\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}', '%Y-%m-%d %H:%M:%S'),
        # YYYY/MM/DD HH:MM:SS
        (r'\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}', '%Y/%m/%d %H:%M:%S'),
        # DD/MM/YYYY HH:MM:SS
        (r'\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}', '%d/%m/%Y %H:%M:%S'),
        # MM/DD/YYYY HH:MM:SS
        (r'\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}', '%m/%d/%Y %H:%M:%S'),
        # YYYY-MM-DDTHH:MM:SS (ISO 8601)
        (r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', '%Y-%m-%dT%H:%M:%S'),
        # HH:MM:SS only (no date - use today's date)
        (r'\d{2}:\d{2}:\d{2}', '%H:%M:%S'),
        # Unix timestamp (seconds) - 10 digits
        (r'\b1\d{9}\b', 'UNIX'),
        # Unix timestamp (milliseconds) - 13 digits
        (r'\b1\d{12}\b', 'UNIX_MS'),
    ]

    def __init__(self):
        super().__init__()
        self._event_patterns = self._compile_event_patterns()

    def _compile_event_patterns(self) -> re.Pattern:
        """编译事件匹配正则模式"""
        # 匹配事件关键词
        keywords = []
        for event_type, kw_list in self.EVENT_KEYWORDS.items():
            keywords.extend(kw_list)
        keywords_pattern = '|'.join(re.escape(kw) for kw in keywords)

        # 匹配时间戳 + 任意内容 + 事件关键词
        timestamp_group = r'(\d{4}[-/]\d{2}[-/]\d{2}[\sT]\d{2}:\d{2}:\d{2}|\d{2}:\d{2}:\d{2})'
        pattern = rf'{timestamp_group}.*(?:{keywords_pattern})'

        return re.compile(pattern, re.IGNORECASE)

    def can_parse(self, lines) -> bool:
        """
        判断是否可以使用本解析器解析

        Args:
            lines: 文件前几行样本（字符串或字符串列表）

        Returns:
            True 如果文件格式匹配本解析器
        """
        # 支持传入字符串或字符串列表
        if isinstance(lines, str):
            lines = [lines]

        if not lines:
            return False

        # 检查是否包含通用关键词
        generic_indicators = [
            '麻醉', 'ANEST', 'INDUCTION', 'INTUBATION', 'EXTUBATION',
            '注射', 'INJECTION', '用药', '报警', 'ALARM',
            '呼吸', 'RESPIR'
        ]

        for line in lines:
            # 如果有明确的厂商标记，不使用通用解析器
            if any(vendor in line.upper() for vendor in ['OHMEDA', 'DATEX', 'GE ', 'DRAEGER', 'DRAGER', 'PERSEUS']):
                return False

            # 检查是否包含通用事件关键词
            for indicator in generic_indicators:
                if indicator.upper() in line.upper():
                    return True

        return False

    def _parse_line(self, line: str) -> Optional[AnesEvent]:
        """
        解析单行日志

        Args:
            line: 日志行

        Returns:
            AnesEvent 对象，如果行中不包含有效事件则返回 None
        """
        line = line.strip()
        if not line:
            return None

        # 尝试提取时间戳
        timestamp, timestamp_str = self._extract_timestamp(line)
        if not timestamp:
            return None

        # 识别事件类型
        event_type = self._identify_event_type(line)
        if not event_type:
            return None

        # 获取事件代码
        event_code = self.EVENT_CODE_MAP.get(event_type, 'UNK')

        # 提取设备ID（如果有）
        device_id = self._extract_device_id(line)

        return AnesEvent(
            event_time=timestamp,
            event_type=event_type,
            event_code=event_code,
            raw_text=line,
            device_id=device_id
        )

    def _extract_timestamp(self, line: str) -> Tuple[Optional[datetime], str]:
        """
        从日志行中提取时间戳

        Returns:
            (datetime对象, 原始时间戳字符串)
        """
        for pattern, fmt in self.TIMESTAMP_PATTERNS:
            match = re.search(pattern, line)
            if match:
                timestamp_str = match.group(0)
                try:
                    # Unix timestamp (seconds)
                    if fmt == 'UNIX':
                        dt = datetime.fromtimestamp(int(timestamp_str))
                        return dt, timestamp_str
                    # Unix timestamp (milliseconds)
                    elif fmt == 'UNIX_MS':
                        dt = datetime.fromtimestamp(int(timestamp_str) / 1000)
                        return dt, timestamp_str
                    # 如果格式不包含日期（只有时间），使用默认日期
                    elif fmt == '%H:%M:%S':
                        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                        time_parts = timestamp_str.split(':')
                        dt = today.replace(
                            hour=int(time_parts[0]),
                            minute=int(time_parts[1]),
                            second=int(time_parts[2])
                        )
                        return dt, timestamp_str
                    else:
                        dt = datetime.strptime(timestamp_str, fmt)
                        return dt, timestamp_str
                except ValueError:
                    continue

        return None, ''

    def _identify_event_type(self, line: str) -> Optional[str]:
        """
        识别日志行中的事件类型

        Returns:
            事件类型字符串，如果无法识别则返回 None
        """
        line_upper = line.upper()

        # 按优先级检查事件类型
        for event_type, keywords in self.EVENT_KEYWORDS.items():
            for keyword in keywords:
                if keyword.upper() in line_upper:
                    return event_type

        return None

    def _extract_device_id(self, line: str) -> str:
        """
        从日志行中提取设备ID

        默认实现：查找形如 [DEV-001] 或 Device: xxx 的模式
        """
        # 尝试匹配 [DEV-XXX] 模式
        match = re.search(r'\[([A-Za-z0-9_-]+)\]', line)
        if match:
            return match.group(1)

        # 尝试匹配 Device: xxx 模式
        match = re.search(r'[Dd]evice:\s*([^\s,]+)', line)
        if match:
            return match.group(1)

        return self.device_id

    def parse(self, file_path: str) -> List[AnesEvent]:
        """
        解析日志文件

        Args:
            file_path: 日志文件路径

        Returns:
            事件列表
        """
        events = []

        # 尝试不同编码读取文件
        for encoding in ['utf-8', 'gbk', 'gb2312', 'latin-1']:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    for line_num, line in enumerate(f, 1):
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