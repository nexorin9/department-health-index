#!/usr/bin/env python3
"""
科室大盘指数可视化系统 - CLI入口
使用Click框架实现命令行分析工具

命令示例：
    python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json --output reports/ --format terminal
"""

import click
import os
import sys
import json
import pandas as pd
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from src.data_loader import load_kpi_data, load_weights, get_data_info
from src.normalizer import normalize_all
from src.health_index import calculate_health_index, calculate_index_change
from src.moving_average import calculate_ma_batch, get_ma_summary, detect_ma_crossover
from src.anomaly_detection import get_all_anomaly_events, format_anomaly_report
from src.market_summary import calculate_market_summary, get_top_depts, get_bottom_depts, format_market_summary_text
from src.visualization import generate_trend_charts, plot_dept_trend, plot_dept_comparison, plot_radar_chart
from src.report_generator import (
    generate_market_report,
    generate_full_report,
    format_dept_table,
    format_anomaly_list,
    format_json_output,
    calculate_market_summary as report_calculate_market_summary
)


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """
    科室大盘指数可视化系统

    将科室运营指标加权综合为「科室健康指数」，
    用技术分析方法（均线多头发散、MACD异动、指数突变预警）检测科室状态异动。
    """
    pass


@cli.command()
@click.option(
    "--data",
    "-d",
    required=True,
    type=click.Path(exists=True),
    help="科室KPI数据CSV文件路径"
)
@click.option(
    "--config",
    "-c",
    required=True,
    type=click.Path(exists=True),
    help="指标权重配置文件JSON路径"
)
@click.option(
    "--output",
    "-o",
    default="reports/",
    type=click.Path(),
    help="输出目录路径"
)
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["terminal", "json", "report"]),
    default="terminal",
    help="输出格式：terminal(终端显示)、json(JSON格式)、report(生成报告文件)"
)
def analyze(data, config, output, output_format):
    """
    分析科室健康指数大盘

    示例：
        python main.py analyze --data data/sample_dept_kpi.csv --config configs/kpi_weights.json --output reports/ --format terminal
    """
    try:
        # 1. 加载数据
        click.echo("📂 加载数据...")
        df = load_kpi_data(data)
        weights = load_weights(config)

        # 显示数据概览
        data_info = get_data_info(df)
        click.echo(f"   数据范围: {data_info['date_range'][0].strftime('%Y-%m-%d')} ~ {data_info['date_range'][1].strftime('%Y-%m-%d')}")
        click.echo(f"   科室数量: {data_info['num_depts']}")
        click.echo(f"   数据记录: {data_info['total_rows']} 条")

        # 2. 数据标准化
        click.echo("\n🔧 数据标准化中...")
        normalized_df = normalize_all(df, weights)

        # 3. 计算健康指数
        click.echo("📊 计算健康指数中...")
        health_df = calculate_health_index(normalized_df, weights)
        health_df = calculate_index_change(health_df)

        # 4. 计算均线
        click.echo("📈 计算均线中...")
        ma_df = calculate_ma_batch(health_df)

        # 5. 异常检测
        click.echo("🚨 异常检测中...")
        anomalies = get_all_anomaly_events(health_df)

        # 6. 大盘汇总
        summary = calculate_market_summary(health_df)

        # 根据输出格式处理
        if output_format == "terminal":
            # 终端输出
            click.echo("\n" + "=" * 50)
            report = generate_market_report(health_df, weights)
            click.echo(report)

        elif output_format == "json":
            # JSON输出
            result = format_json_output(health_df, anomalies, summary)
            click.echo(json.dumps(result, ensure_ascii=False, indent=2))

        elif output_format == "report":
            # 生成报告
            click.echo("\n📝 生成报告...")

            # 确保输出目录存在
            os.makedirs(output, exist_ok=True)

            # 生成完整Markdown报告
            report_content = generate_full_report(health_df, weights)

            # 生成趋势图表
            charts = generate_trend_charts(health_df, output)

            # 将图表嵌入到Markdown报告中（使用base64编码）
            report_content += "\n\n## 📊 趋势图表\n\n"

            # 读取并嵌入每个图表
            chart_titles = {
                "dept_trend": "科室健康指数趋势",
                "market_summary": "大盘健康指数走势",
                "ma_crossover": "均线交叉事件",
                "dept_comparison": "科室健康指数对比"
            }

            for chart_key, chart_path in charts.items():
                if os.path.exists(chart_path):
                    # 读取图片并转换为base64
                    with open(chart_path, "rb") as img_file:
                        import base64
                        img_data = base64.b64encode(img_file.read()).decode("utf-8")
                        img_ext = os.path.splitext(chart_path)[1][1:]  # 获取扩展名如 png
                        # 构建Markdown图片语法（嵌入base64图片）
                        report_content += f"### {chart_titles.get(chart_key, chart_key)}\n\n"
                        report_content += f"![{chart_titles.get(chart_key, chart_key)}](data:image/{img_ext};base64,{img_data})\n\n"

            # 添加生成时间戳
            from datetime import datetime
            report_content += f"\n---\n*本报告由科室大盘指数可视化系统自动生成 | 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"

            # 保存Markdown报告
            report_path = os.path.join(output, "科室大盘日报.md")
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_content)

            # 同时生成JSON格式输出文件
            json_output = format_json_output(health_df, anomalies, summary)
            json_path = os.path.join(output, "科室大盘数据.json")
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(json_output, f, ensure_ascii=False, indent=2)

            click.echo(f"✅ Markdown报告已生成: {report_path}")
            click.echo(f"✅ JSON数据已导出: {json_path}")
            click.echo(f"✅ 图表已嵌入报告中")

    except FileNotFoundError as e:
        click.echo(f"❌ 文件未找到: {e}", err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(f"❌ 数据错误: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ 执行出错: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--data",
    "-d",
    required=True,
    type=click.Path(exists=True),
    help="科室KPI数据CSV文件路径"
)
@click.option(
    "--config",
    "-c",
    required=True,
    type=click.Path(exists=True),
    help="指标权重配置文件JSON路径"
)
@click.option(
    "--dept-id",
    "-i",
    required=True,
    help="科室编码（如 D001）"
)
@click.option(
    "--output",
    "-o",
    default="reports/",
    type=click.Path(),
    help="输出目录路径（用于保存趋势图）"
)
def dept(data, config, dept_id, output):
    """
    查看单个科室的详细分析

    显示科室健康指数趋势、均线状态、异常事件等详细信息。

    示例：
        python main.py dept --dept-id D001 --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
    """
    try:
        # 1. 加载数据
        click.echo("📂 加载数据...")
        df = load_kpi_data(data)
        weights = load_weights(config)

        # 检查科室是否存在
        data_info = get_data_info(df)
        if dept_id not in df["dept_id"].values:
            available_depts = df[["dept_id", "dept_name"]].drop_duplicates().values.tolist()
            click.echo(f"❌ 科室 {dept_id} 不存在！", err=True)
            click.echo(f"   可用科室列表：")
            for d_id, d_name in available_depts[:10]:
                click.echo(f"   - {d_id}: {d_name}")
            sys.exit(1)

        # 2. 数据标准化
        click.echo("🔧 数据标准化中...")
        normalized_df = normalize_all(df, weights)

        # 3. 计算健康指数
        click.echo("📊 计算健康指数中...")
        health_df = calculate_health_index(normalized_df, weights)
        health_df = calculate_index_change(health_df)

        # 4. 计算均线
        click.echo("📈 计算均线中...")
        ma_df = calculate_ma_batch(health_df)

        # 5. 异常检测
        click.echo("🚨 异常检测中...")
        anomalies = get_all_anomaly_events(health_df)

        # 筛选该科室的数据
        dept_health = health_df[health_df["dept_id"] == dept_id].copy()
        dept_ma = ma_df[ma_df["dept_id"] == dept_id].copy()
        dept_anomalies = [a for a in anomalies if a.dept_id == dept_id]

        # 获取科室基本信息
        dept_name = dept_health["dept_name"].iloc[0]
        data_range = f"{dept_health['date'].min().strftime('%Y-%m-%d')} ~ {dept_health['date'].max().strftime('%Y-%m-%d')}"

        # 计算统计信息
        avg_index = dept_health["health_index"].mean()
        min_index = dept_health["health_index"].min()
        max_index = dept_health["health_index"].max()
        latest_row = dept_health.sort_values("date").iloc[-1]
        latest_index = latest_row["health_index"]
        latest_change = latest_row.get("index_change", 0)
        if pd.isna(latest_change):
            latest_change = 0

        # 获取均线状态
        latest_ma = dept_ma.sort_values("date").iloc[-1] if len(dept_ma) > 0 else None

        # 生成趋势图
        click.echo("\n📈 生成趋势图中...")
        os.makedirs(output, exist_ok=True)
        trend_chart_path = os.path.join(output, f"dept_{dept_id}_trend.png")
        plot_dept_trend(
            health_df,
            [dept_id],
            trend_chart_path,
            title=f"{dept_name} ({dept_id}) 健康指数趋势"
        )

        # 显示结果
        click.echo("\n" + "=" * 60)
        click.echo(f"🏥 科室详情：{dept_name} ({dept_id})")
        click.echo("=" * 60)

        click.echo(f"\n📅 数据范围：{data_range}")
        click.echo(f"📊 数据记录：{len(dept_health)} 天")

        click.echo(f"\n{'─' * 40}")
        click.echo("📈 健康指数概况")
        click.echo(f"{'─' * 40}")
        click.echo(f"   最新指数：{latest_index:.2f} ({'📈' if latest_change >= 0 else '📉'} {latest_change:+.2f})")
        click.echo(f"   平均指数：{avg_index:.2f}")
        click.echo(f"   最高指数：{max_index:.2f}")
        click.echo(f"   最低指数：{min_index:.2f}")

        if latest_ma is not None and not pd.isna(latest_ma.get("ma_short")):
            click.echo(f"\n{'─' * 40}")
            click.echo("📊 均线状态")
            click.echo(f"{'─' * 40}")
            ma_short = latest_ma["ma_short"]
            ma_long = latest_ma["ma_long"]
            ma_status = latest_ma["ma_status"]
            trend = "强势" if ma_status == "多头发散" else ("弱势" if ma_status == "空头发散" else "中性")
            status_icon = "🟢" if ma_status == "多头发散" else ("🔴" if ma_status == "空头发散" else "🟡")
            click.echo(f"   MA5（5日均线）：{ma_short:.2f}")
            click.echo(f"   MA20（20日均线）：{ma_long:.2f}")
            click.echo(f"   均线状态：{status_icon} {ma_status}（{trend}）")

        click.echo(f"\n{'─' * 40}")
        click.echo("🚨 异常事件")
        click.echo(f"{'─' * 40}")

        if dept_anomalies:
            severity_order = {"critical": 0, "warning": 1, "info": 2}
            dept_anomalies.sort(key=lambda x: (severity_order.get(x.severity, 3), x.date))

            critical = [a for a in dept_anomalies if a.severity == "critical"]
            warning = [a for a in dept_anomalies if a.severity == "warning"]
            info = [a for a in dept_anomalies if a.severity == "info"]

            if critical:
                click.echo(f"\n🔴 严重异常 ({len(critical)} 个)：")
                for a in critical[:5]:
                    click.echo(f"   • {a.date}: {a.description}")

            if warning:
                click.echo(f"\n🟡 警告异常 ({len(warning)} 个)：")
                for a in warning[:5]:
                    click.echo(f"   • {a.date}: {a.description}")

            if info:
                click.echo(f"\n🔵 提示信息 ({len(info)} 个)：")
                for a in info[:5]:
                    click.echo(f"   • {a.date}: {a.description}")

            if len(dept_anomalies) > 15:
                click.echo(f"\n   ... 还有 {len(dept_anomalies) - 15} 个异常事件（使用 alert 命令查看完整列表）")
        else:
            click.echo("   ✅ 该科室暂无异常事件")

        click.echo(f"\n{'─' * 40}")
        click.echo(f"📁 趋势图已保存：{trend_chart_path}")
        click.echo("=" * 60)

    except FileNotFoundError as e:
        click.echo(f"❌ 文件未找到: {e}", err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(f"❌ 数据错误: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ 执行出错: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--data",
    "-d",
    required=True,
    type=click.Path(exists=True),
    help="科室KPI数据CSV文件路径"
)
@click.option(
    "--config",
    "-c",
    required=True,
    type=click.Path(exists=True),
    help="指标权重配置文件JSON路径"
)
@click.option(
    "--min-severity",
    "-s",
    "min_severity",
    type=click.Choice(["critical", "warning", "info"]),
    default="info",
    help="最低显示严重程度：critical(严重)、warning(警告)、info(提示)"
)
def alert(data, config, min_severity):
    """
    显示所有异常告警信息

    示例：
        python main.py alert --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
        python main.py alert -d data/sample_dept_kpi.csv -c configs/kpi_weights.json -s warning
    """
    try:
        # 1. 加载数据
        click.echo("📂 加载数据...")
        df = load_kpi_data(data)
        weights = load_weights(config)

        # 显示数据概览
        data_info = get_data_info(df)
        click.echo(f"   数据范围: {data_info['date_range'][0].strftime('%Y-%m-%d')} ~ {data_info['date_range'][1].strftime('%Y-%m-%d')}")
        click.echo(f"   科室数量: {data_info['num_depts']}")

        # 2. 数据标准化
        click.echo("\n🔧 数据标准化中...")
        normalized_df = normalize_all(df, weights)

        # 3. 计算健康指数
        click.echo("📊 计算健康指数中...")
        health_df = calculate_health_index(normalized_df, weights)
        health_df = calculate_index_change(health_df)

        # 4. 异常检测
        click.echo("🚨 异常检测中...")
        anomalies = get_all_anomaly_events(health_df)

        # 按严重程度过滤
        severity_order = {"critical": 0, "warning": 1, "info": 2}
        severity_threshold = severity_order.get(min_severity, 2)

        filtered_anomalies = [
            a for a in anomalies
            if severity_order.get(a.severity, 3) <= severity_threshold
        ]

        # 按严重程度和日期排序
        filtered_anomalies.sort(key=lambda x: (severity_order.get(x.severity, 3), x.date))

        # 统计各严重程度数量
        total_count = len(filtered_anomalies)
        critical_count = len([a for a in filtered_anomalies if a.severity == "critical"])
        warning_count = len([a for a in filtered_anomalies if a.severity == "warning"])
        info_count = len([a for a in filtered_anomalies if a.severity == "info"])

        # 显示汇总
        click.echo("\n" + "=" * 60)
        click.echo("🚨 异常告警汇总")
        click.echo("=" * 60)

        click.echo(f"\n📊 当前设置：显示 {min_severity} 及以上严重程度")
        click.echo(f"\n📈 异常统计：")
        click.echo(f"   🔴 严重（critical）：{critical_count} 个")
        click.echo(f"   🟡 警告（warning）：{warning_count} 个")
        click.echo(f"   🔵 提示（info）：{info_count} 个")
        click.echo(f"   ─────────────────")
        click.echo(f"   总计：{total_count} 个")

        if total_count == 0:
            click.echo("\n✅ 暂无异常告警信息")
            return

        # 按严重程度分组显示
        click.echo("\n" + "=" * 60)
        click.echo("📋 异常告警详情")
        click.echo("=" * 60)

        # 显示严重异常
        critical_anomalies = [a for a in filtered_anomalies if a.severity == "critical"]
        if critical_anomalies:
            click.echo(f"\n🔴 严重异常 (critical) - {len(critical_anomalies)} 个")
            click.echo("─" * 50)
            for a in critical_anomalies:
                click.echo(f"   [{a.date}] {a.dept_name} ({a.dept_id})")
                click.echo(f"   类型：{a.anomaly_type} | 描述：{a.description}")
                if a.details:
                    click.echo(f"   详情：{a.details}")
                click.echo("")

        # 显示警告异常
        warning_anomalies = [a for a in filtered_anomalies if a.severity == "warning"]
        if warning_anomalies:
            click.echo(f"\n🟡 警告异常 (warning) - {len(warning_anomalies)} 个")
            click.echo("─" * 50)
            for a in warning_anomalies:
                click.echo(f"   [{a.date}] {a.dept_name} ({a.dept_id})")
                click.echo(f"   类型：{a.anomaly_type} | 描述：{a.description}")
                if a.details:
                    click.echo(f"   详情：{a.details}")
                click.echo("")

        # 显示提示异常
        info_anomalies = [a for a in filtered_anomalies if a.severity == "info"]
        if info_anomalies:
            click.echo(f"\n🔵 提示信息 (info) - {len(info_anomalies)} 个")
            click.echo("─" * 50)
            for a in info_anomalies:
                click.echo(f"   [{a.date}] {a.dept_name} ({a.dept_id})")
                click.echo(f"   类型：{a.anomaly_type} | 描述：{a.description}")
                if a.details:
                    click.echo(f"   详情：{a.details}")
                click.echo("")

        click.echo("\n" + "=" * 60)

    except FileNotFoundError as e:
        click.echo(f"❌ 文件未找到: {e}", err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(f"❌ 数据错误: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ 执行出错: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--data",
    "-d",
    required=True,
    type=click.Path(exists=True),
    help="科室KPI数据CSV文件路径"
)
@click.option(
    "--config",
    "-c",
    required=True,
    type=click.Path(exists=True),
    help="指标权重配置文件JSON路径"
)
@click.option(
    "--depts",
    "-i",
    required=True,
    multiple=True,
    help="要对比的科室编码（如 D001 D002）"
)
@click.option(
    "--output",
    "-o",
    default="reports/",
    type=click.Path(),
    help="输出目录路径（用于保存图表）"
)
def compare(data, config, depts, output):
    """
    对比多个科室的健康指数和各项指标

    示例：
        python main.py compare --depts D001 D002 --data data/sample_dept_kpi.csv --config configs/kpi_weights.json
        python main.py compare -i D001 -i D003 -i D005 -d data/sample_dept_kpi.csv -c configs/kpi_weights.json
    """
    try:
        # 1. 加载数据
        click.echo("📂 加载数据...")
        df = load_kpi_data(data)
        weights = load_weights(config)

        # 检查科室是否存在
        data_info = get_data_info(df)
        available_dept_ids = set(df["dept_id"].unique())

        invalid_depts = [d for d in depts if d not in available_dept_ids]
        if invalid_depts:
            click.echo(f"❌ 以下科室不存在: {', '.join(invalid_depts)}", err=True)
            available_list = list(available_dept_ids)[:10]
            click.echo(f"   可用科室列表：{', '.join(available_list)}")
            sys.exit(1)

        # 2. 数据标准化
        click.echo("🔧 数据标准化中...")
        normalized_df = normalize_all(df, weights)

        # 3. 计算健康指数
        click.echo("📊 计算健康指数中...")
        health_df = calculate_health_index(normalized_df, weights)
        health_df = calculate_index_change(health_df)

        # 4. 计算均线
        click.echo("📈 计算均线中...")
        ma_df = calculate_ma_batch(health_df)

        # 获取最新日期数据
        latest_date = health_df["date"].max()

        # 筛选对比科室数据
        dept_list = list(depts)
        dept_health = health_df[health_df["dept_id"].isin(dept_list)]
        dept_ma = ma_df[ma_df["dept_id"].isin(dept_list)]
        dept_normalized = normalized_df[normalized_df["dept_id"].isin(dept_list)]

        # 获取科室名称映射
        dept_names = df[["dept_id", "dept_name"]].drop_duplicates().set_index("dept_id")["dept_name"].to_dict()

        # 生成图表
        click.echo("\n📊 生成对比图表中...")
        os.makedirs(output, exist_ok=True)

        # 1. 柱状对比图
        comparison_chart_path = os.path.join(output, "compare_dept_comparison.png")
        plot_dept_comparison(
            health_df,
            dept_list,
            comparison_chart_path,
            title="科室健康指数对比"
        )

        # 2. 雷达图
        radar_chart_path = os.path.join(output, "compare_radar_chart.png")
        plot_radar_chart(
            normalized_df,
            dept_list,
            radar_chart_path,
            title="科室指标雷达图"
        )

        # 计算对比统计
        latest_health = dept_health[dept_health["date"] == latest_date].copy()
        latest_ma = dept_ma[dept_ma["date"] == latest_date].copy()

        # 显示结果
        click.echo("\n" + "=" * 70)
        click.echo("🔍 科室对比分析")
        click.echo("=" * 70)

        # 健康指数对比表
        click.echo(f"\n{'─' * 70}")
        click.echo("📈 健康指数对比（最新：{}）".format(latest_date.strftime('%Y-%m-%d')))
        click.echo(f"{'─' * 70}")

        # 表头
        header = f"{'科室':<12} {'科室名':<10} {'健康指数':<10} {'涨跌':<10} {'MA5':<10} {'MA20':<10} {'均线状态':<10}"
        click.echo(header)
        click.echo("-" * 70)

        for dept_id in dept_list:
            row = latest_health[latest_health["dept_id"] == dept_id]
            ma_row = latest_ma[latest_ma["dept_id"] == dept_id]

            if len(row) == 0:
                continue

            dept_name = dept_names.get(dept_id, dept_id)
            health_index = row["health_index"].iloc[0]
            change = row.get("index_change", pd.Series([0])).iloc[0]
            if pd.isna(change):
                change = 0

            ma_short = ma_row["ma_short"].iloc[0] if len(ma_row) > 0 and not pd.isna(ma_row["ma_short"].iloc[0]) else 0
            ma_long = ma_row["ma_long"].iloc[0] if len(ma_row) > 0 and not pd.isna(ma_row["ma_long"].iloc[0]) else 0
            ma_status = ma_row["ma_status"].iloc[0] if len(ma_row) > 0 else "N/A"

            change_icon = "📈" if change >= 0 else "📉"
            status_icon = "🟢" if ma_status == "多头发散" else ("🔴" if ma_status == "空头发散" else "🟡")

            click.echo(
                f"{dept_id:<12} {dept_name:<10} {health_index:<10.2f} "
                f"{change_icon} {change:<+8.2f} {ma_short:<10.2f} {ma_long:<10.2f} "
                f"{status_icon} {ma_status:<6}"
            )

        # 各指标对比
        click.echo(f"\n{'─' * 70}")
        click.echo("📊 各指标标准化得分对比（0-100，越高越好）")
        click.echo(f"{'─' * 70}")

        # 获取标准化指标列
        norm_columns = [
            ("normalized_bed_turnover", "床位周转率"),
            ("normalized_outpatient_vol", "门诊量"),
            ("normalized_complaint_rate", "投诉率"),
            ("normalized_hai_rate", "感染率"),
            ("normalized_avg_cost", "均次费用"),
            ("normalized_nurse_staffing", "护士配比"),
        ]

        # 表头
        col_headers = ["科室"] + [name for _, name in norm_columns]
        header = f"{col_headers[0]:<12}"
        for h in col_headers[1:]:
            header += f" {h:<10}"
        click.echo(header)
        click.echo("-" * 70)

        # 获取最新日期的标准化数据
        latest_norm = dept_normalized[dept_normalized["date"] == latest_date].copy()

        for dept_id in dept_list:
            row = latest_norm[latest_norm["dept_id"] == dept_id]
            if len(row) == 0:
                continue

            dept_name = dept_names.get(dept_id, dept_id)
            row_str = f"{dept_name:<12} "

            for col, _ in norm_columns:
                val = row[col].iloc[0]
                row_str += f" {val:<10.1f}"

            click.echo(row_str)

        # 统计汇总
        click.echo(f"\n{'─' * 70}")
        click.echo("📋 汇总统计")
        click.echo(f"{'─' * 70}")

        avg_indices = latest_health.groupby("dept_id")["health_index"].first()
        best_dept = avg_indices.idxmax()
        worst_dept = avg_indices.idxmin()

        click.echo(f"   🏆 强势科室：{dept_names.get(best_dept, best_dept)}（指数 {avg_indices[best_dept]:.2f}）")
        click.echo(f"   ⚠️ 弱势科室：{dept_names.get(worst_dept, worst_dept)}（指数 {avg_indices[worst_dept]:.2f}）")

        # 计算指数差距
        index_diff = avg_indices[best_dept] - avg_indices[worst_dept]
        click.echo(f"   📏 最高与最低指数差：{index_diff:.2f}")

        click.echo(f"\n{'─' * 70}")
        click.echo(f"📁 图表已保存：")
        click.echo(f"   - 健康指数对比图：{comparison_chart_path}")
        click.echo(f"   - 指标雷达图：{radar_chart_path}")
        click.echo("=" * 70)

    except FileNotFoundError as e:
        click.echo(f"❌ 文件未找到: {e}", err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(f"❌ 数据错误: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ 执行出错: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()
