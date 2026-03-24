"""
HTML可视化报告生成模块
生成交互式HTML报告，包含Chart.js图表、大盘总览、科室排行、异常告警列表
"""

import os
import json
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List, Optional

try:
    from .anomaly_detection import AnomalyEvent, get_all_anomaly_events
    from .market_summary import calculate_market_summary, get_top_depts, get_bottom_depts
    from .moving_average import calculate_ma_batch
except ImportError:
    from anomaly_detection import AnomalyEvent, get_all_anomaly_events
    from market_summary import calculate_market_summary, get_top_depts, get_bottom_depts
    from moving_average import calculate_ma_batch


def generate_html_report(
    health_df: pd.DataFrame,
    weights: Dict[str, Any],
    output_path: str,
    config: Optional[Dict[str, Any]] = None
) -> str:
    """
    生成HTML可视化报告

    Args:
        health_df: 健康指数 DataFrame
        weights: 权重配置
        output_path: 输出HTML文件路径
        config: 异常检测配置

    Returns:
        生成的HTML文件路径
    """
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    # 计算大盘汇总
    summary = calculate_market_summary(health_df)

    # 获取所有异常事件
    anomalies = get_all_anomaly_events(health_df, config)

    # 获取强势和弱势科室
    top_depts = get_top_depts(health_df, n=5)
    bottom_depts = get_bottom_depts(health_df, n=5)

    # 获取趋势数据
    trend_data = _prepare_trend_data(health_df)

    # 获取对比数据
    comparison_data = _prepare_comparison_data(health_df)

    # 准备报告数据
    report_data = {
        "date": _format_date(summary.get("date")),
        "generate_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "market": {
            "index": summary.get("market_index"),
            "change": summary.get("market_change"),
            "change_pct": summary.get("market_change_pct"),
            "trend": summary.get("trend")
        },
        "dept_stats": {
            "total": summary.get("total_depts"),
            "rising": summary.get("rising_depts"),
            "falling": summary.get("falling_depts"),
            "stable": summary.get("stable_depts")
        },
        "total_depts": summary.get("total_depts"),
        "top_depts": top_depts.to_dict(orient="records") if len(top_depts) > 0 else [],
        "bottom_depts": bottom_depts.to_dict(orient="records") if len(bottom_depts) > 0 else [],
        "anomalies": [a.to_dict() for a in anomalies],
        "trend_data": trend_data,
        "comparison_data": comparison_data
    }

    # 读取模板
    template_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "templates",
        "report_template.html"
    )

    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            template = f.read()
    else:
        # 如果模板不存在，使用内置HTML
        template = _get_inline_template()

    # 将数据注入到HTML中
    html_content = _inject_data_to_template(template, report_data)

    # 保存HTML文件
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    return output_path


def _prepare_trend_data(health_df: pd.DataFrame, max_depts: int = 6) -> List[Dict[str, Any]]:
    """
    准备趋势图数据

    Args:
        health_df: 健康指数 DataFrame
        max_depts: 最多显示的科室数量

    Returns:
        趋势数据列表
    """
    # 获取最新日期数据，选择指数最高和最低的科室
    latest_date = health_df["date"].max()
    latest_data = health_df[health_df["date"] == latest_date]

    if len(latest_data) == 0:
        return []

    # 选择代表性科室（最高、最低、中等各几个）
    dept_stats = latest_data.groupby("dept_id")["health_index"].mean().sort_values(ascending=False)
    top_depts = dept_stats.head(2).index.tolist()
    bottom_depts = dept_stats.tail(2).index.tolist()
    mid_start = len(dept_stats) // 2 - 1
    mid_depts = dept_stats.iloc[mid_start:mid_start + 2].index.tolist() if len(dept_stats) > 4 else []

    selected_depts = (top_depts + mid_depts + bottom_depts)[:max_depts]

    # 获取这些科室的时间序列数据
    trend_df = health_df[health_df["dept_id"].isin(selected_depts)].copy()
    trend_df = trend_df.sort_values(["dept_id", "date"])

    # 转换为前端需要的格式
    trend_data = []
    for _, row in trend_df.iterrows():
        trend_data.append({
            "dept_id": row["dept_id"],
            "dept_name": row["dept_name"],
            "date": _format_date(row["date"]),
            "health_index": round(row["health_index"], 2)
        })

    return trend_data


