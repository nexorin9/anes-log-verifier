"""
CLI主入口
"""

import os
import sys
import json
import click
from pathlib import Path
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import get_config
from parsers import ParserFactory
from importers import SurgeryRecordImporter
from alignment import TimeAligner
from checker import DiscrepancyChecker, DiffExplainer
from reporters import SummaryReporter, HTMLReporter, TimelineVisualizer
from models import AnesCase, CrossCheckResult


@click.group()
@click.option('--config', default='config.yaml', help='配置文件路径')
@click.option('--verbose', is_flag=True, help='调试输出')
@click.pass_context
def cli(ctx, config, verbose):
    """手术麻醉机日志事件提取与交叉核验系统"""
    ctx.ensure_object(dict)
    ctx.obj['config'] = config
    ctx.obj['verbose'] = verbose


@cli.command('verify')
@click.option('--device-log', required=True, help='设备日志文件路径')
@click.option('--record-csv', required=True, help='手麻系统CSV文件路径')
@click.option('--output', default='report.html', help='输出报告路径')
@click.option('--tolerance', default=300, help='时间容差秒数')
@click.pass_context
def verify(ctx, device_log, record_csv, output, tolerance):
    """核验单病例"""
    config_path = ctx.obj['config']
    verbose = ctx.obj['verbose']

    try:
        # 加载配置
        cfg = get_config(config_path) if os.path.exists(config_path) else None

        # 解析设备日志
        parser_factory = ParserFactory()
        parser = parser_factory.create_parser(device_log)
        if not parser:
            click.echo(f"错误: 无法识别设备日志格式: {device_log}", err=True)
            return

        device_events = parser.parse(device_log)
        click.echo(f"解析设备事件: {len(device_events)} 条")

        # 读取手麻记录
        importer = SurgeryRecordImporter()
        cases = importer.load_csv(record_csv)
        if not cases:
            click.echo(f"错误: 无法读取手麻记录: {record_csv}", err=True)
            return

        anes_case = cases[0]
        click.echo(f"读取病例: {anes_case.case_id}")

        # 对齐
        aligner = TimeAligner(tolerance_seconds=tolerance)
        aligned_pairs = aligner.align_device_events_to_record(device_events, anes_case, tolerance)
        click.echo(f"对齐事件: {len(aligned_pairs)} 对")

        # 检测差异
        checker = DiscrepancyChecker()
        missing_in_record = checker.check_device_missing_in_record(device_events, [], aligned_pairs)
        missing_in_device = checker.check_record_missing_in_device(device_events, [], aligned_pairs)
        time_mismatches = checker.check_time_mismatch(aligned_pairs, tolerance)

        # 生成结果
        result = checker.generate_cross_check_result(
            anes_case.case_id,
            missing_in_record,
            missing_in_device,
            time_mismatches,
            []
        )

        # 输出报告
        reporter = SummaryReporter()
        click.echo("\n" + reporter.generate_summary_report(result))

        # 生成HTML报告
        html_reporter = HTMLReporter()
        html_reporter.generate_html_report(result, anes_case, output)
        click.echo(f"\nHTML报告已生成: {output}")

    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()


@cli.command('batch-verify')
@click.option('--device-logs-dir', required=True, help='设备日志目录')
@click.option('--records-csv-dir', required=True, help='手麻记录目录')
@click.option('--output-dir', default='output', help='输出目录')
@click.option('--tolerance', default=300, help='时间容差秒数')
@click.pass_context
def batch_verify(ctx, device_logs_dir, records_csv_dir, output_dir, tolerance):
    """批量核验"""
    device_logs_dir = Path(device_logs_dir)
    records_csv_dir = Path(records_csv_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)

    config_path = ctx.obj['config']
    verbose = ctx.obj['verbose']

    try:
        results = []
        summary = {"total": 0, "success": 0, "failed": 0, "errors": []}

        for device_log in device_logs_dir.glob("*"):
            if device_log.is_file() and device_log.suffix.lower() in ['.csv', '.txt', '.log']:
                summary["total"] += 1
                record_csv = records_csv_dir / f"{device_log.stem}_record{device_log.suffix}"

                if not record_csv.exists():
                    record_csv = records_csv_dir / f"{device_log.stem}.csv"

                if not record_csv.exists():
                    summary["failed"] += 1
                    summary["errors"].append(f"未找到对应手麻记录: {record_csv.name}")
                    continue

                try:
                    # 处理文件对
                    parser_factory = ParserFactory()
                    parser = parser_factory.create_parser(str(device_log))
                    if not parser:
                        continue

                    device_events = parser.parse(str(device_log))

                    importer = SurgeryRecordImporter()
                    cases = importer.load_csv(str(record_csv))
                    if not cases:
                        continue

                    anes_case = cases[0]
                    aligner = TimeAligner(tolerance_seconds=tolerance)
                    aligned_pairs = aligner.align_device_events_to_record(device_events, anes_case, tolerance)

                    checker = DiscrepancyChecker()
                    missing_in_record = checker.check_device_missing_in_record(device_events, [], aligned_pairs)
                    missing_in_device = checker.check_record_missing_in_device(device_events, [], aligned_pairs)
                    time_mismatches = checker.check_time_mismatch(aligned_pairs, tolerance)

                    result = checker.generate_cross_check_result(
                        anes_case.case_id,
                        missing_in_record,
                        missing_in_device,
                        time_mismatches,
                        []
                    )

                    results.append(result)
                    summary["success"] += 1

                    # 生成单个HTML报告
                    html_reporter = HTMLReporter()
                    html_reporter.generate_html_report(result, anes_case, str(output_dir / f"{anes_case.case_id}.html"))

                except Exception as e:
                    summary["failed"] += 1
                    summary["errors"].append(f"{device_log.name}: {str(e)}")

        # 生成汇总报告
        summary_json = {"summary": summary, "results": [r.to_dict() for r in results]}
        with open(output_dir / "batch_summary.json", 'w', encoding='utf-8') as f:
            json.dump(summary_json, f, ensure_ascii=False, indent=2)

        click.echo(f"批量核验完成: 成功 {summary['success']}, 失败 {summary['failed']}")
        click.echo(f"汇总报告: {output_dir / 'batch_summary.json'}")

    except Exception as e:
        click.echo(f"错误: {e}", err=True)


