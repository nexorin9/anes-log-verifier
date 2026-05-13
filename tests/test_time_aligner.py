"""测试时间对齐引擎"""

import pytest
from datetime import datetime, timedelta
from alignment.time_aligner import TimeAligner
from models.anesthesia_event import AnesEvent
from models.anesthesia_record import AnesCase


class TestTimeAligner:
    """时间对齐引擎测试"""

    def setup_method(self):
        self.aligner = TimeAligner(tolerance_seconds=300)

    def test_find_nearby_events_exact_match(self):
        """测试精确匹配"""
        event = AnesEvent(
            event_time=datetime(2026, 5, 5, 8, 30),
            event_type="ANEST_START",
            event_code="F1",
            raw_text="test",
            device_id="DEV001"
        )

        candidates = [
            AnesEvent(
                event_time=datetime(2026, 5, 5, 8, 30),
                event_type="ANEST_START",
                event_code="F1",
                raw_text="test",
                device_id="DEV001"
            )
        ]

        matched = self.aligner.find_nearby_events(event, candidates)
        assert matched is not None

    def test_find_nearby_events_within_tolerance(self):
        """测试在容差范围内匹配"""
        event = AnesEvent(
            event_time=datetime(2026, 5, 5, 8, 30),
            event_type="ANEST_START",
            event_code="F1",
            raw_text="test",
            device_id="DEV001"
        )

        candidates = [
            AnesEvent(
                event_time=datetime(2026, 5, 5, 8, 32),  # 2分钟后
                event_type="ANEST_START",
                event_code="F1",
                raw_text="test",
                device_id="DEV001"
            )
        ]

        matched = self.aligner.find_nearby_events(event, candidates)
        assert matched is not None

    def test_find_nearby_events_outside_tolerance(self):
        """测试超出容差范围"""
        event = AnesEvent(
            event_time=datetime(2026, 5, 5, 8, 30),
            event_type="ANEST_START",
            event_code="F1",
            raw_text="test",
            device_id="DEV001"
        )

        candidates = [
            AnesEvent(
                event_time=datetime(2026, 5, 5, 9, 30),  # 1小时后
                event_type="ANEST_START",
                event_code="F1",
                raw_text="test",
                device_id="DEV001"
            )
        ]

        matched = self.aligner.find_nearby_events(event, candidates)
        assert matched is None

    def test_align_device_events_to_record(self):
        """测试设备事件与记录对齐"""
        device_events = [
            AnesEvent(
                event_time=datetime(2026, 5, 5, 8, 30),
                event_type="ANEST_START",
                event_code="F1",
                raw_text="test",
                device_id="DEV001"
            ),
            AnesEvent(
                event_time=datetime(2026, 5, 5, 11, 50),
                event_type="ANEST_END",
                event_code="F2",
                raw_text="test",
                device_id="DEV001"
            )
        ]

        anes_case = AnesCase(
            case_id="TEST001",
            anesthesia_start=datetime(2026, 5, 5, 8, 32),
            anesthesia_end=datetime(2026, 5, 5, 11, 48)
        )

        aligned = self.aligner.align_device_events_to_record(device_events, anes_case)
        assert len(aligned) == 2
        # 第一个事件应该匹配
        assert aligned[0][1] is not None
        # 第二个事件应该匹配
        assert aligned[1][1] is not None

    def test_align_empty_device_events(self):
        """测试空设备事件列表"""
        device_events = []
        anes_case = AnesCase(
            case_id="TEST001",
            anesthesia_start=datetime(2026, 5, 5, 8, 32)
        )

        aligned = self.aligner.align_device_events_to_record(device_events, anes_case)
        assert len(aligned) == 0

    def test_calculate_time_diff(self):
        """测试时间差计算"""
        event1 = AnesEvent(
            event_time=datetime(2026, 5, 5, 8, 30),
            event_type="ANEST_START",
            event_code="F1",
            raw_text="test",
            device_id="DEV001"
        )
        event2 = AnesEvent(
            event_time=datetime(2026, 5, 5, 8, 35),
            event_type="ANEST_START",
            event_code="F1",
            raw_text="test",
            device_id="DEV001"
        )

        diff = self.aligner._calculate_time_diff(event1, event2)
        assert diff == 300  # 5分钟 = 300秒