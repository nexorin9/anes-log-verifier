"""
解析器工厂类
"""
from pathlib import Path
from typing import List, Type
from .base import AnesLogParser


class ParserFactory:
    """解析器工厂，根据文件内容或扩展名返回对应解析器"""

    _parsers: List[Type[AnesLogParser]] = []
    _registered = False

    @classmethod
    def register_parser(cls, parser_class: Type[AnesLogParser]):
        """注册解析器"""
        if not cls._registered:
            cls._load_builtin_parsers()
        cls._parsers.append(parser_class)

    @classmethod
    def _load_builtin_parsers(cls):
        """加载内置解析器"""
        from .generic_parser import GenericAnesLogParser
        from .ge_parser import GEAnesLogParser
        from .draeger_parser import DraegerAnesLogParser

        cls._parsers = [
            GenericAnesLogParser,
            GEAnesLogParser,
            DraegerAnesLogParser,
        ]
        cls._registered = True

    @classmethod
    def create_parser(cls, file_path: str) -> AnesLogParser:
        """create_parser is alias for get_parser for backward compatibility"""
        return cls.get_parser(file_path)

    @classmethod
    def get_parser(cls, file_path: str) -> AnesLogParser:
        """
        获取适合的解析器

        Args:
            file_path: 日志文件路径

        Returns:
            解析器实例

        Raises:
            ValueError: 没有找到合适的解析器
        """
        if not cls._registered:
            cls._load_builtin_parsers()

        # 读取文件前几行检测格式
        try:
            for encoding in ['utf-8', 'gbk', 'gb2312']:
                try:
                    with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
                        sample_lines = [next(f).strip() for _ in range(10) if f]
                    break
                except UnicodeDecodeError:
                    continue
        except Exception:
            sample_lines = []

        # 尝试每个解析器
        for parser_class in cls._parsers:
            parser = parser_class()
            if parser.can_parse(sample_lines):
                return parser

        # 默认使用通用解析器
        return cls._parsers[0]()

    @classmethod
    def get_all_parsers(cls) -> List[AnesLogParser]:
        """获取所有已注册的解析器实例"""
        if not cls._registered:
            cls._load_builtin_parsers()
        return [pc() for pc in cls._parsers]
