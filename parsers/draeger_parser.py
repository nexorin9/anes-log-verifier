"""
Dräger Perseus 麻醉机日志解析器
专门解析 Dräger Perseus 麻醉机的文本格式日志
"""
import re
from datetime import datetime
from typing import List, Optional
from .base import AnesLogParser, AnesEvent


class DraegerAnesLogParser(AnesLogParser):
    """Dräger Perseus 麻醉机日志解析器"""

    # 事件代码映射（Dräger 格式）
    EVENT_CODE_MAP = {
        'RESPI-ON': 'RESPIRATION',      # 呼吸机开启
        'RESPI-OFF': 'RESPIRATION',      # 呼吸机关闭
        'ALARM-HIGH': 'ALARM',           # 高优先级报警
        'ALARM-MED': 'ALARM',            # 中优先级报警
        'ALARM-LOW': 'ALARM',            # 低优先级报警
        'NRA': 'INJECTION',              # 麻醉剂注入
        'NRB': 'INJECTION',              # 麻醉剂注入 (备用通道)
        'INTUB': 'INTUBATION',           # 插管 (缩写)
        'INTUBATION': 'INTUBATION',      # 插管 (全称)
        'EXTUB': 'EXTUBATION',           # 拔管 (缩写)
        'EXTUBATION': 'EXTUBATION',      # 拔管 (全称)
        'INDUCT': 'ANEST_START',         # 诱导开始
        'ANEST-START': 'ANEST_START',    # 麻醉开始 (带 hyphen)
        'ANEST_START': 'ANEST_START',    # 麻醉开始 (带 underscore)
        'ANESTHESIA-START': 'ANEST_START',  # 麻醉开始 (完整)
        'MAINT': 'ANEST_START',          # 维持开始
        'EMERG': 'ANEST_END',            # 苏醒开始
    }

    # Dräger 格式时间戳模式
    DRAEGER_TIMESTAMP_PATTERN = r'(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}|\d{2}\.\d{2}\.\d{4}\s+\d{2}:\d{2}:\d{2})'
    DRAEGER_TIMESTAMP_FORMATS = [
        '%Y-%m-%d %H:%M:%S',
        '%d.%m.%Y %H:%M:%S',
    ]

    def __init__(self):
        super().__init__()
        self.device_id = "DRAEGER-PERSEUS"

    def can_parse(self, lines) -> bool:
        """
        判断是否可以使用本解析器解析

        Args:
            lines: 文件前几行样本（字符串或字符串列表）

        Returns:
            True 如果文件格式匹配 Dräger Perseus
        """
        # 支持传入字符串或字符串列表
        if isinstance(lines, str):
            lines = [lines]

        if not lines:
            return False

        # 检查是否包含 Dräger 标记
        draeger_markers = ['DRAEGER', 'DRAGER', 'PERSEUS', 'MEDIMAT', 'DRAEGER PERSEUS']
        for line in lines:
            for marker in draeger_markers:
                if marker in line.upper():
                    return True

            # 检查是否匹配 Dräger 格式行（[TIMESTAMP] CODE: description）
            if re.search(r'\[\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\]\s*[A-Z]+', line):
                return True

        return False

    def _parse_line(self, line: str) -> Optional[AnesEvent]:
        """
        解析单行 Dräger 日志

        预期格式示例:
        2024-01-15 09:05:30 [RESPI-ON] Respirator activated
        2024-01-15 09:05:35 [NRA] Fentanyl 100mcg
        """
        line = line.strip()
        if not line:
            return None

        # 提取时间戳
        timestamp = self._extract_timestamp(line)
        if not timestamp:
            return None

        # 提取事件代码（在方括号中）
        event_code = self._extract_event_code(line)
        if not event_code:
            return None

        event_type = self.EVENT_CODE_MAP.get(event_code, 'UNKNOWN')

        # 提取设备ID
        device_id = self._extract_device_id(line)

        return AnesEvent(
            event_time=timestamp,
            event_type=event_type,
            event_code=event_code,
            raw_text=line,
            device_id=device_id
        )

    def _extract_timestamp(self, line: str) -> Optional[datetime]:
        """
        从 Dräger 日志行中提取时间戳

        Returns:
            datetime 对象
        """
        for fmt in self.DRAEGER_TIMESTAMP_FORMATS:
            try:
                # 尝试从行首提取时间戳
                match = re.search(self.DRAEGER_TIMESTAMP_PATTERN, line)
                if match:
                    timestamp_str = match.group(0)
                    return datetime.strptime(timestamp_str, fmt)
            except ValueError:
                continue

        return None

    def _extract_event_code(self, line: str) -> Optional[str]:
        """
        从日志行中提取事件代码

        Dräger Perseus 格式: [timestamp] EVENT_CODE: description

        Returns:
            事件代码字符串
        """
        # 首先尝试匹配 ] EVENT_CODE: 格式 (Dräger 标准格式)
        # 例如: [2026-05-05 08:25:00] RESPI-ON: Ventilator started
        match = re.search(r'\]\s*([A-Z][A-Z0-9-]*):', line.upper())
        if match:
            code = match.group(1)
            if code in self.EVENT_CODE_MAP:
                return code
            # 尝试模糊匹配（去掉短横线）
            code_no_hyphen = code.replace('-', '')
            for map_code in self.EVENT_CODE_MAP:
                if map_code.replace('-', '').replace('_', '') == code_no_hyphen:
                    return map_code

        # 尝试查找方括号中的事件代码
        bracketed_contents = re.findall(r'\[([^\]]+)\]', line)

        for content in bracketed_contents:
            content_upper = content.upper().strip()
            # 跳过日期格式 (含有数字和短横线，如 2026-05-05)
            if re.match(r'^\d{2,4}[-./]\d{2}[-./]\d{2,4}', content_upper):
                continue
            # 跳过纯数字或时间格式
            if re.match(r'^[\d\s:.]+$', content_upper):
                continue
            # 必须是包含字母的内容
            if re.search(r'[A-Z]', content_upper):
                # 转换为事件代码格式
                code = content_upper.replace(' ', '-')
                if code in self.EVENT_CODE_MAP:
                    return code
                # 尝试模糊匹配
                code_raw = content_upper.replace('-', '').replace(' ', '')
                for map_code in self.EVENT_CODE_MAP:
                    if map_code.replace('-', '').replace('_', '') == code_raw:
                        return map_code

        return None

    def _extract_device_id(self, line: str) -> str:
        """
        从日志行中提取设备ID

        Dräger 格式通常在行首有设备标识
        """
        # 尝试匹配 Device: xxx 模式
        match = re.search(r'[Dd]evice:\s*([^\s,]+)', line)
        if match:
            return match.group(1)

        # 尝试匹配 DEV-XXX 模式
        match = re.search(r'DEV-([A-Z0-9]+)', line)
        if match:
            return f"DRAEGER-{match.group(1)}"

        return self.device_id

    def parse(self, file_path: str) -> List[AnesEvent]:
        """
        解析 Dräger Perseus 日志文件

        Args:
            file_path: 日志文件路径

        Returns:
            事件列表
        """
        events = []

        for encoding in ['utf-8', 'gbk', 'gb2312', 'latin-1']:
            try:
                with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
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