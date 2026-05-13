"""
时间对齐引擎
"""

from datetime import timedelta, datetime
from typing import List, Optional, Tuple, Dict, Any

from models.anesthesia_event import AnesEvent
from models.anesthesia_record import AnesCase


class TimeAligner:
    """时间对齐引擎"""

    def __init__(self, tolerance_seconds: int = 300):
        """
        初始化

        Args:
            tolerance_seconds: 时间容差（秒），默认5分钟
        """
        self._tolerance = timedelta(seconds=tolerance_seconds)

    def align_device_events_to_record(
        self,
        device_events: List[AnesEvent],
        anes_case: AnesCase,
        tolerance_seconds: Optional[int] = None
    ) -> List[Tuple[AnesEvent, Optional[AnesEvent]]]:
        """
        将设备事件与手麻记录对齐

        Args:
            device_events: 设备事件列表
            anes_case: 手麻记录
            tolerance_seconds: 可选的时间容差（秒）

        Returns:
            对齐的事件对列表 (设备事件, 手麻事件或None)
        """
        tolerance = timedelta(seconds=tolerance_seconds) if tolerance_seconds else self._tolerance

        # 获取手麻记录中的时间点
        record_time_points = self._get_record_time_points(anes_case)

        aligned = []
        for dev_event in device_events:
            matched = self._find_matching_record_event(dev_event, record_time_points, tolerance)
            aligned.append((dev_event, matched))

        return aligned

    def match_events(
        self,
        device_events: List[AnesEvent],
        record_events: List[AnesEvent],
        tolerance_seconds: Optional[int] = None
    ) -> List[Tuple[AnesEvent, Optional[AnesEvent]]]:
        """
        匹配两组事件

        Args:
            device_events: 设备事件列表
            record_events: 手麻系统记录事件列表
            tolerance_seconds: 可选的时间容差

        Returns:
            对齐的事件对列表
        """
        tolerance = timedelta(seconds=tolerance_seconds) if tolerance_seconds else self._tolerance

        aligned = []
        for dev_event in device_events:
            matched = self.find_nearby_events(dev_event, record_events, tolerance)
            aligned.append((dev_event, matched))

        return aligned

    def find_nearby_events(
        self,
        event: AnesEvent,
        candidates: List[AnesEvent],
        tolerance: Optional[timedelta] = None
    ) -> Optional[AnesEvent]:
        """
        在候选事件中找到时间最近的事件

        Args:
            event: 目标事件
            candidates: 候选事件列表
            tolerance: 时间容差

        Returns:
            匹配的手麻事件或None
        """
        tol = tolerance or self._tolerance

        best_match = None
        best_diff = None

        for candidate in candidates:
            diff = abs((event.event_time - candidate.event_time).total_seconds())
            if diff <= tol.total_seconds():
                if best_diff is None or diff < best_diff:
                    best_match = candidate
                    best_diff = diff

        return best_match

    def _get_record_time_points(self, anes_case: AnesCase) -> List[Tuple[Any, datetime, str]]:
        """
        获取手麻记录中的关键时间点

        Returns:
            (事件对象, 时间, 描述) 列表
        """
        points = []

        if anes_case.anesthesia_start:
            points.append((anes_case, anes_case.anesthesia_start, "anesthesia_start"))
        if anes_case.anesthesia_end:
            points.append((anes_case, anes_case.anesthesia_end, "anesthesia_end"))
        if anes_case.surgery_start:
            points.append((anes_case, anes_case.surgery_start, "surgery_start"))
        if anes_case.surgery_end:
            points.append((anes_case, anes_case.surgery_end, "surgery_end"))

        # 添加用药事件
        for med in anes_case.medications:
            if isinstance(med, dict) and 'time' in med:
                try:
                    med_time = datetime.fromisoformat(med['time'])
                    points.append((med, med_time, "medication"))
                except (ValueError, TypeError):
                    pass

        return points

    def _find_matching_record_event(
        self,
        device_event: AnesEvent,
        record_points: List[Tuple[Any, datetime, str]],
        tolerance: timedelta
    ) -> Optional[Any]:
        """
        查找匹配的手麻记录事件

        Args:
            device_event: 设备事件
            record_points: 手麻记录时间点
            tolerance: 时间容差

        Returns:
            匹配的事件或None
        """
        for record_obj, record_time, desc in record_points:
            diff = abs((device_event.event_time - record_time).total_seconds())
            if diff <= tolerance.total_seconds():
                return record_obj

        return None

    def _calculate_time_diff(self, event1: AnesEvent, event2: AnesEvent) -> float:
        """
        计算两个事件的时间差（秒）

        Returns:
            时间差秒数
        """
        return abs((event1.event_time - event2.event_time).total_seconds())