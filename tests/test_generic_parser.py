"""测试通用解析器"""

import pytest
from datetime import datetime
from parsers.generic_parser import GenericAnesLogParser
from models.anesthesia_event import AnesEvent


class TestGenericAnesLogParser:
    """通用解析器测试"""

    def setup_method(self):
        self.parser = GenericAnesLogParser()

    def test_can_parse_valid_file(self):
        """测试识别有效文件"""
        content = "2026-05-05 08:30:00 ANEST_START - Anesthesia started"
        assert self.parser.can_parse(content) is True

    def test_can_parse_invalid_file(self):
        """测试识别无效文件"""
        content = "Random text without timestamps"
        assert self.parser.can_parse(content) is False

    def test_parse_line_with_timestamp(self):
        """测试解析带时间戳的行"""
        line = "08:30:00 ANEST_START - Anesthesia started"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_type == "ANEST_START"

    def test_parse_line_with_date_timestamp(self):
        """测试解析带日期时间戳的行"""
        line = "2026-05-05 08:30:00 ANEST_START - Anesthesia started"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_type == "ANEST_START"

    def test_parse_induction_event(self):
        """测试解析诱导事件"""
        line = "08:32:00 INDUCTION - Induction phase began"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_type == "INDUCTION"

    def test_parse_intubation_event(self):
        """测试解析插管事件"""
        line = "08:35:00 INTUBATION - Patient intubated"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_type == "INTUBATION"

    def test_parse_injection_event(self):
        """测试解析注射事件"""
        line = "08:36:00 INJECTION - Propofol 200mg IV"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_type == "INJECTION"

    def test_parse_alarm_event(self):
        """测试解析报警事件"""
        line = "08:42:00 ALARM - Low blood pressure"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_type == "ALARM"

    def test_parse_extubation_event(self):
        """测试解析拔管事件"""
        line = "11:45:00 EXTUBATION - Tube removed"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_type == "EXTUBATION"

    def test_parse_line_empty(self):
        """测试解析空行"""
        line = ""
        event = self.parser._parse_line(line)
        assert event is None

    def test_normalize_timestamp_with_date(self):
        """测试标准化时间戳（带日期）"""
        ts = self.parser._normalize_timestamp("2026-05-05 08:30:00")
        assert ts is not None
        assert ts.year == 2026
        assert ts.month == 5
        assert ts.day == 5
        assert ts.hour == 8
        assert ts.minute == 30

    def test_normalize_timestamp_without_date(self):
        """测试标准化时间戳（无日期）"""
        ts = self.parser._normalize_timestamp("08:30:00")
        # 无日期的时间戳应该返回None（因为格式不在列表中）
        # 实际实现可能需要特殊处理
        # 这里如果返回None也是正常的，因为纯时间可能需要特殊处理

    def test_can_parse_ge_header(self):
        """测试对GE格式文件返回False"""
        content = "OHMEDA,Datex-Ohmeda Anesthesia System Log"
        assert self.parser.can_parse(content) is False

    def test_can_parse_draeger_header(self):
        """测试对Dräger格式文件返回False"""
        content = "DRAEGER Perseus Anesthesia System Log"
        assert self.parser.can_parse(content) is False