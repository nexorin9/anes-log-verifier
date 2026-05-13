"""测试麻醉阶段状态机"""

import pytest
from datetime import datetime
from state_machine import AnesStateMachine, AnesthesiaPhase


class TestAnesStateMachine:
    """状态机测试"""

    def setup_method(self):
        self.sm = AnesStateMachine()

    def test_initial_phase(self):
        """测试初始阶段"""
        assert self.sm.current_phase == AnesthesiaPhase.PRE_INDUCTION

    def test_receive_induction_event(self):
        """测试接收诱导事件"""
        event_time = datetime(2026, 5, 5, 8, 30)
        new_phase, transition = self.sm.receive_event(event_time, "INDUCTION_START")
        assert transition is not None
        assert new_phase == AnesthesiaPhase.INDUCTION

    def test_receive_intubation_event(self):
        """测试接收插管事件"""
        event_time = datetime(2026, 5, 5, 8, 30)
        self.sm.receive_event(event_time, "INDUCTION_START")

        event_time = datetime(2026, 5, 5, 8, 35)
        new_phase, transition = self.sm.receive_event(event_time, "INTUBATION")
        assert transition is not None
        assert new_phase == AnesthesiaPhase.INTUBATED

    def test_receive_anest_start_event(self):
        """测试接收麻醉开始事件"""
        event_time = datetime(2026, 5, 5, 8, 30)
        self.sm.receive_event(event_time, "INDUCTION_START")

        event_time = datetime(2026, 5, 5, 8, 35)
        self.sm.receive_event(event_time, "INTUBATION")

        event_time = datetime(2026, 5, 5, 8, 40)
        new_phase, transition = self.sm.receive_event(event_time, "ANEST_START")
        assert transition is not None
        assert new_phase == AnesthesiaPhase.MAINTENANCE

    def test_receive_emergence_event(self):
        """测试接收苏醒事件"""
        event_time = datetime(2026, 5, 5, 8, 30)
        self.sm.receive_event(event_time, "INDUCTION_START")

        event_time = datetime(2026, 5, 5, 8, 35)
        self.sm.receive_event(event_time, "INTUBATION")

        event_time = datetime(2026, 5, 5, 8, 40)
        self.sm.receive_event(event_time, "ANEST_START")

        event_time = datetime(2026, 5, 5, 11, 30)
        new_phase, transition = self.sm.receive_event(event_time, "EMERGENCE_START")
        assert transition is not None
        assert new_phase == AnesthesiaPhase.EMERGENCE

    def test_receive_extubation_event(self):
        """测试接收拔管事件"""
        event_time = datetime(2026, 5, 5, 8, 30)
        self.sm.receive_event(event_time, "INDUCTION_START")

        event_time = datetime(2026, 5, 5, 8, 35)
        self.sm.receive_event(event_time, "INTUBATION")

        event_time = datetime(2026, 5, 5, 8, 40)
        self.sm.receive_event(event_time, "ANEST_START")

        event_time = datetime(2026, 5, 5, 11, 30)
        self.sm.receive_event(event_time, "EMERGENCE_START")

        event_time = datetime(2026, 5, 5, 11, 45)
        new_phase, transition = self.sm.receive_event(event_time, "EXTUBATION")
        assert transition is not None
        assert new_phase == AnesthesiaPhase.EXTUBATED

    def test_receive_anest_end_event(self):
        """测试接收麻醉结束事件"""
        event_time = datetime(2026, 5, 5, 8, 30)
        self.sm.receive_event(event_time, "INDUCTION_START")

        event_time = datetime(2026, 5, 5, 8, 35)
        self.sm.receive_event(event_time, "INTUBATION")

        event_time = datetime(2026, 5, 5, 8, 40)
        self.sm.receive_event(event_time, "ANEST_START")

        event_time = datetime(2026, 5, 5, 11, 30)
        self.sm.receive_event(event_time, "EMERGENCE_START")

        event_time = datetime(2026, 5, 5, 11, 45)
        self.sm.receive_event(event_time, "EXTUBATION")

        event_time = datetime(2026, 5, 5, 11, 50)
        new_phase, transition = self.sm.receive_event(event_time, "ANEST_END")
        assert transition is not None
        assert new_phase == AnesthesiaPhase.POST_ANESTHESIA

    def test_get_transition_events(self):
        """测试获取转换事件列表"""
        event_time = datetime(2026, 5, 5, 8, 30)
        self.sm.receive_event(event_time, "INDUCTION_START")

        transitions = self.sm.get_transition_events()
        assert len(transitions) == 1
        assert transitions[0].from_phase == AnesthesiaPhase.PRE_INDUCTION
        assert transitions[0].to_phase == AnesthesiaPhase.INDUCTION

    def test_reset(self):
        """测试重置状态机"""
        event_time = datetime(2026, 5, 5, 8, 30)
        self.sm.receive_event(event_time, "INDUCTION_START")

        self.sm.reset()
        assert self.sm.current_phase == AnesthesiaPhase.PRE_INDUCTION
        assert len(self.sm.get_transition_events()) == 0

    def test_invalid_transition(self):
        """测试无效转换（事件顺序不对）"""
        event_time = datetime(2026, 5, 5, 8, 35)
        new_phase, transition = self.sm.receive_event(event_time, "EXTUBATION")
        # EXTUBATION 期望 EMERGENCE 阶段，所以不会转换
        assert transition is None
        assert new_phase == AnesthesiaPhase.PRE_INDUCTION

    def test_get_phase_duration(self):
        """测试获取阶段时长"""
        event_time = datetime(2026, 5, 5, 8, 30)
        self.sm.receive_event(event_time, "INDUCTION_START")

        event_time = datetime(2026, 5, 5, 8, 35)
        self.sm.receive_event(event_time, "INTUBATION")

        # 诱导阶段应该已经结束
        duration = self.sm.get_phase_duration(AnesthesiaPhase.INDUCTION)
        assert duration is not None
        assert duration.total_seconds() == 300  # 5分钟

    def test_get_all_phase_durations(self):
        """测试获取所有阶段时长"""
        event_time = datetime(2026, 5, 5, 8, 30)
        self.sm.receive_event(event_time, "INDUCTION_START")

        event_time = datetime(2026, 5, 5, 8, 35)
        self.sm.receive_event(event_time, "INTUBATION")

        durations = self.sm.get_all_phase_durations()
        assert AnesthesiaPhase.INDUCTION in durations
        assert AnesthesiaPhase.INTUBATED in durations