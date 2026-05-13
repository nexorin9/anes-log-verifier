# 手术麻醉机日志事件提取与交叉核验系统

## 项目简介

本系统用于解析非结构化麻醉机工作日志（文本文件），提取麻醉开始/结束时间、用药事件、报警事件，并与手麻系统结构化记录（CSV）做时间线对齐，输出交叉核验差异报告。

核心功能：
- 多格式麻醉机日志解析（通用格式、GE/Datex-Ohmeda、Dräger Perseus）
- 麻醉阶段状态机识别
- 时间对齐与差异检测
- CLI 工具 + HTML 可视化报告

## 安装

```bash
pip install -r requirements.txt
```

## 快速开始

### 单病例核验

```bash
python cli.py verify --device-log data/sample_ge_log.csv --record-csv data/sample_surgery_record_ge.csv --output report.html
```

### 批量核验

```bash
python cli.py batch-verify --device-logs-dir data/ --records-csv-dir data/ --output-dir output/
```

### 生成 HTML 报告

```bash
python cli.py export --result-json output/result.json --format html
```

## 数据格式

### 麻醉机日志格式

支持以下格式：
- 通用格式：正则匹配常见时间戳格式
- GE/Datex-Ohmeda：CSV 格式，含 OHMEDA 表头
- Dräger Perseus：文本格式，含 DRAEGER 表头

### 手麻系统 CSV 字段

| 字段名 | 说明 |
|--------|------|
| 手术开始时间 | 手术开始时间戳 |
| 麻醉开始时间 | 麻醉开始时间戳 |
| 麻醉结束时间 | 麻醉结束时间戳 |
| 手术结束时间 | 手术结束时间戳 |
| 麻醉方式 | 如：全麻、硬膜外等 |
| 麻醉医师 | 主麻医师姓名 |
| 用药记录 | JSON 格式的用药列表 |

## 输出报告

### CLI 文本输出

使用 rich 库实现彩色输出，显示：
- 病例 ID
- 总体评分
- 缺失设备事件列表
- 缺失手麻记录列表
- 时间不匹配列表
- 阶段间隙列表

### HTML 可视化报告

包含：
- Bootstrap 5 样式
- DataTables.js 排序和筛选
- 麻醉阶段时间轴可视化
- 差异高亮标记
- Chart.js 统计图表

## 配置文件

config.yaml 包含以下配置项：
- 时间容差秒数
- 事件代码映射
- 支持的设备厂商列表

使用 `python cli.py config show` 查看当前配置。

## 项目结构

```
anes-log-verifier/
├── cli.py              # CLI 主入口
├── config.py           # 配置管理
├── config.yaml         # 配置文件
├── requirements.txt   # 依赖
├── parsers/            # 日志解析器
│   ├── base.py
│   ├── generic_parser.py
│   ├── ge_parser.py
│   └── draeger_parser.py
├── models/             # 数据模型
├── alignment/          # 时间对齐引擎
├── checker/            # 差异检测器
├── reporters/          # 报告生成器
│   ├── summary_reporter.py
│   ├── html_reporter.py
│   └── timeline_visualizer.py
├── importers/          # 手麻CSV读取器
├── utils/              # 工具函数
├── data/               # 示例数据
└── tests/              # 单元测试
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |