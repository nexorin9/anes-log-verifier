"""
麻醉事件时间轴可视化
"""

from typing import List, Optional, Tuple, Dict, Any

from models.anesthesia_event import AnesEvent
from models.anesthesia_record import AnesCase


class TimelineVisualizer:
    """麻醉事件时间轴可视化"""

    def __init__(self, width: int = 120):
        """
        初始化

        Args:
            width: 时间轴宽度（字符数）
        """
        self._width = width

    def render_ascii_timeline(
        self,
        device_events: List[AnesEvent],
        record_events: List[AnesEvent],
        aligned_pairs: List[Tuple[AnesEvent, Optional[AnesEvent]]],
        width: Optional[int] = None
    ) -> str:
        """
        渲染ASCII格式时间轴

        Args:
            device_events: 设备事件列表
            record_events: 手麻记录事件列表
            aligned_pairs: 对齐的事件对
            width: 可选的宽度

        Returns:
            ASCII格式时间轴字符串
        """
        w = width or self._width
        lines = []

        # 时间轴头部
        lines.append("=" * w)
        lines.append("麻醉事件时间轴".center(w))
        lines.append("=" * w)
        lines.append("")

        # 图例
        lines.append("[设备日志] ●  手麻记录: ○  差异点: |")
        lines.append("-" * w)

        # 如果没有事件
        if not device_events and not record_events:
            lines.append("无可用事件数据")
            return "\n".join(lines)

        # 计算时间范围
        all_times = [e.event_time for e in device_events] + [e.event_time for e in record_events]
        if not all_times:
            lines.append("无可用事件数据")
            return "\n".join(lines)

        min_time = min(all_times)
        max_time = max(all_times)
        time_range = (max_time - min_time).total_seconds()
        if time_range == 0:
            time_range = 1

        # 生成时间轴
        for dev_event, rec_event in aligned_pairs:
            pos = int(((dev_event.event_time - min_time).total_seconds() / time_range) * (w - 40))
            event_label = self._truncate_label(f"{dev_event.event_type}", 20)
            has_discrepancy = rec_event is None

            if has_discrepancy:
                marker = "|"
                line = f"{dev_event.event_time.strftime('%H:%M:%S')} {marker} {event_label}"
            else:
                marker = "●"
                line = f"{dev_event.event_time.strftime('%H:%M:%S')} {marker} {event_label}"

            lines.append(line)

            # 如果有匹配的手麻事件，显示时间差
            if rec_event:
                diff = abs((dev_event.event_time - rec_event.event_time).total_seconds())
                if diff > 60:  # 超过1分钟显示
                    lines.append(f"  └─ 手麻记录: {rec_event.event_time.strftime('%H:%M:%S')} (差{diff:.0f}秒)")

        lines.append("-" * w)

        return "\n".join(lines)

    def _truncate_label(self, label: str, max_len: int) -> str:
        """
        截断标签

        Args:
            label: 标签字符串
            max_len: 最大长度

        Returns:
            截断后的标签
        """
        if len(label) <= max_len:
            return label
        return label[:max_len-3] + "..."