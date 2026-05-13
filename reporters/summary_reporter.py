"""
结构化摘要报告生成器
"""

from typing import Optional, Dict, Any

try:
    from rich.console import Console
    from rich.table import Table
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

from models.anesthesia_record import CrossCheckResult
from checker.diff_explainer import DiffExplainer


class SummaryReporter:
    """结构化摘要报告生成器"""

    def __init__(self, config: Optional[Dict] = None):
        self._config = config or {}
        self._explainer = DiffExplainer()
        self._console = Console() if RICH_AVAILABLE else None

    def generate_summary_report(
        self,
        cross_check_result: CrossCheckResult,
        anes_case: Any = None
    ) -> str:
        """
        生成文本格式摘要报告

        Args:
            cross_check_result: 交叉核验结果
            anes_case: 可选的麻醉病例

        Returns:
            格式化的文本报告
        """
        lines = []
        lines.append("=" * 60)
        lines.append("麻醉日志交叉核验报告")
        lines.append("=" * 60)
        lines.append(f"病例ID: {cross_check_result.case_id}")
        lines.append(f"总体评分: {cross_check_result.overall_score:.1f}/100")
        lines.append("")

        # 差异统计
        total = cross_check_result.total_discrepancies
        critical = cross_check_result.critical_count
        lines.append(f"差异总数: {total}")
        if critical > 0:
            lines.append(f"严重差异: {critical}")
        lines.append("")

        # 各类型差异
        if cross_check_result.missing_in_record:
            lines.append(f"[设备有记录但手麻缺失] {len(cross_check_result.missing_in_record)} 处:")
            for d in cross_check_result.missing_in_record:
                lines.append(f"  - {d.description}")
            lines.append("")

        if cross_check_result.missing_in_device:
            lines.append(f"[手麻有记录但设备缺失] {len(cross_check_result.missing_in_device)} 处:")
            for d in cross_check_result.missing_in_device:
                lines.append(f"  - {d.description}")
            lines.append("")

        if cross_check_result.time_mismatches:
            lines.append(f"[时间不匹配] {len(cross_check_result.time_mismatches)} 处:")
            for d in cross_check_result.time_mismatches:
                lines.append(f"  - {d.description}")
            lines.append("")

        if cross_check_result.phase_gaps:
            lines.append(f"[阶段间隙] {len(cross_check_result.phase_gaps)} 处:")
            for d in cross_check_result.phase_gaps:
                lines.append(f"  - {d.description}")
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)

    def to_json(self, cross_check_result: CrossCheckResult) -> Dict[str, Any]:
        """
        导出为JSON格式

        Args:
            cross_check_result: 交叉核验结果

        Returns:
            JSON兼容的字典
        """
        return cross_check_result.to_dict()

    def print_report(self, cross_check_result: CrossCheckResult, anes_case: Any = None) -> None:
        """
        打印报告到控制台

        Args:
            cross_check_result: 交叉核验结果
            anes_case: 可选的麻醉病例
        """
        if self._console:
            self._print_rich(cross_check_result, anes_case)
        else:
            print(self.generate_summary_report(cross_check_result, anes_case))

    def _print_rich(self, cross_check_result: CrossCheckResult, anes_case: Any = None) -> None:
        """使用rich库打印报告"""
        console = self._console

        console.print("\n[bold cyan]麻醉日志交叉核验报告[/bold cyan]")
        console.print(f"病例ID: [yellow]{cross_check_result.case_id}[/yellow]")
        score = cross_check_result.overall_score
        score_color = "green" if score >= 80 else "yellow" if score >= 60 else "red"
        console.print(f"总体评分: [{score_color}]{score:.1f}/100[/{score_color}]\n")

        # 创建差异表格
        if cross_check_result.total_discrepancies > 0:
            table = Table(title="差异详情")
            table.add_column("类型", style="cyan")
            table.add_column("描述", style="white")
            table.add_column("严重程度", style="magenta")

            all_discrepancies = (
                [(d, "设备有记录但手麻缺失") for d in cross_check_result.missing_in_record] +
                [(d, "手麻有记录但设备缺失") for d in cross_check_result.missing_in_device] +
                [(d, "时间不匹配") for d in cross_check_result.time_mismatches] +
                [(d, "阶段间隙") for d in cross_check_result.phase_gaps]
            )

            for d, type_name in all_discrepancies:
                sev_color = {"critical": "red", "warning": "yellow", "info": "cyan"}.get(d.severity, "white")
                table.add_row(type_name, d.description, f"[{sev_color}]{d.severity}[/{sev_color}]")

            console.print(table)
        else:
            console.print("[green]未发现差异[/green]")