"""
文本报告生成模块
生成大盘日报（今日概况、涨跌统计、异常科室列表），使用中文输出，包含emoji图标增强可读性
"""

import pandas as pd
from typing import Dict, Any, List, Optional
from datetime import datetime

try:
    from .anomaly_detection import AnomalyEvent, get_all_anomaly_events, get_anomaly_summary
    from .market_summary import calculate_market_summary, get_top_depts, get_bottom_depts, format_market_summary_text
    from .moving_average import get_ma_summary, calculate_ma_batch
except ImportError:
    # 当作为独立脚本运行时使用绝对导入
    from anomaly_detection import AnomalyEvent, get_all_anomaly_events, get_anomaly_summary
    from market_summary import calculate_market_summary, get_top_depts, get_bottom_depts, format_market_summary_text
    from moving_average import get_ma_summary, calculate_ma_batch


def generate_market_report(
    health_df: pd.DataFrame,
    weights: Dict[str, Any],
    config: Optional[Dict[str, Any]] = None
) -> str:
    """
    生成大盘日报文本

    Args:
        health_df: 健康指数 DataFrame
        weights: 权重配置
        config: 异常检测配置

    Returns:
        格式化的大盘日报文本
    """
    # 计算大盘汇总
    summary = calculate_market_summary(health_df)

    # 获取所有异常事件
    anomalies = get_all_anomaly_events(health_df, config)

    # 获取强势和弱势科室
    top_depts = get_top_depts(health_df, n=3)
    bottom_depts = get_bottom_depts(health_df, n=3)

    # 生成各部分报告
    lines = []

    # 1. 大盘概览
    lines.append(generate_market_overview(summary))

    # 2. 科室排行
    lines.append(generate_dept_ranking(top_depts, bottom_depts))

    # 3. 均线状态
    lines.append(generate_ma_status(health_df))

    # 4. 异常告警
    lines.append(generate_anomaly_section(anomalies))

    return "\n\n".join(lines)


def generate_market_overview(summary: Dict[str, Any]) -> str:
    """
    生成大盘概览部分

    Args:
        summary: 大盘汇总数据

    Returns:
        格式化的大盘概览文本
    """
    trend_emoji = {
        "up": "📈",
        "down": "📉",
        "stable": "➡️"
    }

    trend_text = {
        "up": "上涨",
        "down": "下跌",
        "stable": "平稳"
    }

    date_str = summary["date"]
    market_index = summary["market_index"]
    change = summary["market_change"]
    change_pct = summary["market_change_pct"]
    trend = summary["trend"]
    total = summary["total_depts"]
    rising = summary["rising_depts"]
    falling = summary["falling_depts"]
    stable = summary["stable_depts"]

    icon = trend_emoji.get(trend, "➡️")
    trend_str = trend_text.get(trend, "平稳")

    # 格式化变化
    if change >= 0:
        change_str = f"+{change:.2f}"
        change_pct_str = f"+{change_pct:.2f}%"
    else:
        change_str = f"{change:.2f}"
        change_pct_str = f"{change_pct:.2f}%"

    lines = [
        f"# 🏥 大盘日报 - {date_str}",
        "=" * 40,
        f"{icon} **大盘健康指数**: {market_index:.2f}",
        f"   较昨日: {change_str} ({change_pct_str}) | 趋势: {trend_str}",
        "",
        f"📊 **科室总览**: {total} 个科室",
        f"   📈 上涨: {rising} | 📉 下跌: {falling} | ➡️ 平稳: {stable}",
    ]

    return "\n".join(lines)


def generate_dept_ranking(top_depts: pd.DataFrame, bottom_depts: pd.DataFrame) -> str:
    """
    生成科室排行部分

    Args:
        top_depts: 强势科室 DataFrame
        bottom_depts: 弱势科室 DataFrame

    Returns:
        格式化的科室排行文本
    """
    lines = [
        "",
        "## 🏆 科室排行",
        "-" * 40,
    ]

    # 强势科室
    lines.append("### 📈 强势科室 TOP 3")
    if len(top_depts) > 0:
        for _, row in top_depts.iterrows():
            rank = int(row["rank"])
            name = row["dept_name"]
            index_val = row["health_index"]
            lines.append(f"  {rank}. **{name}** - 健康指数: {index_val:.2f}")
    else:
        lines.append("  暂无数据")

    # 弱势科室
    lines.append("")
    lines.append("### ⚠️ 弱势科室 (需关注)")
    if len(bottom_depts) > 0:
        for _, row in bottom_depts.iterrows():
            rank = int(row["rank"])
            name = row["dept_name"]
            index_val = row["health_index"]
            lines.append(f"  {rank}. **{name}** - 健康指数: {index_val:.2f}")
    else:
        lines.append("  暂无数据")

    return "\n".join(lines)


