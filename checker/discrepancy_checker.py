"""
差异检测引擎
"""

from datetime import timedelta
from typing import List, Dict, Any, Optional, Tuple

from models.anesthesia_event import AnesEvent
from models.anesthesia_record import AnesCase, CrossCheckResult, Discrepancy
from state_machine import AnesStateMachine


class DiscrepancyChecker:
    """差异检测引擎"""

    def __init__(self, config: Optional[Dict] = None):
        """
        初始化

        Args:
            config: 配置字典
        """
        self._config = config or {}
        self._time_tolerance = timedelta(
            seconds=self._config.get("time_mismatch_threshold_seconds", 300)
        )
        self._phase_gap_threshold = timedelta(
            minutes=self._config.get("phase_gap_threshold_minutes", 10)
        )

    def check_device_missing_in_record(
        self,
        device_events: List[AnesEvent],
        record_events: List[AnesEvent],
        aligned_pairs: List[Tuple[AnesEvent, Optional[AnesEvent]]]
    ) -> List[Discrepancy]:
        """
        检测设备日志有但手麻记录缺失的事件

        Args:
            device_events: 设备事件列表
            record_events: 手麻记录事件列表
            aligned_pairs: 对齐的事件对

        Returns:
            差异列表
        """
        discrepancies = []

        # 已匹配的事件ID
        matched_indices = set()
        for dev_event, rec_event in aligned_pairs:
            if rec_event is not None:
                # 找到对应的record event index
                for i, re in enumerate(record_events):
                    if re == rec_event:
                        matched_indices.add(i)
                        break

        # 找出未匹配的事件
        for i, dev_event in enumerate(device_events):
            if aligned_pairs[i][1] is None:
                # 设备事件未匹配
                desc = f"设备日志在 {dev_event.event_time.strftime('%Y-%m-%d %H:%M')} 记录了 '{dev_event.event_type}' 事件，但手麻系统中无对应记录"
                discrepancies.append(Discrepancy(
                    discrepancy_type="MISSING_IN_RECORD",
                    description=desc,
                    device_event=dev_event.to_dict() if hasattr(dev_event, 'to_dict') else {"event_type": dev_event.event_type, "event_time": dev_event.event_time.isoformat()},
                    severity="warning"
                ))

        return discrepancies

    def check_record_missing_in_device(
        self,
        device_events: List[AnesEvent],
        record_events: List[AnesEvent],
        aligned_pairs: List[Tuple[AnesEvent, Optional[AnesEvent]]]
    ) -> List[Discrepancy]:
        """
        检测手麻记录有但设备日志缺失的事件

        Args:
            device_events: 设备事件列表
            record_events: 手麻记录事件列表
            aligned_pairs: 对齐的事件对

        Returns:
            差异列表
        """
        discrepancies = []

        # 已匹配的事件
        matched_record_events = set()
        for dev_event, rec_event in aligned_pairs:
            if rec_event is not None:
                matched_record_events.add(id(rec_event))

        # 找出未匹配的事件
        for rec_event in record_events:
            if id(rec_event) not in matched_record_events:
                desc = f"手麻记录中 {rec_event.event_time.strftime('%Y-%m-%d %H:%M')} 有 '{rec_event.event_type}' 记录，但设备日志中未找到对应事件"
                discrepancies.append(Discrepancy(
                    discrepancy_type="MISSING_IN_DEVICE",
                    description=desc,
                    record_event=rec_event.to_dict() if hasattr(rec_event, 'to_dict') else {"event_type": rec_event.event_type, "event_time": rec_event.event_time.isoformat()},
                    severity="warning"
                ))

        return discrepancies

    def check_time_mismatch(
        self,
        aligned_pairs: List[Tuple[AnesEvent, Optional[AnesEvent]]],
        tolerance_seconds: int = 300
    ) -> List[Discrepancy]:
        """
        检测时间不一致超阈值的事件

        Args:
            aligned_pairs: 对齐的事件对
            tolerance_seconds: 时间容差秒数

        Returns:
            差异列表
        """
        discrepancies = []
        tolerance = timedelta(seconds=tolerance_seconds)

        for dev_event, rec_event in aligned_pairs:
            if rec_event is None:
                continue

            # 计算时间差
            time_diff = abs((dev_event.event_time - rec_event.event_time).total_seconds())

            if time_diff > tolerance_seconds:
                desc = f"时间不匹配：设备记录 {dev_event.event_time.strftime('%H:%M')}, 手麻记录 {rec_event.event_time.strftime('%H:%M')}, 相差 {int(time_diff)} 秒"
                severity = "critical" if time_diff > tolerance_seconds * 2 else "warning"
                discrepancies.append(Discrepancy(
                    discrepancy_type="TIME_MISMATCH",
                    description=desc,
                    device_event=dev_event.to_dict() if hasattr(dev_event, 'to_dict') else {"event_time": dev_event.event_time.isoformat()},
                    record_event=rec_event.to_dict() if hasattr(rec_event, 'to_dict') else {"event_time": rec_event.event_time.isoformat()},
                    time_diff_seconds=time_diff,
                    severity=severity
                ))

        return discrepancies

    def check_phase_gaps(
        self,
        state_machine: AnesStateMachine,
        tolerance_minutes: int = 10
    ) -> List[Discrepancy]:
        """
        检测麻醉阶段之间超过阈值的时间间隙

        Args:
            state_machine: 状态机实例
            tolerance_minutes: 容忍的分钟数

        Returns:
            差异列表
        """
        discrepancies = []

        gaps = state_machine.get_phase_gaps()
        for gap in gaps:
            gap_minutes = gap["gap_duration"].total_seconds() / 60
            desc = f"从 {gap['from_phase'].value} 阶段到 {gap['to_phase'].value} 阶段之间存在 {int(gap_minutes)} 分钟的时间间隙，期间无事件记录"
            discrepancies.append(Discrepancy(
                discrepancy_type="PHASE_GAP",
                description=desc,
                severity="warning"
            ))

        return discrepancies

    def generate_cross_check_result(
        self,
        case_id: str,
        missing_in_record: List[Discrepancy],
        missing_in_device: List[Discrepancy],
        time_mismatches: List[Discrepancy],
        phase_gaps: List[Discrepancy]
    ) -> CrossCheckResult:
        """
        生成交叉核验结果

        Args:
            case_id: 病例ID
            missing_in_record: 设备有记录但手麻缺失的差异
            missing_in_device: 手麻有记录但设备缺失的差异
            time_mismatches: 时间不匹配的差异
            phase_gaps: 阶段间隙的差异

        Returns:
            CrossCheckResult 对象
        """
        # 计算总分
        total_issues = len(missing_in_record) + len(missing_in_device) + len(time_mismatches) + len(phase_gaps)

        # 扣分规则
        score = 100.0
        score -= len(missing_in_record) * 5
        score -= len(missing_in_device) * 5
        score -= len(time_mismatches) * 10
        score -= len(phase_gaps) * 8

        # 严重问题额外扣分
        critical_count = sum(1 for d in (
            missing_in_record + missing_in_device + time_mismatches + phase_gaps
        ) if d.severity == "critical")
        score -= critical_count * 15

        score = max(0, min(100, score))

        return CrossCheckResult(
            case_id=case_id,
            missing_in_record=missing_in_record,
            missing_in_device=missing_in_device,
            time_mismatches=time_mismatches,
            phase_gaps=phase_gaps,
            overall_score=score
        )