"""
麻醉阶段状态机引擎
实现麻醉阶段的自动识别和状态转换
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Optional, Tuple, Dict


class AnesthesiaPhase(Enum):
    """麻醉阶段枚举"""
    PRE_INDUCTION = "pre_induction"      # 诱导前准备
    INDUCTION = "induction"              # 诱导阶段
    INTUBATED = "intubated"              # 插管后
    MAINTENANCE = "maintenance"          # 麻醉维持
    EMERGENCE = "emergence"              # 苏醒阶段
    EXTUBATED = "extubated"              # 拔管后
    POST_ANESTHESIA = "post_anesthesia"  # 术后


# 事件类型到阶段的映射
EVENT_TO_PHASE_TRANSITION = {
    # 事件类型: (触发前阶段, 触发后阶段)
    "INDUCTION_START": (AnesthesiaPhase.PRE_INDUCTION, AnesthesiaPhase.INDUCTION),
    "INTUBATION": (AnesthesiaPhase.INDUCTION, AnesthesiaPhase.INTUBATED),
    "ANEST_START": (AnesthesiaPhase.INTUBATED, AnesthesiaPhase.MAINTENANCE),
    "ANESTHESIA_START": (AnesthesiaPhase.INTUBATED, AnesthesiaPhase.MAINTENANCE),
    "MAINTENANCE_START": (AnesthesiaPhase.INTUBATED, AnesthesiaPhase.MAINTENANCE),
    "EMERGENCE_START": (AnesthesiaPhase.MAINTENANCE, AnesthesiaPhase.EMERGENCE),
    "EXTUBATION": (AnesthesiaPhase.EMERGENCE, AnesthesiaPhase.EXTUBATED),
    "ANEST_END": (AnesthesiaPhase.EXTUBATED, AnesthesiaPhase.POST_ANESTHESIA),
    "ANESTHESIA_END": (AnesthesiaPhase.EXTUBATED, AnesthesiaPhase.POST_ANESTHESIA),
}

# 关键事件类型列表
CRITICAL_EVENTS = [
    "INDUCTION_START", "INTUBATION", "ANEST_START", "ANESTHESIA_START",
    "MAINTENANCE_START", "EMERGENCE_START", "EXTUBATION", "ANEST_END",
    "ANESTHESIA_END", "ANEST_START", "ANEST_END"
]


@dataclass
class PhaseTransition:
    """阶段转换记录"""
    from_phase: AnesthesiaPhase
    to_phase: AnesthesiaPhase
    event_type: str
    event_time: datetime


@dataclass
class PhaseInfo:
    """阶段信息"""
    phase: AnesthesiaPhase
    start_time: datetime
    end_time: Optional[datetime] = None
    events: List[str] = field(default_factory=list)


class AnesStateMachine:
    """麻醉阶段状态机"""

    def __init__(self, config: Optional[Dict] = None):
        """
        初始化状态机

        Args:
            config: 配置字典，包含 phase_gap_threshold_minutes 等
        """
        self._config = config or {}
        self._phase_gap_threshold = timedelta(
            minutes=self._config.get("phase_gap_threshold_minutes", 10)
        )
        self._min_event_interval = timedelta(
            seconds=self._config.get("min_event_interval_seconds", 1)
        )

        self._current_phase = AnesthesiaPhase.PRE_INDUCTION
        self._phase_history: List[PhaseInfo] = []
        self._transitions: List[PhaseTransition] = []
        self._events: List[Tuple[datetime, str]] = []

        # 初始化当前阶段
        self._current_phase_info = PhaseInfo(
            phase=self._current_phase,
            start_time=datetime.now()
        )

    @property
    def current_phase(self) -> AnesthesiaPhase:
        """获取当前阶段"""
        return self._current_phase

    def receive_event(self, event_time: datetime, event_type: str) -> Tuple[AnesthesiaPhase, Optional[PhaseTransition]]:
        """
        接收事件并更新状态

        Args:
            event_time: 事件时间
            event_type: 事件类型

        Returns:
            (新阶段, 转换事件)，若无转换则新阶段与当前相同
        """
        # 记录事件
        self._events.append((event_time, event_type))

        # 检查是否是关键事件
        transition = self._try_transition(event_type, event_time)
        if transition:
            return transition.to_phase, transition

        return self._current_phase, None

    def _try_transition(self, event_type: str, event_time: datetime) -> Optional[PhaseTransition]:
        """
        尝试进行状态转换

        Args:
            event_type: 事件类型
            event_time: 事件时间

        Returns:
            PhaseTransition 或 None
        """
        # 直接转换映射
        if event_type in EVENT_TO_PHASE_TRANSITION:
            expected_from, target_phase = EVENT_TO_PHASE_TRANSITION[event_type]

            # 验证当前阶段是否符合预期
            if self._current_phase == expected_from:
                return self._do_transition(target_phase, event_type, event_time)

        # 尝试推断转换（基于事件类型）
        inferred = self._infer_transition(event_type)
        if inferred and self._current_phase == inferred[0]:
            return self._do_transition(inferred[1], event_type, event_time)

        return None

    def _infer_transition(self, event_type: str) -> Optional[Tuple[AnesthesiaPhase, AnesthesiaPhase]]:
        """
        推断阶段转换

        Args:
            event_type: 事件类型

        Returns:
            (当前阶段, 目标阶段) 或 None
        """
        # 插管相关事件
        if event_type in ["INTUBATION", "INTUBATED", "TUBE_IN", "TUBE_INSERTED"]:
            if self._current_phase in [AnesthesiaPhase.INDUCTION, AnesthesiaPhase.PRE_INDUCTION]:
                return (self._current_phase, AnesthesiaPhase.INTUBATED)

        # 麻醉开始
        if event_type in ["ANEST_START", "ANESTHESIA_START", "ANESTHESIA_BEGIN"]:
            if self._current_phase in [AnesthesiaPhase.INTUBATED]:
                return (self._current_phase, AnesthesiaPhase.MAINTENANCE)

        # 苏醒开始
        if event_type in ["EMERGENCE", "EMERGENCE_START", "WAKE_UP"]:
            if self._current_phase == AnesthesiaPhase.MAINTENANCE:
                return (AnesthesiaPhase.MAINTENANCE, AnesthesiaPhase.EMERGENCE)

        # 拔管
        if event_type in ["EXTUBATION", "EXTUBATED", "TUBE_OUT"]:
            if self._current_phase == AnesthesiaPhase.EMERGENCE:
                return (AnesthesiaPhase.EMERGENCE, AnesthesiaPhase.EXTUBATED)

        # 麻醉结束
        if event_type in ["ANEST_END", "ANESTHESIA_END", "ANESTHESIA_COMPLETE"]:
            if self._current_phase == AnesthesiaPhase.EXTUBATED:
                return (AnesthesiaPhase.EXTUBATED, AnesthesiaPhase.POST_ANESTHESIA)

        return None

    def _do_transition(self, target_phase: AnesthesiaPhase, event_type: str, event_time: datetime) -> PhaseTransition:
        """
        执行状态转换

        Args:
            target_phase: 目标阶段
            event_type: 触发事件
            event_time: 事件时间

        Returns:
            PhaseTransition 对象
        """
        from_phase = self._current_phase

        # 结束当前阶段
        self._current_phase_info.end_time = event_time
        self._phase_history.append(self._current_phase_info)

        # 开始新阶段
        self._current_phase = target_phase
        self._current_phase_info = PhaseInfo(
            phase=target_phase,
            start_time=event_time,
            events=[event_type]
        )

        # 记录转换
        transition = PhaseTransition(
            from_phase=from_phase,
            to_phase=target_phase,
            event_type=event_type,
            event_time=event_time
        )
        self._transitions.append(transition)

        return transition

    def get_current_phase(self) -> AnesthesiaPhase:
        """获取当前阶段"""
        return self._current_phase

    def get_transition_events(self) -> List[PhaseTransition]:
        """获取所有转换事件"""
        return self._transitions.copy()

    def get_phase_duration(self, phase: Optional[AnesthesiaPhase] = None) -> Optional[timedelta]:
        """
        获取指定阶段时长

        Args:
            phase: 阶段，若为 None 则返回当前阶段时长

        Returns:
            时长timedelta，若阶段未结束返回 None
        """
        if phase is None:
            phase = self._current_phase

        if phase == self._current_phase:
            # 当前阶段
            info = self._current_phase_info
            if info.end_time:
                return info.end_time - info.start_time
            return None

        # 历史阶段
        for info in self._phase_history:
            if info.phase == phase and info.end_time:
                return info.end_time - info.start_time

        return None

    def get_all_phase_durations(self) -> Dict[AnesthesiaPhase, Optional[timedelta]]:
        """
        获取所有阶段时长

        Returns:
            阶段 -> 时长的字典
        """
        result = {}

        # 历史阶段
        for info in self._phase_history:
            if info.end_time:
                result[info.phase] = info.end_time - info.start_time
            else:
                result[info.phase] = None

        # 当前阶段
        result[self._current_phase] = self.get_phase_duration()

        return result

    def get_phase_gaps(self) -> List[Dict]:
        """
        检测阶段之间的间隙

        Returns:
            间隙信息列表
        """
        gaps = []

        # 检查历史阶段之间的间隙
        for i in range(len(self._phase_history) - 1):
            current = self._phase_history[i]
            next_phase = self._phase_history[i + 1]

            if current.end_time and next_phase.start_time:
                gap = next_phase.start_time - current.end_time
                if gap > self._phase_gap_threshold:
                    gaps.append({
                        "from_phase": current.phase,
                        "to_phase": next_phase.phase,
                        "gap_duration": gap,
                        "from_end": current.end_time,
                        "to_start": next_phase.start_time
                    })

        # 检查当前阶段与最后阶段之间
        if self._phase_history:
            last_phase = self._phase_history[-1]
            if last_phase.end_time and self._current_phase_info.start_time:
                gap = self._current_phase_info.start_time - last_phase.end_time
                if gap > self._phase_gap_threshold:
                    gaps.append({
                        "from_phase": last_phase.phase,
                        "to_phase": self._current_phase,
                        "gap_duration": gap,
                        "from_end": last_phase.end_time,
                        "to_start": self._current_phase_info.start_time
                    })

        return gaps

    def get_events_summary(self) -> Dict:
        """
        获取事件摘要

        Returns:
            包含阶段、转换、事件数的字典
        """
        return {
            "current_phase": self._current_phase.value,
            "total_events": len(self._events),
            "total_transitions": len(self._transitions),
            "phase_count": len(self._phase_history) + 1,
            "events": [(t.isoformat(), e) for t, e in self._events]
        }

    def reset(self) -> None:
        """重置状态机"""
        self._current_phase = AnesthesiaPhase.PRE_INDUCTION
        self._phase_history.clear()
        self._transitions.clear()
        self._events.clear()
        self._current_phase_info = PhaseInfo(
            phase=self._current_phase,
            start_time=datetime.now()
        )