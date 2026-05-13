"""
HTML可视化报告生成器
"""

import os
from datetime import datetime
from typing import Optional, Dict, Any

from models.anesthesia_record import CrossCheckResult
from checker.diff_explainer import DiffExplainer


class HTMLReporter:
    """HTML可视化报告生成器"""

    def __init__(self, config: Optional[Dict] = None):
        self._config = config or {}
        self._explainer = DiffExplainer()

    def generate_html_report(
        self,
        cross_check_result: CrossCheckResult,
        anes_case: Any = None,
        output_path: str = "report.html"
    ) -> str:
        """
        生成HTML报告

        Args:
            cross_check_result: 交叉核验结果
            anes_case: 可选的麻醉病例
            output_path: 输出文件路径

        Returns:
            生成的HTML文件路径
        """
        html = self._generate_html(cross_check_result, anes_case)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)

        return output_path

    def _generate_html(self, cross_check_result: CrossCheckResult, anes_case: Any = None) -> str:
        """生成HTML内容"""
        score = cross_check_result.overall_score
        score_color = "#28a745" if score >= 80 else "#ffc107" if score >= 60 else "#dc3545"

        # 统计各类差异
        missing_in_record = cross_check_result.missing_in_record
        missing_in_device = cross_check_result.missing_in_device
        time_mismatches = cross_check_result.time_mismatches
        phase_gaps = cross_check_result.phase_gaps

        # 图表数据
        chart_data = self._get_chart_data(missing_in_record, missing_in_device, time_mismatches, phase_gaps)

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>麻醉日志交叉核验报告 - {cross_check_result.case_id}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.2.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.datatables.net/1.13.6/css/dataTables.bootstrap5.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        @media print {{
            .no-print {{ display: none !important; }}
            .container {{ max-width: 100% !important; }}
            table {{ font-size: 10px; }}
        }}
        .timeline {{ position: relative; padding: 20px 0; }}
        .timeline-item {{ position: relative; padding-left: 30px; margin-bottom: 15px; }}
        .timeline-item::before {{ content: ''; position: absolute; left: 10px; top: 5px; width: 2px; background: #ccc; bottom: -10px; }}
        .timeline-item::after {{ content: ''; position: absolute; left: 6px; top: 0; width: 10px; height: 10px; border-radius: 50%; background: #0d6efd; }}
        .critical {{ background-color: #f8d7da; }}
        .warning {{ background-color: #fff3cd; }}
        .info {{ background-color: #d1ecf1; }}
        .score-badge {{ font-size: 2rem; padding: 10px 20px; border-radius: 10px; }}
        @page {{ size: A4; margin: 1cm; }}
    </style>
</head>
<body>
    <div class="container mt-4">
        <div class="d-flex justify-content-between align-items-center no-print mb-4">
            <h2>麻醉日志交叉核验报告</h2>
            <button class="btn btn-primary" onclick="window.print()">打印报告</button>
        </div>

        <div class="row mb-4">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-body text-center">
                        <h5 class="card-title">总体评分</h5>
                        <div class="score-badge" style="background-color: {score_color}; color: white; display: inline-block;">
                            {score:.1f}/100
                        </div>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card">
                    <div class="card-body">
                        <h5 class="card-title">病例信息</h5>
                        <p class="card-text">
                            <strong>病例ID:</strong> {cross_check_result.case_id}<br>
                            <strong>生成时间:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                        </p>
                    </div>
                </div>
            </div>
        </div>

        <div class="row mb-4">
            <div class="col-md-6">
                <canvas id="discrepancyBarChart"></canvas>
            </div>
            <div class="col-md-6">
                <canvas id="discrepancyPieChart"></canvas>
            </div>
        </div>

        <div class="card mb-4">
            <div class="card-header">
                <h5>差异详情</h5>
            </div>
            <div class="card-body">
                <table id="discrepancyTable" class="table table-striped table-bordered">
                    <thead>
                        <tr>
                            <th>类型</th>
                            <th>描述</th>
                            <th>严重程度</th>
                        </tr>
                    </thead>
                    <tbody>
                        {self._generate_table_rows(missing_in_record, missing_in_device, time_mismatches, phase_gaps)}
                    </tbody>
                </table>
            </div>
        </div>

        <div class="card">
            <div class="card-header">
                <h5>麻醉阶段时间轴</h5>
            </div>
            <div class="card-body">
                <div class="timeline">
                    {self._generate_timeline(missing_in_record, missing_in_device, time_mismatches, phase_gaps)}
                </div>
            </div>
        </div>

        <footer class="mt-4 text-center text-muted">
            <p>由 手术麻醉机日志事件提取与交叉核验系统 自动生成</p>
        </footer>
    </div>

    <script src="https://code.jquery.com/jquery-3.7.0.min.js"></script>
    <script src="https://cdn.datatables.net/1.13.6/js/jquery.dataTables.min.js"></script>
    <script src="https://cdn.datatables.net/1.13.6/js/dataTables.bootstrap5.min.js"></script>
    <script>
        $(document).ready(function() {{
            $('#discrepancyTable').DataTable();
        }});

        const chartData = {chart_data};

        new Chart(document.getElementById('discrepancyBarChart'), {{
            type: 'bar',
            data: {{
                labels: ['设备有记录\\n手麻缺失', '手麻有记录\\n设备缺失', '时间不匹配', '阶段间隙'],
                datasets: [{{
                    label: '差异数量',
                    data: [chartData.missing_in_record, chartData.missing_in_device, chartData.time_mismatches, chartData.phase_gaps],
                    backgroundColor: ['#dc3545', '#ffc107', '#17a2b8', '#6c757d']
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{ title: {{ display: true, text: '差异类型分布' }} }}
            }}
        }});

        new Chart(document.getElementById('discrepancyPieChart'), {{
            type: 'pie',
            data: {{
                labels: ['设备有记录\\n手麻缺失', '手麻有记录\\n设备缺失', '时间不匹配', '阶段间隙'],
                datasets: [{{
                    data: [chartData.missing_in_record, chartData.missing_in_device, chartData.time_mismatches, chartData.phase_gaps],
                    backgroundColor: ['#dc3545', '#ffc107', '#17a2b8', '#6c757d']
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{ title: {{ display: true, text: '差异占比' }} }}
            }}
        }});
    </script>
</body>
</html>"""
        return html

    def _get_chart_data(self, missing_in_record, missing_in_device, time_mismatches, phase_gaps):
        return {
            "missing_in_record": len(missing_in_record),
            "missing_in_device": len(missing_in_device),
            "time_mismatches": len(time_mismatches),
            "phase_gaps": len(phase_gaps)
        }

    def _generate_table_rows(self, missing_in_record, missing_in_device, time_mismatches, phase_gaps):
        rows = []
        type_map = {
            "MISSING_IN_RECORD": "设备有记录但手麻缺失",
            "MISSING_IN_DEVICE": "手麻有记录但设备缺失",
            "TIME_MISMATCH": "时间不匹配",
            "PHASE_GAP": "阶段间隙"
        }
        sev_class = {"critical": "danger", "warning": "warning", "info": "info"}

        for d in missing_in_record:
            sev = sev_class.get(d.severity, "secondary")
            rows.append(f'<tr class="{d.severity}"><td>{type_map.get(d.discrepancy_type, d.discrepancy_type)}</td><td>{d.description}</td><td><span class="badge bg-{sev}">{d.severity}</span></td></tr>')

        for d in missing_in_device:
            sev = sev_class.get(d.severity, "secondary")
            rows.append(f'<tr class="{d.severity}"><td>{type_map.get(d.discrepancy_type, d.discrepancy_type)}</td><td>{d.description}</td><td><span class="badge bg-{sev}">{d.severity}</span></td></tr>')

        for d in time_mismatches:
            sev = sev_class.get(d.severity, "secondary")
            rows.append(f'<tr class="{d.severity}"><td>{type_map.get(d.discrepancy_type, d.discrepancy_type)}</td><td>{d.description}</td><td><span class="badge bg-{sev}">{d.severity}</span></td></tr>')

        for d in phase_gaps:
            sev = sev_class.get(d.severity, "secondary")
            rows.append(f'<tr class="{d.severity}"><td>{type_map.get(d.discrepancy_type, d.discrepancy_type)}</td><td>{d.description}</td><td><span class="badge bg-{sev}">{d.severity}</span></td></tr>')

        return "".join(rows) if rows else "<tr><td colspan='3' class='text-center'>未发现差异</td></tr>"

    def _generate_timeline(self, missing_in_record, missing_in_device, time_mismatches, phase_gaps):
        items = []
        if missing_in_record:
            items.append('<div class="timeline-item"><strong>设备有但手麻缺失:</strong> ' + f'{len(missing_in_record)} 处</div>')
        if missing_in_device:
            items.append('<div class="timeline-item"><strong>手麻有但设备缺失:</strong> ' + f'{len(missing_in_device)} 处</div>')
        if time_mismatches:
            items.append('<div class="timeline-item"><strong>时间不匹配:</strong> ' + f'{len(time_mismatches)} 处</div>')
        if phase_gaps:
            items.append('<div class="timeline-item"><strong>阶段间隙:</strong> ' + f'{len(phase_gaps)} 处</div>')
        return "".join(items) if items else "<p>无阶段信息</p>"