def generate_ma_status(health_df: pd.DataFrame) -> str:
    """
    生成均线状态部分

    Args:
        health_df: 健康指数 DataFrame

    Returns:
        格式化的均线状态文本
    """
    lines = [
        "",
        "## 📊 均线状态",
        "-" * 40,
    ]

    # 获取均线汇总
    ma_df = health_df.copy()
    # 需要先计算均线数据
    try:
        from .moving_average import calculate_ma_batch, get_ma_summary
    except ImportError:
        from moving_average import calculate_ma_batch, get_ma_summary

    ma_data = calculate_ma_batch(ma_df)
    ma_summary = get_ma_summary(ma_data)

    # 按状态分组统计
    status_counts = {
        "强势": 0,
        "弱势": 0,
        "中性": 0
    }

    for _, row in ma_summary.iterrows():
        trend = row.get("trend", "中性")
        if trend in status_counts:
            status_counts[trend] += 1

    lines.append(f"### 整体均线分布")
    lines.append(f"- 📈 多头发散 (强势): {status_counts['强势']} 个科室")
    lines.append(f"- 📉 空头发散 (弱势): {status_counts['弱势']} 个科室")
    lines.append(f"- ➡️ 中性: {status_counts['中性']} 个科室")

    # 列出强势和弱势科室
    strong_depts = ma_summary[ma_summary["trend"] == "强势"]["dept_name"].tolist()
    weak_depts = ma_summary[ma_summary["trend"] == "弱势"]["dept_name"].tolist()

    if strong_depts:
        lines.append(f"\n**强势科室**: {', '.join(strong_depts[:5])}")
    if weak_depts:
        lines.append(f"**弱势科室**: {', '.join(weak_depts[:5])}")

    return "\n".join(lines)


def generate_anomaly_section(anomalies: List[AnomalyEvent]) -> str:
    """
    生成异常告警部分

    Args:
        anomalies: 异常事件列表

    Returns:
        格式化的异常告警文本
    """
    lines = [
        "",
        "## 🚨 异常告警",
        "-" * 40,
    ]

    if not anomalies:
        lines.append("\n✅ 今日未检测到异常告警")
        return "\n".join(lines)

    # 按严重程度分组
    by_severity = {
        "critical": [],
        "warning": [],
        "info": []
    }

    for a in anomalies:
        if a.severity in by_severity:
            by_severity[a.severity].append(a)

    # 统计摘要
    total = len(anomalies)
    critical_count = len(by_severity["critical"])
    warning_count = len(by_severity["warning"])
    info_count = len(by_severity["info"])

    lines.append(f"\n共检测到 **{total}** 个异常事件：")
    lines.append(f"- 🔴 严重: {critical_count} 个")
    lines.append(f"- 🟡 警告: {warning_count} 个")
    lines.append(f"- 🔵 提示: {info_count} 个")

    # 按严重程度详细列出
    severity_order = ["critical", "warning", "info"]
    severity_names = {
        "critical": "🔴 严重告警",
        "warning": "🟡 警告",
        "info": "🔵 提示"
    }

    for severity in severity_order:
        events = by_severity[severity]
        if not events:
            continue

        lines.append(f"\n### {severity_names[severity]}")
        for event in events[:10]:  # 限制每个级别最多显示10个
            date = event.date
            dept = event.dept_name
            desc = event.description
            lines.append(f"- **[{date}]** {dept}: {desc}")

        if len(events) > 10:
            lines.append(f"- ... 还有 {len(events) - 10} 个异常")

    return "\n".join(lines)


def format_dept_table(health_df: pd.DataFrame, n: int = 10) -> str:
    """
    格式化科室指数表格（用于展示）

    Args:
        health_df: 健康指数 DataFrame
        n: 显示前N个科室

    Returns:
        格式化的表格文本（Markdown格式）
    """
    # 获取最新日期的数据
    latest_date = health_df["date"].max()
    latest_data = health_df[health_df["date"] == latest_date].copy()

    # 按健康指数排序
    latest_data = latest_data.sort_values("health_index", ascending=False)

    # 取前N个
    top_n = latest_data.head(n)

    lines = [
        f"\n## 📋 科室健康指数明细 ({latest_date})",
        "-" * 50,
        "| 排名 | 科室编码 | 科室名称 | 健康指数 |",
        "|:---:|:---:|:---|:---:|"
    ]

    rank = 1
    for _, row in top_n.iterrows():
        lines.append(f"| {rank} | {row['dept_id']} | {row['dept_name']} | {row['health_index']:.2f} |")
        rank += 1

    return "\n".join(lines)