def _prepare_comparison_data(health_df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    准备科室对比数据

    Args:
        health_df: 健康指数 DataFrame

    Returns:
        对比数据列表
    """
    latest_date = health_df["date"].max()
    latest_data = health_df[health_df["date"] == latest_date].copy()

    if len(latest_data) == 0:
        return []

    latest_data = latest_data.sort_values("health_index", ascending=False)

    comparison_data = []
    for _, row in latest_data.iterrows():
        comparison_data.append({
            "dept_id": row["dept_id"],
            "dept_name": row["dept_name"],
            "health_index": round(row["health_index"], 2)
        })

    return comparison_data


def _format_date(date_val) -> str:
    """格式化日期为字符串"""
    if date_val is None:
        return "--"
    if hasattr(date_val, "strftime"):
        return date_val.strftime("%Y-%m-%d")
    return str(date_val)


def _inject_data_to_template(template: str, data: Dict[str, Any]) -> str:
    """
    将数据注入到HTML模板中

    Args:
        template: HTML模板字符串
        data: 报告数据字典

    Returns:
        填充了数据的HTML字符串
    """
    # 将数据转为JSON并注入到JavaScript中
    data_json = json.dumps(data, ensure_ascii=False, default=str)

    # 在</body>前注入数据和初始化脚本
    init_script = f"""
    <script>
        // 从Python后端注入的报告数据
        const reportData = {data_json};

        // 初始化报告
        document.addEventListener('DOMContentLoaded', function() {{
            initReport(reportData);
        }});
    </script>
    """

    # 移除模板中的占位符（如果有的话）
    template = template.replace('<!-- REPORT_DATA_PLACEHOLDER -->', '')

    # 在</body>前插入初始化脚本
    if '</body>' in template:
        template = template.replace('</body>', init_script + '</body>')
    else:
        template += init_script

    return template


def _get_inline_template() -> str:
    """
    获取内置的HTML模板（当templates/report_template.html不存在时使用）

    Returns:
        HTML模板字符串
    """
    return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>科室大盘健康指数日报</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Microsoft YaHei", sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; padding: 20px; }
        .container { max-width: 1400px; margin: 0 auto; }
        .header { background: white; border-radius: 16px; padding: 30px; margin-bottom: 20px; box-shadow: 0 10px 40px rgba(0,0,0,0.1); }
        .header h1 { color: #2d3748; font-size: 28px; margin-bottom: 10px; }
        .header .subtitle { color: #718096; font-size: 14px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; margin-bottom: 20px; }
        .card { background: white; border-radius: 16px; padding: 24px; box-shadow: 0 10px 40px rgba(0,0,0,0.1); }
        .card h2 { color: #2d3748; font-size: 18px; margin-bottom: 16px; padding-bottom: 12px; border-bottom: 2px solid #edf2f7; }
        .stat-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
        .stat-item { text-align: center; padding: 16px; background: #f7fafc; border-radius: 12px; }
        .stat-value { font-size: 28px; font-weight: bold; margin-bottom: 4px; }
        .stat-label { font-size: 12px; color: #718096; }
        .trend-up { color: #38a169; } .trend-down { color: #e53e3e; } .trend-stable { color: #718096; }
        .dept-table { width: 100%; border-collapse: collapse; }
        .dept-table th, .dept-table td { padding: 12px; text-align: left; border-bottom: 1px solid #edf2f7; }
        .dept-table th { background: #f7fafc; font-weight: 600; color: #4a5568; }
        .rank-badge { display: inline-block; width: 24px; height: 24px; line-height: 24px; text-align: center; border-radius: 50%; font-size: 12px; font-weight: bold; color: white; }
        .rank-1 { background: linear-gradient(135deg, #f6e05e, #d69e2e); }
        .rank-2 { background: linear-gradient(135deg, #a0aec0, #718096); }
        .rank-3 { background: linear-gradient(135deg, #ed8936, #c05621); }
        .rank-other { background: #e2e8f0; color: #4a5568; }
        .health-index { font-weight: bold; padding: 4px 8px; border-radius: 4px; }
        .index-high { background: #c6f6d5; color: #276749; }
        .index-medium { background: #fefcbf; color: #975a16; }
        .index-low { background: #fed7d7; color: #c53030; }
        .alert-list { max-height: 400px; overflow-y: auto; }
        .alert-item { padding: 12px; margin-bottom: 8px; border-radius: 8px; border-left: 4px solid; }
        .alert-critical { background: #fff5f5; border-color: #e53e3e; }
        .alert-warning { background: #fffff0; border-color: #d69e2e; }
        .alert-info { background: #ebf8ff; border-color: #3182ce; }
        .alert-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }
        .alert-dept { font-weight: bold; color: #2d3748; }
        .alert-date { font-size: 12px; color: #718096; }
        .alert-desc { font-size: 13px; color: #4a5568; }
        .severity-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: bold; color: white; }
        .badge-critical { background: #e53e3e; } .badge-warning { background: #d69e2e; } .badge-info { background: #3182ce; }
        .chart-container { position: relative; height: 300px; margin-top: 16px; }
        .no-data { text-align: center; padding: 40px; color: #a0aec0; }
        @media (max-width: 768px) { .grid { grid-template-columns: 1fr; } .stat-grid { grid-template-columns: 1fr; } }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏥 科室大盘健康指数日报</h1>
            <div class="subtitle"><span id="report-date"></span> | 生成时间: <span id="generate-time"></span></div>
        </div>
        <div class="grid">
            <div class="card">
                <h2>📊 大盘概览</h2>
                <div class="stat-grid">
                    <div class="stat-item"><div class="stat-value" id="market-index">--</div><div class="stat-label">大盘健康指数</div></div>
                    <div class="stat-item"><div class="stat-value" id="market-change">--</div><div class="stat-label">较昨日变化</div></div>
                    <div class="stat-item"><div class="stat-value" id="total-depts">--</div><div class="stat-label">科室总数</div></div>
                    <div class="stat-item"><div class="stat-value" id="dept-trend">--</div><div class="stat-label">大盘趋势</div></div>
                </div>
            </div>
            <div class="card">
                <h2>📈 涨跌分布</h2>
                <div class="stat-grid">
                    <div class="stat-item"><div class="stat-value trend-up" id="rising-depts">--</div><div class="stat-label">📈 上涨科室</div></div>
                    <div class="stat-item"><div class="stat-value trend-down" id="falling-depts">--</div><div class="stat-label">📉 下跌科室</div></div>
                    <div class="stat-item"><div class="stat-value trend-stable" id="stable-depts">--</div><div class="stat-label">➡️ 平稳科室</div></div>
                    <div class="stat-item"><div class="stat-value" id="change-pct">--</div><div class="stat-label">变化百分比</div></div>
                </div>
            </div>
        </div>
        <div class="grid">
            <div class="card"><h2>📉 科室健康指数趋势</h2><div class="chart-container"><canvas id="trendChart"></canvas></div></div>
            <div class="card"><h2>📊 科室指数对比</h2><div class="chart-container"><canvas id="comparisonChart"></canvas></div></div>
        </div>
        <div class="grid">
            <div class="card"><h2>🏆 强势科室 TOP 5</h2><table class="dept-table"><thead><tr><th>排名</th><th>科室名称</th><th>健康指数</th></tr></thead><tbody id="top-depts-body"></tbody></table></div>
            <div class="card"><h2>⚠️ 弱势科室 TOP 5</h2><table class="dept-table"><thead><tr><th>排名</th><th>科室名称</th><th>健康指数</th></tr></thead><tbody id="bottom-depts-body"></tbody></table></div>
        </div>
        <div class="card"><h2>🚨 异常告警 <span id="alert-count"></span></h2><div class="alert-list" id="alert-list"></div></div>
    </div>
    <script>
        let trendChart = null, comparisonChart = null;
        function initReport(data) {
            document.getElementById('report-date').textContent = data.date || '--';
            document.getElementById('generate-time').textContent = data.generate_time || new Date().toLocaleString('zh-CN');
            const market = data.market || {};
            document.getElementById('market-index').textContent = market.index != null ? market.index.toFixed(2) : '--';
            document.getElementById('market-change').textContent = market.change != null ? (market.change >= 0 ? '+' + market.change.toFixed(2) : market.change.toFixed(2)) : '--';
            document.getElementById('total-depts').textContent = data.total_depts || '--';
            const trendMap = { 'up': '📈 上涨', 'down': '📉 下跌', 'stable': '➡️ 平稳' };
            document.getElementById('dept-trend').textContent = trendMap[market.trend] || '--';
            const changeEl = document.getElementById('market-change');
            if (market.change > 0) changeEl.classList.add('trend-up');
            else if (market.change < 0) changeEl.classList.add('trend-down');
            else changeEl.classList.add('trend-stable');
            const deptStats = data.dept_stats || {};
            document.getElementById('rising-depts').textContent = deptStats.rising || '0';
            document.getElementById('falling-depts').textContent = deptStats.falling || '0';
            document.getElementById('stable-depts').textContent = deptStats.stable || '0';
            document.getElementById('change-pct').textContent = market.change_pct != null ? (market.change_pct >= 0 ? '+' + market.change_pct.toFixed(2) + '%' : market.change_pct.toFixed(2) + '%') : '--';
            renderDeptTable('top-depts-body', data.top_depts || [], false);
            renderDeptTable('bottom-depts-body', data.bottom_depts || [], true);
            renderAlerts(data.anomalies || []);
            renderTrendChart(data.trend_data || []);
            renderComparisonChart(data.comparison_data || []);
        }
        function renderDeptTable(containerId, depts, isBottom) {
            const tbody = document.getElementById(containerId);
            tbody.innerHTML = '';
            if (depts.length === 0) { tbody.innerHTML = '<tr><td colspan="3" class="no-data">暂无数据</td></tr>'; return; }
            depts.forEach((dept, index) => {
                const rank = isBottom ? index + 1 : index + 1;
                const rankClass = rank === 1 ? 'rank-1' : rank === 2 ? 'rank-2' : rank === 3 ? 'rank-3' : 'rank-other';
                const idx = dept.health_index;
                const indexClass = idx >= 70 ? 'index-high' : idx >= 40 ? 'index-medium' : 'index-low';
                const tr = document.createElement('tr');
                tr.innerHTML = '<td><span class="rank-badge ' + rankClass + '">' + rank + '</span></td><td>' + (dept.dept_name || '--') + '</td><td><span class="health-index ' + indexClass + '">' + (idx != null ? idx.toFixed(2) : '--') + '</span></td>';
                tbody.appendChild(tr);
            });
        }
        function renderAlerts(anomalies) {
            const container = document.getElementById('alert-list');
            const countEl = document.getElementById('alert-count');
            if (anomalies.length === 0) { countEl.textContent = '(0)'; container.innerHTML = '<div class="no-data">✅ 今日未检测到异常告警</div>'; return; }
            const bySeverity = { critical: [], warning: [], info: [] };
            anomalies.forEach(a => { if (a.severity && bySeverity[a.severity]) bySeverity[a.severity].push(a); });
            countEl.textContent = '(' + anomalies.length + ')';
            container.innerHTML = '';
            const severityOrder = ['critical', 'warning', 'info'];
            const severityNames = { critical: '严重', warning: '警告', info: '提示' };
            severityOrder.forEach(severity => {
                const events = bySeverity[severity];
                events.forEach(event => {
                    const div = document.createElement('div');
                    div.className = 'alert-item alert-' + severity;
                    div.innerHTML = '<div class="alert-header"><span class="alert-dept">' + (event.dept_name || '--') + ' <span class="severity-badge badge-' + severity + '">' + severityNames[severity] + '</span></span><span class="alert-date">' + (event.date || '--') + '</span></div><div class="alert-desc">' + (event.description || '--') + '</div>';
                    container.appendChild(div);
                });
            });
        }
        function renderTrendChart(trendData) {
            const ctx = document.getElementById('trendChart').getContext('2d');
            if (trendChart) trendChart.destroy();
            if (!trendData || trendData.length === 0) { document.getElementById('trendChart').parentElement.innerHTML = '<div class="no-data">暂无趋势数据</div>'; return; }
            const datasets = {};
            const colors = ['#667eea', '#f56565', '#48bb78', '#ed8936', '#4299e1', '#9f7aea', '#38b2ac', '#ed64a6', '#fc8181', '#68d391'];
            trendData.forEach(row => {
                if (!datasets[row.dept_id]) {
                    datasets[row.dept_id] = { label: row.dept_name || row.dept_id, data: [], borderColor: colors[Object.keys(datasets).length % colors.length], backgroundColor: 'transparent', tension: 0.3, fill: false };
                }
                datasets[row.dept_id].data.push({ x: row.date, y: row.health_index });
            });
            trendChart = new Chart(ctx, { type: 'line', data: { datasets: Object.values(datasets) }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'top', labels: { font: { size: 11 } } } }, scales: { x: { type: 'category', title: { display: true, text: '日期' } }, y: { min: 0, max: 100, title: { display: true, text: '健康指数' } } } } });
        }
        function renderComparisonChart(comparisonData) {
            const ctx = document.getElementById('comparisonChart').getContext('2d');
            if (comparisonChart) comparisonChart.destroy();
            if (!comparisonData || comparisonData.length === 0) { document.getElementById('comparisonChart').parentElement.innerHTML = '<div class="no-data">暂无对比数据</div>'; return; }
            comparisonData.sort((a, b) => b.health_index - a.health_index);
            comparisonChart = new Chart(ctx, { type: 'bar', data: { labels: comparisonData.map(d => d.dept_name || d.dept_id), datasets: [{ label: '健康指数', data: comparisonData.map(d => d.health_index), backgroundColor: comparisonData.map(d => d.health_index >= 70 ? 'rgba(56, 161, 105, 0.7)' : d.health_index >= 40 ? 'rgba(214, 158, 46, 0.7)' : 'rgba(229, 62, 62, 0.7)'), borderColor: comparisonData.map(d => d.health_index >= 70 ? 'rgb(56, 161, 105)' : d.health_index >= 40 ? 'rgb(214, 158, 46)' : 'rgb(229, 62, 62)'), borderWidth: 1 }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, max: 100, title: { display: true, text: '健康指数' } } } } });
        }
    </script>
</body>
</html>
    """


def add_html_report_command(cli_group):
    """
    向CLI添加HTML报告子命令（供main.py调用）

    Args:
        cli_group: Click命令组

    Returns:
        添加了html命令的CLI组
    """
    import click

    @cli_group.command()
    @click.option("--data", "-d", required=True, type=click.Path(exists=True), help="科室KPI数据CSV文件路径")
    @click.option("--config", "-c", required=True, type=click.Path(exists=True), help="指标权重配置文件JSON路径")
    @click.option("--output", "-o", default="reports/", type=click.Path(), help="输出目录路径")
    def html(data, config, output):
        """生成HTML可视化报告"""
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

        from src.data_loader import load_kpi_data, load_weights
        from src.normalizer import normalize_all
        from src.health_index import calculate_health_index, calculate_index_change

        click.echo("📂 加载数据...")
        df = load_kpi_data(data)
        weights = load_weights(config)

        click.echo("🔧 数据标准化中...")
        normalized_df = normalize_all(df, weights)

        click.echo("📊 计算健康指数中...")
        health_df = calculate_health_index(normalized_df, weights)
        health_df = calculate_index_change(health_df)

        click.echo("📝 生成HTML报告中...")
        os.makedirs(output, exist_ok=True)
        output_path = os.path.join(output, "科室大盘日报.html")
        html_path = generate_html_report(health_df, weights, output_path)
        click.echo(f"✅ HTML报告已生成: {html_path}")

    return cli_group