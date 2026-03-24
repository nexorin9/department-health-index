# Department Health Index Visualization System

A comprehensive health index system that weighs and combines department operational metrics (bed turnover rate, outpatient volume, complaint rate, hospital-acquired infection rate, etc.) into a "Department Health Index." Uses stock market-style technical analysis methods (moving average divergence, MACD signals, index jump alerts) to detect abnormal department status, helping the medical affairs department and hospital leadership quickly identify departments requiring attention.

## Core Features

- **Health Index Calculation**: Weighted combination of bed turnover rate, outpatient volume, complaint rate, hospital-acquired infection rate, and other metrics
- **Moving Average Analysis**: Calculate MA5/MA20 to identify bullish and bearish divergence patterns
- **Anomaly Detection**: Detect index jumps, consecutive declines, sustained low performance, and other abnormal conditions
- **Market Summary**: Hospital-wide health index overview, top/bottom performing department rankings
- **Multi-format Reports**: Terminal output, JSON, Markdown, HTML visualization reports

## Tech Stack

- Python 3.10+
- pandas - Data processing
- matplotlib - Visualization
- Click - CLI framework
- numpy - Numerical computation

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Analyze Data

```bash
python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
```

### View Department Details

```bash
python main.py dept --dept-id D001 --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
```

### View Alert Warnings

```bash
python main.py alert --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
```

### Compare Departments

```bash
python main.py compare --depts D001 D002 --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
```

## Configuration Guide

### KPI Weights (configs/kpi_weights.json)

| Metric | Field | Weight | Description |
|--------|-------|--------|--------------|
| Bed Turnover Rate | bed_turnover | 0.20 | Positive metric, higher is better |
| Outpatient Volume | outpatient_vol | 0.15 | Positive metric, higher is better |
| Complaint Rate | complaint_rate | 0.20 | Negative metric, lower is better |
| Hospital-Acquired Infection Rate | hai_rate | 0.25 | Negative metric, lower is better |
| Average Cost | avg_cost | 0.10 | Negative metric, lower is better |
| Nurse Staffing Ratio | nurse_staffing | 0.10 | Positive metric, higher is better |

**Weight Notes**: hai_rate (hospital-acquired infection rate) and complaint_rate have the highest weights because they directly reflect medical safety and patient experience, representing core indicators of hospital quality management.

### Complete Configuration Structure

```json
{
  "weights": {
    "bed_turnover": 0.2,
    "outpatient_vol": 0.15,
    "complaint_rate": 0.2,
    "hai_rate": 0.25,
    "avg_cost": 0.1,
    "nurse_staffing": 0.1
  },
  "weight_sum": 1.0,
  "thresholds": {
    "bed_turnover": {
      "type": "positive",
      "warning": 0.55,
      "critical": 0.45
    },
    "outpatient_vol": {
      "type": "positive",
      "warning_drop_rate": 0.3,
      "critical_drop_rate": 0.5
    },
    "complaint_rate": {
      "type": "negative",
      "warning": 0.05,
      "critical": 0.1
    },
    "hai_rate": {
      "type": "negative",
      "warning": 0.05,
      "critical": 0.1
    },
    "avg_cost": {
      "type": "negative",
      "warning_ratio": 1.5,
      "critical_ratio": 2.0
    },
    "nurse_staffing": {
      "type": "positive",
      "warning": 0.75,
      "critical": 0.65
    }
  },
  "anomaly_detection": {
    "index_jump": {
      "std_threshold": 2.0
    },
    "consecutive_drop": {
      "days": 3
    },
    "sustained_low": {
      "days": 5,
      "std_threshold": 1.0
    }
  },
  "moving_average": {
    "short_window": 5,
    "long_window": 20
  }
}
```

### Threshold Guide

| Metric Type | Threshold Field | Description |
|-------------|-----------------|-------------|
| Positive metric (type: positive) | warning / critical | Alert/critical triggered when value falls below |
| Negative metric (type: negative) | warning / critical | Alert/critical triggered when value exceeds |
| Drop rate metrics | warning_drop_rate / critical_drop_rate | Single-day drop exceeds this ratio |
| Cost ratio metrics | warning_ratio / critical_ratio | Multiples above department average |

### Anomaly Detection Configuration

| Anomaly Type | Configuration | Description |
|--------------|---------------|-------------|
| Index Jump (index_jump) | std_threshold: 2.0 | Single-day change exceeds 2x standard deviation |
| Consecutive Drop (consecutive_drop) | days: 3 | Declining for 3 consecutive days |
| Sustained Low (sustained_low) | days: 5, std_threshold: 1.0 | Below mean by 1σ for more than 5 days |

## Output Format Guide

### --format Options

| Format | Description | Output Content |
|--------|-------------|----------------|
| `terminal` | Terminal display (default) | Formatted text with emoji, direct terminal output |
| `json` | JSON format | Complete structured data for program reading or further processing |
| `report` | Generate report files | Markdown report + trend charts + JSON data files |

### Usage Examples

**Terminal Output**:
```bash
python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json --format terminal
```

**JSON Output**:
```bash
python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json --format json
```

**Report Output**:
```bash
python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json --format report --output reports/
```

## Output Examples

### Daily Market Report

```
Hospital Department Daily Report - 2024-01-15

Market Overview
- Hospital-wide Health Index: 72.5 (↑ +2.3)
- Rising Departments: 7 | Falling Departments: 3

Top Performing Departments (TOP 3)
1. Cardiology - Index: 85.2
2. Orthopedics - Index: 82.1
3. Neurology - Index: 78.9

Underperforming Departments (BOTTOM 3)
1. Emergency - Index: 52.3
2. Pediatrics - Index: 58.7
3. Infectious Disease - Index: 61.2

Alert Warnings
- [Critical] Emergency: Sustained low for more than 5 days
- [Warning] Pediatrics: Single-day index jump -15.2%
```

## Project Structure

```
department-health-index/
├── main.py                 # CLI entry point
├── requirements.txt       # Dependencies
├── README.md              # This document
├── README_EN.md           # English version
├── buymeacoffee.png       # Donation image
├── .gitignore            # Git ignore configuration
├── data/                 # Data directory
│   └── sample_dept_kpi.csv  # Sample data
├── configs/              # Configuration directory
│   └── kpi_weights.json  # KPI weight configuration
├── src/                  # Source code
│   ├── data_loader.py    # Data loading
│   ├── normalizer.py     # Metric normalization
│   ├── health_index.py   # Health index calculation
│   ├── moving_average.py # Moving average calculation
│   ├── anomaly_detection.py  # Anomaly detection
│   ├── market_summary.py # Market summary
│   ├── visualization.py  # Visualization
│   └── report_generator.py  # Report generation
└── templates/            # Report templates
    └── report_template.html
```

## License

MIT License
