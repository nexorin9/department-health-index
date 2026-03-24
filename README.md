# 科室大盘指数可视化系统

将科室运营指标（床位周转率、门诊量、投诉率、院内感染率等）加权综合为「科室健康指数」，用类似股票大盘的技术分析方法（均线多头发散、MACD异动、指数突变预警）检测科室状态异动，帮助医务科和院领导快速发现需要关注的科室。

## 核心功能

- **健康指数计算**：将床位周转率、门诊量、投诉率、院内感染率等指标加权综合
- **均线分析**：计算 MA5/MA20，识别多头发散和空头发散
- **异常检测**：检测指数突变、连续下跌、持续低迷等异常情况
- **大盘汇总**：全院健康指数概览、强势/弱势科室排行
- **多维度报告**：终端输出、JSON、Markdown、HTML 可视化报告

## 技术栈

- Python 3.10+
- pandas - 数据处理
- matplotlib - 可视化
- Click - CLI 框架
- numpy - 数值计算

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 分析数据

```bash
python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
```

### 查看科室详情

```bash
python main.py dept --dept-id D001 --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
```

### 查看异常告警

```bash
python main.py alert --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
```

### 对比科室

```bash
python main.py compare --depts D001 D002 --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
```

## 配置说明

### 指标权重 (configs/kpi_weights.json)

| 指标 | 字段 | 权重 | 说明 |
|------|------|------|------|
| 床位周转率 | bed_turnover | 0.20 | 正向指标，越高越好 |
| 门诊量 | outpatient_vol | 0.15 | 正向指标，越高越好 |
| 投诉率 | complaint_rate | 0.20 | 负向指标，越低越好 |
| 院内感染率 | hai_rate | 0.25 | 负向指标，越低越好 |
| 均次费用 | avg_cost | 0.10 | 负向指标，越低越好 |
| 护士配比 | nurse_staffing | 0.10 | 正向指标，越高越好 |

**权重说明**：hai_rate（院内感染率）和 complaint_rate（投诉率）权重最高，因为直接反映医疗安全和患者体验，是医院质量管理的核心指标。

### 完整配置结构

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

### 阈值说明

| 指标类型 | 阈值字段 | 说明 |
|----------|----------|------|
| 正向指标 (type: positive) | warning / critical | 低于该值触发告警/危险 |
| 负向指标 (type: negative) | warning / critical | 高于该值触发告警/危险 |
| 下降率指标 | warning_drop_rate / critical_drop_rate | 单日下降超过该比例 |
| 费用比值指标 | warning_ratio / critical_ratio | 超过科室均值的倍数 |

### 异常检测配置

| 异常类型 | 配置 | 说明 |
|----------|------|------|
| 指数突变 (index_jump) | std_threshold: 2.0 | 单日变化超过2倍标准差 |
| 连续下跌 (consecutive_drop) | days: 3 | 连续3天下降 |
| 持续低迷 (sustained_low) | days: 5, std_threshold: 1.0 | 低于均值1σ超过5天 |

## 输出格式说明

### --format 选项

| 格式 | 说明 | 输出内容 |
|------|------|----------|
| `terminal` | 终端显示（默认） | 带emoji的格式化文本，直接在终端输出 |
| `json` | JSON格式 | 完整的结构化数据，便于程序读取或二次处理 |
| `report` | 生成报告文件 | Markdown报告 + 趋势图表 + JSON数据文件 |

### 使用示例

**终端输出 (terminal)**:
```bash
python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json --format terminal
```

**JSON输出 (json)**:
```bash
python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json --format json
```

**报告输出 (report)**:
```bash
python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json --format report --output reports/
```

## 输出示例

### 大盘日报

```
🏥 科室大盘日报 - 2024-01-15

📊 大盘概况
- 全院健康指数: 72.5 (↑ +2.3)
- 上涨科室: 7 下跌科室: 3

🔥 强势科室 (TOP 3)
1. 心内科 - 指数: 85.2
2. 骨科 - 指数: 82.1
3. 神经内科 - 指数: 78.9

⚠️ 弱势科室 (BOTTOM 3)
1. 急诊科 - 指数: 52.3
2. 儿科 - 指数: 58.7
3. 感染科 - 指数: 61.2

🚨 异常告警
- [严重] 急诊科: 持续低迷超过5天
- [警告] 儿科: 单日指数突变 -15.2%
```

## 项目结构

```
department-health-index/
├── main.py                 # CLI 入口
├── requirements.txt       # 依赖清单
├── README.md              # 本文档
├── buymeacoffee.png       # 打赏图片
├── .gitignore            # Git 忽略配置
├── data/                 # 数据目录
│   └── sample_dept_kpi.csv  # 示例数据
├── configs/              # 配置目录
│   └── kpi_weights.json  # 指标权重配置
├── src/                  # 源代码
│   ├── data_loader.py    # 数据加载
│   ├── normalizer.py     # 指标标准化
│   ├── health_index.py   # 健康指数计算
│   ├── moving_average.py # 均线计算
│   ├── anomaly_detection.py  # 异常检测
│   ├── market_summary.py # 大盘汇总
│   ├── visualization.py  # 可视化
│   └── report_generator.py  # 报告生成
└── templates/            # 报告模板
    └── report_template.html
```

## 许可证

MIT License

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
