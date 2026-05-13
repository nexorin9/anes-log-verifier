"""
手麻系统CSV导出读取器
"""

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from models.anesthesia_record import AnesCase
from models.anesthesia_event import AnesEvent


class SurgeryRecordImporter:
    """手麻系统CSV导出读取器"""

    # 常见字段名映射
    FIELD_MAPPINGS = {
        "case_id": ["病例ID", "case_id", "手术编号", "病历号", "门诊号"],
        "patient_id": ["患者ID", "patient_id", "患者编号"],
        "surgery_start": ["手术开始时间", "手术开始", "OPER_START", "手术时间", "开始时间"],
        "surgery_end": ["手术结束时间", "手术结束", "OPER_END"],
        "anesthesia_start": ["麻醉开始时间", "麻醉开始", "ANES_START", "诱导开始"],
        "anesthesia_end": ["麻醉结束时间", "麻醉结束", "ANES_END", "麻醉结束时间"],
        "anesthesia_method": ["麻醉方式", "麻醉方法", "anesthesia_method", "麻醉类型"],
        "anesthesiologist": ["麻醉医师", "主麻", "anesthesiologist", "麻醉医生"],
        "medications": ["用药记录", "用药", "medications", "麻醉用药", "药物"],
    }

    def __init__(self, config: Optional[Dict] = None):
        self._config = config or {}

    def load_csv(self, file_path: str, strict: bool = False) -> List[AnesCase]:
        """
        从CSV文件加载手术记录

        Args:
            file_path: CSV文件路径
            strict: 是否使用严格模式（字段名必须完全匹配）

        Returns:
            AnesCase 列表
        """
        encoding = self.detect_csv_encoding(file_path)
        cases = []

        with open(file_path, 'r', encoding=encoding) as f:
            reader = csv.DictReader(f)
            for row in reader:
                case = self._parse_row(row, strict)
                if case:
                    cases.append(case)

        return cases

    def detect_csv_encoding(self, file_path: str) -> str:
        """
        自动检测CSV文件编码

        Args:
            file_path: 文件路径

        Returns:
            编码名称
        """
        encodings = ['utf-8', 'gbk', 'gb2312', 'gb18030']
        for enc in encodings:
            try:
                with open(file_path, 'r', encoding=enc) as f:
                    f.read(1024)
                return enc
            except UnicodeDecodeError:
                continue
        return 'utf-8'

    def _parse_row(self, row: Dict[str, str], strict: bool) -> Optional[AnesCase]:
        """
        解析CSV行

        Args:
            row: CSV行字典
            strict: 是否严格模式

        Returns:
            AnesCase 或 None
        """
        if not row:
            return None

        # 映射字段
        mapped = self._map_fields(row, strict)
        if not mapped:
            return None

        # 解析日期
        surgery_start = self._parse_datetime(mapped.get("surgery_start"))
        surgery_end = self._parse_datetime(mapped.get("surgery_end"))
        anesthesia_start = self._parse_datetime(mapped.get("anesthesia_start"))
        anesthesia_end = self._parse_datetime(mapped.get("anesthesia_end"))

        # 解析用药记录
        medications = self._parse_medications(mapped.get("medications"))

        return AnesCase(
            case_id=mapped.get("case_id", "UNKNOWN"),
            patient_id=mapped.get("patient_id"),
            surgery_start=surgery_start,
            surgery_end=surgery_end,
            anesthesia_start=anesthesia_start,
            anesthesia_end=anesthesia_end,
            medications=medications,
            anesthesia_method=mapped.get("anesthesia_method"),
            anesthesiologist=mapped.get("anesthesiologist")
        )

    def _map_fields(self, row: Dict[str, str], strict: bool) -> Dict[str, Optional[str]]:
        """
        映射字段名

        Args:
            row: CSV行
            strict: 是否严格模式

        Returns:
            映射后的字段字典
        """
        result = {}
        for target_field, possible_names in self.FIELD_MAPPINGS.items():
            found = False
            for name in possible_names:
                if name in row:
                    result[target_field] = row[name]
                    found = True
                    break
                if not strict:
                    # 模糊匹配
                    for row_key in row.keys():
                        if self._fuzzy_match(name, row_key):
                            result[target_field] = row[row_key]
                            found = True
                            break
                if found:
                    break

        return result

    def _fuzzy_match(self, s1: str, s2: str) -> bool:
        """
        模糊匹配

        Args:
            s1: 字符串1
            s2: 字符串2

        Returns:
            是否匹配
        """
        s1 = s1.lower().strip()
        s2 = s2.lower().strip()
        return s1 in s2 or s2 in s1

    def _parse_datetime(self, value: Optional[str]) -> Optional[datetime]:
        """
        解析日期时间

        Args:
            value: 日期时间字符串

        Returns:
            datetime 或 None
        """
        if not value:
            return None

        value = value.strip()
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S",
            "%d/%m/%Y %H:%M:%S",
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%m/%d/%Y %H:%M:%S",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue

        return None

    def _parse_medications(self, value: Optional[str]) -> List[Dict[str, Any]]:
        """
        解析用药记录

        Args:
            value: 用药记录字符串（可能是JSON或分隔符分隔的文本）

        Returns:
            用药列表
        """
        if not value:
            return []

        value = value.strip()
        if not value:
            return []

        # 尝试JSON格式
        if value.startswith('[') or value.startswith('{'):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                pass

        # 尝试分隔符格式（逗号、分号、换行）
        meds = []
        for part in value.replace(';', '\n').replace('，', '\n').split('\n'):
            part = part.strip()
            if part:
                meds.append({"name": part, "detail": ""})

        return meds