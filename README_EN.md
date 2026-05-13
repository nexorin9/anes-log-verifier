# Anesthesia Machine Log Event Extraction and Cross-Verification System

## Project Overview

This system parses unstructured anesthesia machine work logs (text files), extracts anesthesia start/end times, medication events, and alarm events, and cross-references them with structured records from the surgical anesthesia system (CSV) by timeline alignment, outputting a cross-verification difference report.

Core Features:
- Multi-format anesthesia machine log parsing (Generic, GE/Datex-Ohmeda, Dräger Perseus)
- Anesthesia phase state machine recognition
- Timeline alignment and difference detection
- CLI tool + HTML visualization report

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### Single Case Verification

```bash
python cli.py verify --device-log data/sample_ge_log.csv --record-csv data/sample_surgery_record_ge.csv --output report.html
```

### Batch Verification

```bash
python cli.py batch-verify --device-logs-dir data/ --records-csv-dir data/ --output-dir output/
```

### Generate HTML Report

```bash
python cli.py export --result-json output/result.json --format html
```

## Data Format

### Anesthesia Machine Log Format

Supported formats:
- Generic: Regex matching common timestamp formats
- GE/Datex-Ohmeda: CSV format with OHMEDA header
- Dräger Perseus: Text format with DRAEGER header

### Surgical Anesthesia System CSV Fields

| Field Name | Description |
|-----------|-------------|
| 手术开始时间 | Surgery start timestamp |
| 麻醉开始时间 | Anesthesia start timestamp |
| 麻醉结束时间 | Anesthesia end timestamp |
| 手术结束时间 | Surgery end timestamp |
| 麻醉方式 | Anesthesia method (e.g., general, epidural) |
| 麻醉医师 | Lead anesthesiologist name |
| 用药记录 | Medication list in JSON format |

## Output Report

### CLI Text Output

Uses the rich library for colored output, displaying:
- Case ID
- Overall score
- Missing device event list
- Missing surgical anesthesia record list
- Time mismatch list
- Phase gap list

### HTML Visualization Report

Includes:
- Bootstrap 5 styling
- DataTables.js sorting and filtering
- Anesthesia phase timeline visualization
- Difference highlighting
- Chart.js statistics charts

## Configuration File

config.yaml contains the following configuration items:
- Time tolerance in seconds
- Event code mapping
- Supported device manufacturer list

Use `python cli.py config show` to view current configuration.

## Project Structure

```
anes-log-verifier/
├── cli.py              # CLI main entry
├── config.py           # Configuration management
├── config.yaml         # Configuration file
├── requirements.txt   # Dependencies
├── parsers/            # Log parsers
│   ├── base.py
│   ├── generic_parser.py
│   ├── ge_parser.py
│   └── draeger_parser.py
├── models/             # Data models
├── alignment/          # Timeline alignment engine
├── checker/            # Difference detector
├── reporters/          # Report generators
│   ├── summary_reporter.py
│   ├── html_reporter.py
│   └── timeline_visualizer.py
├── importers/          # Surgical anesthesia CSV reader
├── utils/              # Utility functions
├── data/               # Sample data
└── tests/              # Unit tests
```