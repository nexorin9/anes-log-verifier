"""
配置管理模块
负责加载和管理系统配置
"""

import os
import yaml
from typing import Any, Dict, List, Optional
from pathlib import Path


class Config:
    """配置管理类"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置

        Args:
            config_path: 配置文件路径，默认为 config.yaml
        """
        self._config_path = config_path or self._get_default_config_path()
        self._config: Dict[str, Any] = {}
        self._load_config()

    def _get_default_config_path(self) -> str:
        """获取默认配置文件路径"""
        return os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "config.yaml"
        )

    def _load_config(self) -> None:
        """加载配置文件"""
        if not os.path.exists(self._config_path):
            raise FileNotFoundError(f"配置文件不存在: {self._config_path}")

        with open(self._config_path, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f)

    def reload(self) -> None:
        """重新加载配置"""
        self._load_config()

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键，支持点号分隔的嵌套键（如 "parser.generic.encoding"）
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def get_time_tolerance(self) -> int:
        """获取时间容差（秒）"""
        return self.get("time_tolerance_seconds", 300)

    def get_event_mapping(self, vendor: str = "generic") -> Dict[str, str]:
        """
        获取事件代码映射表

        Args:
            vendor: 厂商标识（generic, ge, draeger）

        Returns:
            事件代码映射字典 {代码: 描述}
        """
        mappings = self.get(f"event_mappings.{vendor}", {})
        return mappings if mappings else self.get("event_mappings.generic", {})

    def get_vendor_template(self, vendor: str) -> Dict[str, Any]:
        """
        获取厂商解析模板配置

        Args:
            vendor: 厂商标识

        Returns:
            厂商配置字典
        """
        return self.get(f"parser.{vendor}", {})

    def get_supported_vendors(self) -> List[str]:
        """获取支持的厂商列表"""
        return self.get("supported_vendors", ["generic", "ge", "draeger"])

    def get_state_machine_config(self) -> Dict[str, Any]:
        """获取状态机配置"""
        return self.get("state_machine", {
            "phase_gap_threshold_minutes": 10,
            "min_event_interval_seconds": 1
        })

    def get_discrepancy_config(self) -> Dict[str, Any]:
        """获取差异检测配置"""
        return self.get("discrepancy_check", {
            "time_mismatch_threshold_seconds": 300,
            "phase_gap_threshold_minutes": 10
        })

    def get_logging_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return self.get("logging", {
            "log_level": "INFO",
            "log_file_path": "logs/anes-log-verifier.log"
        })

    def get_report_config(self) -> Dict[str, Any]:
        """获取报告配置"""
        return self.get("report", {
            "timeline_width": 120,
            "colors": {
                "critical": "red",
                "warning": "yellow",
                "info": "cyan"
            }
        })

    @property
    def raw_config(self) -> Dict[str, Any]:
        """获取原始配置字典"""
        return self._config.copy()

    def validate(self) -> List[str]:
        """
        验证配置完整性

        Returns:
            错误列表，空列表表示验证通过
        """
        errors = []

        required_keys = [
            "time_tolerance_seconds",
            "event_mappings",
            "supported_vendors",
            "parser"
        ]

        for key in required_keys:
            if self.get(key) is None:
                errors.append(f"缺少必需配置项: {key}")

        # 验证厂商列表
        vendors = self.get_supported_vendors()
        for vendor in ["generic", "ge", "draeger"]:
            if vendor not in vendors:
                errors.append(f"supported_vendors 应包含 '{vendor}'")

        return errors

    def __repr__(self) -> str:
        return f"Config(config_path='{self._config_path}')"


# 模块级单例
_config_instance: Optional[Config] = None


def get_config(config_path: Optional[str] = None) -> Config:
    """
    获取配置单例

    Args:
        config_path: 配置文件路径

    Returns:
        Config 实例
    """
    global _config_instance
    if _config_instance is None or config_path is not None:
        _config_instance = Config(config_path)
    return _config_instance


def reset_config() -> None:
    """重置配置单例（用于测试）"""
    global _config_instance
    _config_instance = None