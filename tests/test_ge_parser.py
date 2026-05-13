"""测试GE格式解析器"""

import pytest
from parsers.ge_parser import GEAnesLogParser


class TestGEAnesLogParser:
    """GE格式解析器测试"""

    def setup_method(self):
        self.parser = GEAnesLogParser()

    def test_can_parse_ge_header(self):
        """测试识别GE文件头"""
        content = "OHMEDA,Datex-Ohmeda Anesthesia System Log"
        assert self.parser.can_parse(content) is True

    def test_can_parse_csv_content(self):
        """测试识别CSV内容"""
        content = "Timestamp,Event_Code,Value,Status\n2026-05-05 08:30:00,F1,INDUCTION_START,Normal"
        assert self.parser.can_parse(content) is True

    def test_cannot_parse_draeger_content(self):
        """测试不识别Dräger格式"""
        content = "DRAEGER Perseus Anesthesia System Log"
        assert self.parser.can_parse(content) is False

    def test_cannot_parse_generic_content(self):
        """测试不识别通用格式"""
        content = "08:30:00 ANEST_START - Anesthesia started"
        assert self.parser.can_parse(content) is False

    def test_parse_induction_event(self):
        """测试解析诱导开始事件"""
        line = "2026-05-05 08:30:00,F1,INDUCTION_START,Normal"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_code == "F1"

    def test_parse_intubation_event(self):
        """测试解析插管事件"""
        line = "2026-05-05 08:35:00,F2,INTUBATION,Success"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_code == "F2"

    def test_parse_anesthesia_start(self):
        """测试解析麻醉开始"""
        line = "2026-05-05 08:40:00,ANEST_START,ANESTHESIA_BEGIN,Normal"
        event = self.parser._parse_line(line)
        assert event is not None

    def test_parse_injection_event(self):
        """测试解析注射事件"""
        line = "2026-05-05 08:42:00,INJ,PROPOFOL_200mg,Inject"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_code == "INJ"

    def test_parse_alarm_event(self):
        """测试解析报警事件"""
        line = "2026-05-05 09:00:00,ALARM,LOW_PRESSURE,Warning"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_code == "ALARM"

    def test_parse_header_line(self):
        """测试解析表头行"""
        line = "Timestamp,Event_Code,Value,Status"
        event = self.parser._parse_line(line)
        assert event is None  # 表头不应被解析为事件

    def test_parse_empty_line(self):
        """测试解析空行"""
        line = ""
        event = self.parser._parse_line(line)
        assert event is None