@cli.command('export')
@click.option('--result-json', required=True, help='核验结果JSON文件')
@click.option('--format', type=click.Choice(['html', 'text', 'json']), default='html', help='导出格式')
@click.option('--output', default='export_report', help='输出文件路径')
@click.pass_context
def export(ctx, result_json, format, output):
    """导出报告"""
    with open(result_json, 'r', encoding='utf-8') as f:
        data = json.load(f)

    result = CrossCheckResult(
        case_id=data.get('case_id', 'UNKNOWN'),
        overall_score=data.get('overall_score', 0)
    )

    if format == 'text':
        reporter = SummaryReporter()
        content = reporter.generate_summary_report(result)
        with open(f"{output}.txt", 'w', encoding='utf-8') as f:
            f.write(content)
        click.echo(f"文本报告已导出: {output}.txt")

    elif format == 'html':
        html_reporter = HTMLReporter()
        html_reporter.generate_html_report(result, None, f"{output}.html")
        click.echo(f"HTML报告已导出: {output}.html")

    elif format == 'json':
        with open(f"{output}.json", 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        click.echo(f"JSON已导出: {output}.json")


@cli.command('serve')
@click.option('--port', default=8080, help='服务端口')
@click.option('--output-dir', default='.', help='报告目录')
def serve(port, output_dir):
    """启动本地HTTP服务渲染HTML报告"""
    import http.server
    import socketserver

    output_dir = Path(output_dir)
    if not output_dir.exists():
        output_dir = Path('.')

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(output_dir), **kwargs)

    with socketserver.TCPServer(("", port), Handler) as httpd:
        click.echo(f"服务已启动: http://localhost:{port}")
        click.echo(f"报告目录: {output_dir}")
        click.echo("按 Ctrl+C 停止")
        httpd.serve_forever()


@cli.command('config')
@click.argument('action', type=click.Choice(['show', 'validate', 'init', 'export']))
@click.option('--path', default='config.yaml', help='配置文件路径')
def config(action, path):
    """配置管理"""
    if action == 'show':
        cfg = get_config(path)
        click.echo(json.dumps(cfg.raw_config, ensure_ascii=False, indent=2))

    elif action == 'validate':
        cfg = get_config(path)
        errors = cfg.validate()
        if errors:
            click.echo("配置验证失败:")
            for e in errors:
                click.echo(f"  - {e}")
        else:
            click.echo("配置验证通过")

    elif action == 'init':
        if os.path.exists(path):
            click.echo(f"配置文件已存在: {path}")
            return

        default_config = """time_tolerance_seconds: 300
supported_vendors:
  - generic
  - ge
  - draeger
event_mappings:
  generic:
    ANEST_START: 麻醉开始
    ANEST_END: 麻醉结束
    INDUCTION: 诱导
    INTUBATION: 插管
    EXTUBATION: 拔管
    ALARM: 报警
parser:
  generic:
    encoding: utf-8
"""
        with open(path, 'w', encoding='utf-8') as f:
            f.write(default_config)
        click.echo(f"默认配置已创建: {path}")

    elif action == 'export':
        cfg = get_config(path)
        click.echo(json.dumps(cfg.raw_config, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    cli(obj={})