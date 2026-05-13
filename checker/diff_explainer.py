"""
差异解释生成器
"""

from typing import Optional, Dict, Any

from models.anesthesia_record import Discrepancy


class DiffExplainer:
    """差异解释生成器"""

    def __init__(self):
        pass

    def explain_discrepancy(self, discrepancy: Discrepancy) -> str:
        """
        将差异转为中文描述

        Args:
            discrepancy: 差异对象

        Returns:
            中文描述字符串
        """
        return discrepancy.description

    def explain_missing_device_event(self, event: Dict[str, Any]) -> str:
        """
        解释设备事件缺失

        Args:
            event: 设备事件字典

        Returns:
            中文描述
        """
        event_time = event.get("event_time", "未知时间")
        event_type = event.get("event_type", "未知类型")

        if isinstance(event_time, str):
            # 可能需要格式化
            pass

        return f"设备日志在 {event_time} 记录了一次 {event_type}，但手麻系统中无对应记录"

    def explain_missing_record_event(self, event: Dict[str, Any]) -> str:
        """
        解释手麻记录事件缺失

        Args:
            event: 手麻事件字典

        Returns:
            中文描述
        """
        event_time = event.get("event_time", "未知时间")
        event_type = event.get("event_type", "未知类型")

        return f"手麻记录中 {event_time} 有一次 {event_type}，但设备日志中未找到对应事件"

    def explain_phase_gap(self, gap: Dict[str, Any]) -> str:
        """
        解释阶段间隙

        Args:
            gap: 间隙信息字典

        Returns:
            中文描述
        """
        from_phase = gap.get("from_phase", "未知")
        to_phase = gap.get("to_phase", "未知")
        gap_duration = gap.get("gap_duration")

        if gap_duration:
            minutes = gap_duration.total_seconds() / 60
            return f"从 {from_phase} 到 {to_phase} 之间存在 {int(minutes)} 分钟的时间间隙，期间无设备事件记录"

        return f"从 {from_phase} 到 {to_phase} 之间存在时间间隙" if hasattr(from_phase, 'value') else f"阶段 {from_phase} 到 {to_phase} 之间存在时间间隙"

    def generate_summary(self, discrepancies: list) -> str:
        """
        生成差异汇总描述

        Args:
            discrepancies: 差异列表

        Returns:
            汇总描述
        """
        if not discrepancies:
            return "未发现差异"

        types_count = {}
        for d in discrepancies:
            t = d.discrepancy_type
            types_count[t] = types_count.get(t, 0) + 1

        parts = []
        for t, count in types_count.items():
            type_name = {
                "MISSING_IN_RECORD": "设备有记录但手麻缺失",
                "MISSING_IN_DEVICE": "手麻有记录但设备缺失",
                "TIME_MISMATCH": "时间不匹配",
                "PHASE_GAP": "阶段间隙"
            }.get(t, t)
            parts.append(f"{type_name} {count} 处")

        return "; ".join(parts)