def format_anomaly_list(
    anomalies: List[AnomalyEvent],
    min_severity: Optional[str] = None
) -> str:
    """
    格式化异常事件列表

    Args:
        anomalies: 异常事件列表
        min_severity: 最小严重程度过滤（'critical', 'warning', 'info'）

    Returns:
        格式化的异常列表文本
    """
    if not anomalies:
        return "✅ 暂无异常告警"

    # 严重程度过滤
    severity_order = ["critical", "warning", "info"]
    if min_severity:
        if min_severity in severity_order:
            min_idx = severity_order.index(min_severity)
            anomalies = [a for a in anomalies if a.severity in severity_order[min_idx:]]

    # 按严重程度和日期排序
    anomalies = sorted(anomalies, key=lambda x: (
        severity_order.index(x.severity) if x.severity in severity_order else 3,
        x.date
    ))

    lines = ["\n## 🚨 异常告警列表", "-" * 50]

    # 按严重程度分组显示
    for severity in severity_order:
        filtered = [a for a in anomalies if a.severity == severity]
        if not filtered:
            continue

        severity_icons = {"critical": "🔴", "warning": "🟡", "info": "🔵"}
        severity_names = {"critical": "严重", "warning": "警告", "info": "提示"}

        lines.append(f"\n### {severity_icons.get(severity, '⚪')} {severity_names.get(severity, severity)} ({len(filtered)}个)")
        lines.append("")

        for a in filtered:
            lines.append(f"- [{a.date}] **{a.dept_name}**: {a.description}")

    return "\n".join(lines)


def format_json_output(
    health_df: pd.DataFrame,
    anomalies: List[AnomalyEvent],
    summary: Dict[str, Any]
) -> Dict[str, Any]:
    """
    格式化输出为 JSON 结构（便于程序读取）

    Args:
        health_df: 健康指数 DataFrame
        anomalies: 异常事件列表
        summary: 大盘汇总数据

    Returns:
        JSON 友好的字典结构
    """
    # 获取最新日期数据
    latest_date = health_df["date"].max()
    # 转换为字符串以确保JSON可序列化
    latest_date_str = latest_date.strftime("%Y-%m-%d") if hasattr(latest_date, "strftime") else str(latest_date)
    latest_data = health_df[health_df["date"] == latest_date]

    # 科室排行
    top_depts = get_top_depts(health_df, n=3)
    bottom_depts = get_bottom_depts(health_df, n=3)

    return {
        "date": latest_date_str,
        "market": {
            "index": summary["market_index"],
            "change": summary["market_change"],
            "change_pct": summary["market_change_pct"],
            "trend": summary["trend"],
        },
        "dept_stats": {
            "total": summary["total_depts"],
            "rising": summary["rising_depts"],
            "falling": summary["falling_depts"],
            "stable": summary["stable_depts"],
        },
        "top_depts": top_depts.to_dict(orient="records"),
        "bottom_depts": bottom_depts.to_dict(orient="records"),
        "anomalies": {
            "total": len(anomalies),
            "by_severity": {
                "critical": len([a for a in anomalies if a.severity == "critical"]),
                "warning": len([a for a in anomalies if a.severity == "warning"]),
                "info": len([a for a in anomalies if a.severity == "info"]),
            },
            "events": [a.to_dict() for a in anomalies]
        }
    }


def generate_full_report(
    health_df: pd.DataFrame,
    weights: Dict[str, Any],
    config: Optional[Dict[str, Any]] = None
) -> str:
    """
    生成完整的大盘分析报告

    Args:
        health_df: 健康指数 DataFrame
        weights: 权重配置
        config: 异常检测配置

    Returns:
        完整的 Markdown 格式报告
    """
    # 计算大盘汇总
    summary = calculate_market_summary(health_df)

    # 获取所有异常事件
    anomalies = get_all_anomaly_events(health_df, config)

    # 获取强势和弱势科室
    top_depts = get_top_depts(health_df, n=3)
    bottom_depts = get_bottom_depts(health_df, n=3)

    lines = []

    # 报告头部
    date_str = summary["date"]
    lines.append(f"# 🏥 科室大盘健康指数日报")
    lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**数据日期**: {date_str}")
    lines.append("")
    lines.append("---")

    # 1. 大盘概览
    lines.append(generate_market_overview(summary))

    # 2. 科室排行
    lines.append(generate_dept_ranking(top_depts, bottom_depts))

    # 3. 均线状态
    lines.append(generate_ma_status(health_df))

    # 4. 异常告警
    lines.append(generate_anomaly_section(anomalies))

    # 5. 科室明细
    lines.append(format_dept_table(health_df))

    # 报告尾部
    lines.append("")
    lines.append("---")
    lines.append("*本报告由科室大盘指数可视化系统自动生成*")

    return "\n\n".join(lines)