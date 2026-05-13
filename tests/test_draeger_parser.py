"""测试Dräger格式解析器"""

import pytest
from parsers.draeger_parser import DraegerAnesLogParser


class TestDraegerAnesLogParser:
    """Dräger格式解析器测试"""

    def setup_method(self):
        self.parser = DraegerAnesLogParser()

    def test_can_parse_draeger_header(self):
        """测试识别Dräger文件头"""
        content = "DRAEGER Perseus Anesthesia System Log"
        assert self.parser.can_parse(content) is True

    def test_can_parse_draeger_format_line(self):
        """测试识别Dräger格式行"""
        content = "[2026-05-05 08:25:00] RESPI-ON: Ventilator started"
        assert self.parser.can_parse(content) is True

    def test_cannot_parse_ge_content(self):
        """测试不识别GE格式"""
        content = "OHMEDA,Datex-Ohmeda Anesthesia System Log"
        assert self.parser.can_parse(content) is False

    def test_cannot_parse_generic_content(self):
        """测试不识别通用格式"""
        content = "08:30:00 ANEST_START - Anesthesia started"
        assert self.parser.can_parse(content) is False

    def test_parse_respi_on(self):
        """测试解析呼吸机启动"""
        line = "[2026-05-05 08:25:00] RESPI-ON: Ventilator started"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_code == "RESPI-ON"

    def test_parse_intubation(self):
        """测试解析插管"""
        line = "[2026-05-05 08:32:00] INTUBATION: Endotracheal tube placed"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_type == "INTUBATION"

    def test_parse_anesthesia_start(self):
        """测试解析麻醉开始"""
        line = "[2026-05-05 08:35:00] ANEST-START: General anesthesia initiated"
        event = self.parser._parse_line(line)
        assert event is not None

    def test_parse_nra_injection(self):
        """测试解析麻醉剂注入"""
        line = "[2026-05-05 08:36:00] NRA: Propofol 200mg administered"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_code == "NRA"

    def test_parse_alarm_high(self):
        """测试解析高压报警"""
        line = "[2026-05-05 09:00:00] ALARM-HIGH: Airway pressure high"
        event = self.parser._parse_line(line)
        assert event is not None
        assert event.event_code == "ALARM-HIGH"

    def test_parse_extubation(self):
        """测试解析拔管"""
        line = "[2026-05-05 11:40:00] EXTUBATION: Endotracheal tube removed"
        event = self.parser._parse_line(line)
        assert event is not None

    def test_parse_header_line(self):
        """测试解析表头行"""
        line = "DRAEGER Perseus Anesthesia System Log"
        event = self.parser._parse_line(line)
        assert event is None

    def test_parse_empty_line(self):
        """测试解析空行"""
        line = ""
        event = self.parser._parse_line(line)
        assert event is None