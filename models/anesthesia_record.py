"""
麻醉记录数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any

from .anesthesia_event import AnesEvent


@dataclass
class AnesCase:
    """麻醉病例"""
    case_id: str
    patient_id: Optional[str] = None
    surgery_start: Optional[datetime] = None
    surgery_end: Optional[datetime] = None
    anesthesia_start: Optional[datetime] = None
    anesthesia_end: Optional[datetime] = None
    events: List[AnesEvent] = field(default_factory=list)
    medications: List[Dict[str, Any]] = field(default_factory=list)
    anesthesia_method: Optional[str] = None
    anesthesiologist: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "case_id": self.case_id,
            "patient_id": self.patient_id,
            "surgery_start": self.surgery_start.isoformat() if self.surgery_start else None,
            "surgery_end": self.surgery_end.isoformat() if self.surgery_end else None,
            "anesthesia_start": self.anesthesia_start.isoformat() if self.anesthesia_start else None,
            "anesthesia_end": self.anesthesia_end.isoformat() if self.anesthesia_end else None,
            "events": [e.to_dict() for e in self.events],
            "medications": self.medications,
            "anesthesia_method": self.anesthesia_method,
            "anesthesiologist": self.anesthesiologist
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AnesCase":
        """从字典创建"""
        surgery_start = data.get("surgery_start")
        if isinstance(surgery_start, str):
            surgery_start = datetime.fromisoformat(surgery_start)

        surgery_end = data.get("surgery_end")
        if isinstance(surgery_end, str):
            surgery_end = datetime.fromisoformat(surgery_end)

        anesthesia_start = data.get("anesthesia_start")
        if isinstance(anesthesia_start, str):
            anesthesia_start = datetime.fromisoformat(anesthesia_start)

        anesthesia_end = data.get("anesthesia_end")
        if isinstance(anesthesia_end, str):
            anesthesia_end = datetime.fromisoformat(anesthesia_end)

        events = []
        for e in data.get("events", []):
            events.append(AnesEvent.from_dict(e))

        return cls(
            case_id=data.get("case_id", ""),
            patient_id=data.get("patient_id"),
            surgery_start=surgery_start,
            surgery_end=surgery_end,
            anesthesia_start=anesthesia_start,
            anesthesia_end=anesthesia_end,
            events=events,
            medications=data.get("medications", []),
            anesthesia_method=data.get("anesthesia_method"),
            anesthesiologist=data.get("anesthesiologist")
        )


@dataclass
class Discrepancy:
    """差异记录"""
    discrepancy_type: str  # MISSING_IN_RECORD, MISSING_IN_DEVICE, TIME_MISMATCH, PHASE_GAP
    description: str
    device_event: Optional[Dict[str, Any]] = None
    record_event: Optional[Dict[str, Any]] = None
    time_diff_seconds: Optional[float] = None
    severity: str = "warning"  # critical, warning, info

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "discrepancy_type": self.discrepancy_type,
            "description": self.description,
            "device_event": self.device_event,
            "record_event": self.record_event,
            "time_diff_seconds": self.time_diff_seconds,
            "severity": self.severity
        }


@dataclass
class CrossCheckResult:
    """交叉核验结果"""
    case_id: str
    missing_in_record: List[Discrepancy] = field(default_factory=list)
    missing_in_device: List[Discrepancy] = field(default_factory=list)
    time_mismatches: List[Discrepancy] = field(default_factory=list)
    phase_gaps: List[Discrepancy] = field(default_factory=list)
    overall_score: float = 100.0  # 0-100，100表示完全一致

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "case_id": self.case_id,
            "missing_in_record": [d.to_dict() for d in self.missing_in_record],
            "missing_in_device": [d.to_dict() for d in self.missing_in_device],
            "time_mismatches": [d.to_dict() for d in self.time_mismatches],
            "phase_gaps": [d.to_dict() for d in self.phase_gaps],
            "overall_score": self.overall_score
        }

    @property
    def total_discrepancies(self) -> int:
        """总差异数"""
        return (len(self.missing_in_record) +
                len(self.missing_in_device) +
                len(self.time_mismatches) +
                len(self.phase_gaps))

    @property
    def critical_count(self) -> int:
        """严重差异数"""
        return sum(1 for d in (
            self.missing_in_record +
            self.missing_in_device +
            self.time_mismatches +
            self.phase_gaps
        ) if d.severity == "critical")