"""
趋势可视化模块
生成科室健康指数时序趋势图、均线交叉事件标注、大盘涨跌柱状图
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from typing import List, Dict, Any, Optional
import os

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def plot_dept_trend(
    health_df: pd.DataFrame,
    dept_ids: List[str],
    output_path: str,
    title: str = "科室健康指数趋势",
    show_ma: bool = True,
    ma_windows: tuple = (5, 20)
) -> str:
    """
    绘制科室健康指数趋势图（支持多科室对比）

    Args:
        health_df: 健康指数 DataFrame，包含 date, dept_id, dept_name, health_index 列
        dept_ids: 要绘制趋势的科室编码列表
        output_path: 输出图片路径（如 "reports/dept_trend.png"）
        title: 图表标题
        show_ma: 是否显示均线
        ma_windows: 均线窗口设置，默认 (MA5, MA20)

    Returns:
        输出文件路径
    """
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    # 创建图表
    fig, ax = plt.subplots(figsize=(14, 7))

    # 颜色映射
    colors = plt.cm.tab10.colors

    for idx, dept_id in enumerate(dept_ids):
        # 筛选科室数据
        dept_data = health_df[health_df["dept_id"] == dept_id].copy()
        if len(dept_data) == 0:
            continue

        dept_data = dept_data.sort_values("date")
        dept_name = dept_data["dept_name"].iloc[0]

        # 绘制健康指数曲线
        color = colors[idx % len(colors)]
        ax.plot(
            pd.to_datetime(dept_data["date"]),
            dept_data["health_index"],
            label=f"{dept_name} ({dept_id})",
            color=color,
            linewidth=2,
            marker='o',
            markersize=3,
            alpha=0.8
        )

        # 绘制均线（如果启用）
        if show_ma and len(dept_data) >= 2:
            short_window, long_window = ma_windows
            dept_data["ma_short"] = dept_data["health_index"].rolling(
                window=min(short_window, len(dept_data)), min_periods=1
            ).mean()
            dept_data["ma_long"] = dept_data["health_index"].rolling(
                window=min(long_window, len(dept_data)), min_periods=1
            ).mean()

            ax.plot(
                pd.to_datetime(dept_data["date"]),
                dept_data["ma_short"],
                color=color,
                linestyle='--',
                linewidth=1,
                alpha=0.6,
                label=f"MA{short_window}"
            )
            ax.plot(
                pd.to_datetime(dept_data["date"]),
                dept_data["ma_long"],
                color=color,
                linestyle=':',
                linewidth=1,
                alpha=0.6,
                label=f"MA{long_window}"
            )

    # 设置图表格式
    ax.set_xlabel("日期", fontsize=12)
    ax.set_ylabel("健康指数", fontsize=12)
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.legend(loc='upper left', fontsize=8, ncol=2)
    ax.grid(True, alpha=0.3, linestyle='--')

    # 设置x轴日期格式
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=5))
    plt.xticks(rotation=45)

    # 设置y轴范围
    ax.set_ylim(0, 105)

    # 添加参考线
    ax.axhline(y=50, color='gray', linestyle='-.', alpha=0.5, linewidth=1)
    ax.axhline(y=80, color='green', linestyle='-.', alpha=0.3, linewidth=1)
    ax.axhline(y=20, color='red', linestyle='-.', alpha=0.3, linewidth=1)

    # 添加区域标注
    ax.fill_between(ax.get_xlim(), 0, 20, alpha=0.1, color='red')
    ax.fill_between(ax.get_xlim(), 80, 100, alpha=0.1, color='green')

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return output_path


def plot_market_summary(
    health_df: pd.DataFrame,
    output_path: str,
    title: str = "大盘健康指数日报"
) -> str:
    """
    绘制大盘涨跌柱状图

    Args:
        health_df: 健康指数 DataFrame，包含 date, dept_id, dept_name, health_index 列
        output_path: 输出图片路径

    Returns:
        输出文件路径
    """
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    # 计算每日大盘平均指数
    daily_market = health_df.groupby("date")["health_index"].mean().reset_index()
    daily_market.columns = ["date", "market_index"]
    daily_market = daily_market.sort_values("date")

    # 计算每日变化
    daily_market["market_change"] = daily_market["market_index"].diff()
    daily_market = daily_market.dropna()

    # 创建图表
    fig, axes = plt.subplots(2, 1, figsize=(12, 10))

    # 上图：大盘指数趋势
    ax1 = axes[0]
    ax1.plot(
        pd.to_datetime(daily_market["date"]),
        daily_market["market_index"],
        color='steelblue',
        linewidth=2,
        marker='o',
        markersize=4,
        label="大盘健康指数"
    )

    # 添加均线
    daily_market["ma5"] = daily_market["market_index"].rolling(window=5, min_periods=1).mean()
    ax1.plot(
        pd.to_datetime(daily_market["date"]),
        daily_market["ma5"],
        color='orange',
        linewidth=1.5,
        linestyle='--',
        label="5日均线"
    )

    ax1.set_xlabel("日期", fontsize=11)
    ax1.set_ylabel("大盘健康指数", fontsize=11)
    ax1.set_title(f"{title} - 大盘指数走势", fontsize=13, fontweight='bold')
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3, linestyle='--')
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
    ax1.xaxis.set_major_locator(mdates.DayLocator(interval=5))
    plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45)
    ax1.set_ylim(0, 100)

    # 下图：每日涨跌柱状图
    ax2 = axes[1]
    colors = ['green' if x >= 0 else 'red' for x in daily_market["market_change"]]
    ax2.bar(
        pd.to_datetime(daily_market["date"]),
        daily_market["market_change"],
        color=colors,
        alpha=0.7,
        width=0.8
    )

    ax2.set_xlabel("日期", fontsize=11)
    ax2.set_ylabel("指数变化", fontsize=11)
    ax2.set_title("大盘每日涨跌", fontsize=13, fontweight='bold')
    ax2.grid(True, alpha=0.3, linestyle='--', axis='y')
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
    ax2.xaxis.set_major_locator(mdates.DayLocator(interval=5))
    plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45)

    # 添加零线
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return output_path


def plot_ma_crossover(
    ma_df: pd.DataFrame,
    output_path: str,
    dept_ids: Optional[List[str]] = None,
    title: str = "均线交叉事件"
) -> str:
    """
    标注均线交叉事件

    Args:
        ma_df: 包含均线数据的 DataFrame（由 moving_average.calculate_ma_batch 返回）
        output_path: 输出图片路径
        dept_ids: 要绘制的科室列表（如果为 None，绘制所有科室）
        title: 图表标题

    Returns:
        输出文件路径
    """
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    # 如果未指定科室，选择数据中最新的科室
    if dept_ids is None:
        latest_date = ma_df["date"].max()
        latest_depts = ma_df[ma_df["date"] == latest_date]
        # 选择指数最高和最低的几个科室进行展示
        dept_stats = latest_depts.groupby("dept_id")["health_index"].mean().sort_values(ascending=False)
        dept_ids = dept_stats.head(6).index.tolist()

    # 计算交叉事件
    from src.moving_average import detect_ma_crossover
    crossover_events = detect_ma_crossover(ma_df)

    # 创建图表
    fig, ax = plt.subplots(figsize=(14, 8))

    colors = plt.cm.tab10.colors

    for idx, dept_id in enumerate(dept_ids):
        # 筛选科室数据
        dept_data = ma_df[ma_df["dept_id"] == dept_id].copy()
        if len(dept_data) == 0:
            continue

        dept_data = dept_data.sort_values("date")
        dept_name = dept_data["dept_name"].iloc[0]
        color = colors[idx % len(colors)]

        # 绘制健康指数曲线
        ax.plot(
            pd.to_datetime(dept_data["date"]),
            dept_data["health_index"],
            color=color,
            linewidth=2,
            alpha=0.8,
            label=f"{dept_name}"
        )

        # 绘制短期均线
        ax.plot(
            pd.to_datetime(dept_data["date"]),
            dept_data["ma_short"],
            color=color,
            linestyle='--',
            linewidth=1.2,
            alpha=0.7
        )

        # 绘制长期均线
        ax.plot(
            pd.to_datetime(dept_data["date"]),
            dept_data["ma_long"],
            color=color,
            linestyle=':',
            linewidth=1.2,
            alpha=0.7
        )

    # 标注交叉事件
    dept_crossovers = [e for e in crossover_events if e["dept_id"] in dept_ids]
    for event in dept_crossovers:
        crossover_date = pd.to_datetime(event["date"])
        ax.axvline(x=crossover_date, color='red', linestyle='-', alpha=0.3, linewidth=1)

        # 添加标注
        y_pos = 10 + (dept_ids.index(event["dept_id"]) * 5) if event["dept_id"] in dept_ids else 10
        marker = "^" if event["crossover_type"] == "黄金交叉" else "v"
        ax.scatter(
            [crossover_date],
            [y_pos],
            marker=marker,
            s=150,
            color='red' if event["crossover_type"] == "黄金交叉" else 'blue',
            zorder=5,
            edgecolors='black',
            linewidths=1
        )

    # 添加图例
    ax.legend(loc='upper left', fontsize=9, ncol=2)
    ax.set_xlabel("日期", fontsize=12)
    ax.set_ylabel("健康指数", fontsize=12)
    ax.set_title(f"{title} - 均线状态", fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=5))
    plt.xticks(rotation=45)
    ax.set_ylim(0, 105)

    # 添加图例说明
    legend_text = "▲ 黄金交叉(看涨) | ▼ 死叉(看跌) | — 交叉事件线"
    ax.text(0.5, -0.12, legend_text, transform=ax.transAxes, fontsize=10,
            ha='center', style='italic', color='darkred')

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return output_path


def plot_dept_comparison(
    health_df: pd.DataFrame,
    dept_ids: List[str],
    output_path: str,
    title: str = "科室健康指数对比"
) -> str:
    """
    绘制多科室健康指数对比柱状图

    Args:
        health_df: 健康指数 DataFrame
        dept_ids: 要对比的科室列表
        output_path: 输出图片路径

    Returns:
        输出文件路径
    """
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    # 获取最新日期数据
    latest_date = health_df["date"].max()
    latest_data = health_df[health_df["date"] == latest_date]

    # 筛选指定科室
    dept_data = latest_data[latest_data["dept_id"].isin(dept_ids)].copy()
    dept_data = dept_data.sort_values("health_index", ascending=True)

    # 创建图表
    fig, ax = plt.subplots(figsize=(10, max(6, len(dept_data) * 0.5)))

    # 颜色映射（根据指数高低）
    def get_color(idx_value):
        if idx_value >= 70:
            return 'green'
        elif idx_value >= 40:
            return 'orange'
        else:
            return 'red'

    colors = [get_color(v) for v in dept_data["health_index"]]

    # 绘制水平柱状图
    bars = ax.barh(
        dept_data["dept_name"] + " (" + dept_data["dept_id"] + ")",
        dept_data["health_index"],
        color=colors,
        alpha=0.7,
        edgecolor='black',
        linewidth=0.5
    )

    # 在柱子上显示数值
    for bar, value in zip(bars, dept_data["health_index"]):
        ax.text(
            value + 1,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.1f}",
            va='center',
            fontsize=10
        )

    ax.set_xlabel("健康指数", fontsize=12)
    ax.set_title(f"{title} - {latest_date}", fontsize=14, fontweight='bold')
    ax.set_xlim(0, 110)
    ax.grid(True, alpha=0.3, linestyle='--', axis='x')

    # 添加参考线
    ax.axvline(x=50, color='gray', linestyle='-.', alpha=0.5, linewidth=1)
    ax.axvline(x=70, color='green', linestyle='-.', alpha=0.3, linewidth=1)
    ax.axvline(x=40, color='red', linestyle='-.', alpha=0.3, linewidth=1)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return output_path


def plot_anomaly_timeline(
    anomaly_events: List[Any],
    health_df: pd.DataFrame,
    output_path: str,
    title: str = "异常事件时间线"
) -> str:
    """
    绘制异常事件时间线

    Args:
        anomaly_events: 异常事件列表（由 anomaly_detection.get_all_anomaly_events 返回）
        health_df: 健康指数 DataFrame
        output_path: 输出图片路径
        title: 图表标题

    Returns:
        输出文件路径
    """
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    # 获取最新日期的几个科室
    latest_date = health_df["date"].max()
    latest_depts = health_df[health_df["date"] == latest_date]
    top_depts = latest_depts.nlargest(8, "health_index")["dept_id"].tolist()

    # 创建图表
    fig, ax = plt.subplots(figsize=(14, 6))

    # 按科室绘制趋势
    colors = plt.cm.tab10.colors
    for idx, dept_id in enumerate(top_depts):
        dept_data = health_df[health_df["dept_id"] == dept_id].copy()
        if len(dept_data) == 0:
            continue

        dept_data = dept_data.sort_values("date")
        dept_name = dept_data["dept_name"].iloc[0]
        color = colors[idx % len(colors)]

        ax.plot(
            pd.to_datetime(dept_data["date"]),
            dept_data["health_index"],
            color=color,
            linewidth=2,
            label=f"{dept_name}",
            alpha=0.8
        )

    # 标注异常事件
    severity_colors = {"critical": "red", "warning": "orange", "info": "blue"}
    severity_markers = {"critical": "X", "warning": "s", "info": "o"}

    for event in anomaly_events:
        if event.dept_id not in top_depts:
            continue

        event_date = pd.to_datetime(event.date)
        dept_data = health_df[health_df["dept_id"] == event.dept_id]
        dept_data = dept_data.sort_values("date")

        # 找到事件日期对应的指数值
        matching = dept_data[pd.to_datetime(dept_data["date"]) == event_date]
        if len(matching) > 0:
            y_val = matching["health_index"].iloc[0]
        else:
            continue

        ax.scatter(
            [event_date],
            [y_val],
            marker=severity_markers.get(event.severity, "o"),
            s=150,
            color=severity_colors.get(event.severity, "gray"),
            edgecolors='black',
            linewidths=1,
            zorder=5
        )

    ax.set_xlabel("日期", fontsize=12)
    ax.set_ylabel("健康指数", fontsize=12)
    ax.set_title(f"{title}", fontsize=14, fontweight='bold')
    ax.legend(loc='upper left', fontsize=9, ncol=2)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=3))
    plt.xticks(rotation=45)
    ax.set_ylim(0, 105)

    # 添加图例说明
    legend_text = "X = 严重(critical) | s = 警告(warning) | o = 提示(info)"
    ax.text(0.5, -0.12, legend_text, transform=ax.transAxes, fontsize=10,
            ha='center', style='italic', color='gray')

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return output_path


def plot_radar_chart(
    normalized_df: pd.DataFrame,
    dept_ids: List[str],
    output_path: str,
    title: str = "科室指标雷达图"
) -> str:
    """
    绘制多科室各指标对比雷达图

    Args:
        normalized_df: 标准化后的 DataFrame
        dept_ids: 要对比的科室列表
        output_path: 输出图片路径
        title: 图表标题

    Returns:
        输出文件路径
    """
    import math

    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

    # 获取最新日期数据
    latest_date = normalized_df["date"].max()
    latest_data = normalized_df[normalized_df["date"] == latest_date]

    # 标准化指标列
    kpi_columns = [
        "normalized_bed_turnover", "normalized_outpatient_vol", "normalized_complaint_rate",
        "normalized_hai_rate", "normalized_avg_cost", "normalized_nurse_staffing"
    ]
    kpi_labels = ["床位周转率", "门诊量", "投诉率", "感染率", "均次费用", "护士配比"]

    # 筛选指定科室
    dept_data = latest_data[latest_data["dept_id"].isin(dept_ids)].copy()

    if len(dept_data) == 0:
        raise ValueError(f"未找到指定科室的数据: {dept_ids}")

    # 创建雷达图
    num_vars = len(kpi_columns)
    angles = [n / float(num_vars) * 2 * math.pi for n in range(num_vars)]
    angles += angles[:1]  # 闭合图形

    fig, ax = plt.subplots(figsize=(10, 8), subplot_kw=dict(polar=True))

    colors = plt.cm.tab10.colors

    for idx, dept_id in enumerate(dept_ids):
        row = dept_data[dept_data["dept_id"] == dept_id]
        if len(row) == 0:
            continue

        dept_name = row["dept_name"].iloc[0]
        values = [row[col].iloc[0] for col in kpi_columns]
        values += values[:1]  # 闭合图形

        color = colors[idx % len(colors)]
        ax.plot(angles, values, color=color, linewidth=2, label=dept_name)
        ax.fill(angles, values, color=color, alpha=0.15)

    # 设置雷达图标签
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(kpi_labels, fontsize=10)

    # 设置y轴范围
    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100], ["20", "40", "60", "80", "100"])

    # 添加标题和图例
    ax.set_title(f"{title} - {latest_date}", fontsize=14, fontweight='bold', pad=20)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.0))

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    return output_path


def generate_trend_charts(
    health_df: pd.DataFrame,
    output_dir: str,
    dept_ids: Optional[List[str]] = None
) -> Dict[str, str]:
    """
    生成所有趋势图表

    Args:
        health_df: 健康指数 DataFrame
        output_dir: 输出目录
        dept_ids: 要绘制的科室列表（如果为 None，自动选择）

    Returns:
        生成的图表路径字典
    """
    os.makedirs(output_dir, exist_ok=True)

    # 如果未指定科室，选择代表性科室
    if dept_ids is None:
        latest_date = health_df["date"].max()
        latest_depts = health_df[health_df["date"] == latest_date]
        dept_stats = latest_depts.groupby("dept_id")["health_index"].mean()
        # 选择最高、最低和中等的各几个
        sorted_depts = dept_stats.sort_values(ascending=False)
        top_depts = sorted_depts.head(2).index.tolist()
        bottom_depts = sorted_depts.tail(2).index.tolist()
        mid_depts = sorted_depts.iloc[len(sorted_depts)//2 - 1: len(sorted_depts)//2 + 1].index.tolist()
        dept_ids = top_depts + mid_depts + bottom_depts

    # 生成各类图表
    charts = {}

    # 1. 科室趋势图
    charts["dept_trend"] = plot_dept_trend(
        health_df,
        dept_ids,
        os.path.join(output_dir, "dept_trend.png")
    )

    # 2. 大盘汇总图
    charts["market_summary"] = plot_market_summary(
        health_df,
        os.path.join(output_dir, "market_summary.png")
    )

    # 3. 均线交叉图
    from src.moving_average import calculate_ma_batch
    ma_df = calculate_ma_batch(health_df)
    charts["ma_crossover"] = plot_ma_crossover(
        ma_df,
        os.path.join(output_dir, "ma_crossover.png"),
        dept_ids=dept_ids
    )

    # 4. 科室对比图
    charts["dept_comparison"] = plot_dept_comparison(
        health_df,
        dept_ids,
        os.path.join(output_dir, "dept_comparison.png")
    )

    return charts
