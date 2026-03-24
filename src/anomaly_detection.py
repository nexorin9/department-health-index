"""
异常检测模块
检测科室健康指数的异常事件：指数突变、连续下跌、持续低迷
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class AnomalyEvent:
    """异常事件数据类"""
    dept_id: str
    dept_name: str
    date: str
    anomaly_type: str  # 'index_jump', 'consecutive_drop', 'sustained_low'
    severity: str       # 'critical', 'warning', 'info'
    description: str
    value: Optional[float] = None  # 异常的具体值（如变化幅度）
    details: Optional[Dict[str, Any]] = None  # 额外详情

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "dept_id": self.dept_id,
            "dept_name": self.dept_name,
            "date": self.date,
            "anomaly_type": self.anomaly_type,
            "severity": self.severity,
            "description": self.description,
            "value": self.value,
            "details": self.details
        }


def detect_index_jump(
    health_df: pd.DataFrame,
    std_threshold: float = 2.0,
    min_change: float = 1.0
) -> List[AnomalyEvent]:
    """
    检测单日指数突变（变化率阈值可配置）

    单日健康指数变化超过 N 倍标准差视为异常

    Args:
        health_df: 健康指数 DataFrame，包含 date, dept_id, dept_name, health_index 列
        std_threshold: 标准差倍数阈值，默认 2.0
        min_change: 最小变化幅度（绝对值），低于此值不触发告警

    Returns:
        异常事件列表
    """
    # 计算每日变化
    df = health_df.copy()
    df = df.sort_values(["dept_id", "date"])
    df["index_change"] = df.groupby("dept_id")["health_index"].diff()
    df["pct_change"] = df.groupby("dept_id")["health_index"].pct_change() * 100

    # 计算变化的标准差（按科室）
    change_std = df.groupby("dept_id")["index_change"].transform("std")

    anomalies = []

    for _, row in df.iterrows():
        if pd.isna(row["index_change"]) or pd.isna(change_std.get(_, 0)):
            continue

        change = row["index_change"]
        std_val = change_std.get(_, 0)

        # 检查是否超过阈值且变化幅度足够大
        if std_val > 0 and abs(change) > std_threshold * std_val and abs(change) >= min_change:
            # 判断严重程度
            severity = "critical" if abs(change) > 3 * std_val else "warning"

            # 判断是上涨还是下跌
            direction = "暴涨" if change > 0 else "暴跌"

            anomaly = AnomalyEvent(
                dept_id=row["dept_id"],
                dept_name=row["dept_name"],
                date=row["date"].strftime("%Y-%m-%d") if hasattr(row["date"], "strftime") else str(row["date"]),
                anomaly_type="index_jump",
                severity=severity,
                description=f"{row['dept_name']}健康指数{direction}，变化幅度 {change:.2f}（超过 {std_threshold}σ）",
                value=change,
                details={
                    "change": change,
                    "pct_change": row["pct_change"],
                    "std_threshold": std_threshold,
                    "threshold_value": std_threshold * std_val
                }
            )
            anomalies.append(anomaly)

    return anomalies


def detect_consecutive_drop(
    health_df: pd.DataFrame,
    consecutive_days: int = 3
) -> List[AnomalyEvent]:
    """
    检测连续下跌（连续N天下降）

    连续 N 天指数下降视为异常

    Args:
        health_df: 健康指数 DataFrame
        consecutive_days: 连续下跌天数阈值，默认 3

    Returns:
        异常事件列表
    """
    df = health_df.copy()
    df = df.sort_values(["dept_id", "date"])
    df["index_change"] = df.groupby("dept_id")["health_index"].diff()

    # 标记每天是否下跌
    df["is_drop"] = df["index_change"] < 0

    anomalies = []

    # 按科室分组处理
    for dept_id, dept_df in df.groupby("dept_id"):
        dept_name = dept_df["dept_name"].iloc[0]
        dates = dept_df["date"].tolist()
        changes = dept_df["index_change"].tolist()
        is_drop = dept_df["is_drop"].tolist()

        # 滑动窗口检测连续下跌
        i = 0
        while i <= len(is_drop) - consecutive_days:
            # 检查连续 consecutive_days 天是否都在下跌
            window_drops = is_drop[i:i + consecutive_days]

            if all(window_drops):
                # 计算总下跌幅度
                total_drop = sum(changes[i:i + consecutive_days])

                # 找到起始日期
                start_date = dates[i]
                end_date = dates[i + consecutive_days - 1]

                # 判断严重程度
                if consecutive_days >= 5 or abs(total_drop) > 15:
                    severity = "critical"
                elif consecutive_days >= 4 or abs(total_drop) > 10:
                    severity = "warning"
                else:
                    severity = "info"

                anomaly = AnomalyEvent(
                    dept_id=dept_id,
                    dept_name=dept_name,
                    date=start_date.strftime("%Y-%m-%d") if hasattr(start_date, "strftime") else str(start_date),
                    anomaly_type="consecutive_drop",
                    severity=severity,
                    description=f"{dept_name}连续{consecutive_days}天下跌（{start_date.strftime('%m-%d') if hasattr(start_date, 'strftime') else start_date}至{end_date.strftime('%m-%d') if hasattr(end_date, 'strftime') else end_date}），累计跌幅 {total_drop:.2f}",
                    value=total_drop,
                    details={
                        "start_date": start_date.strftime("%Y-%m-%d") if hasattr(start_date, "strftime") else str(start_date),
                        "end_date": end_date.strftime("%Y-%m-%d") if hasattr(end_date, "strftime") else str(end_date),
                        "consecutive_days": consecutive_days,
                        "total_drop": total_drop,
                        "daily_changes": changes[i:i + consecutive_days]
                    }
                )
                anomalies.append(anomaly)

                # 跳过这一段连续下跌，避免重复检测
                i += consecutive_days
            else:
                i += 1

    return anomalies


def detect_sustained_low(
    health_df: pd.DataFrame,
    days_threshold: int = 5,
    std_threshold: float = 1.0
) -> List[AnomalyEvent]:
    """
    检测持续低迷（指数低于全院均值超过N天）

    指数低于全院均值 1 倍标准差以下超过 M 天视为异常

    Args:
        health_df: 健康指数 DataFrame
        days_threshold: 持续低迷天数阈值，默认 5
        std_threshold: 标准差倍数阈值，默认 1.0

    Returns:
        异常事件列表
    """
    df = health_df.copy()

    # 计算每日全院均值和标准差
    daily_stats = df.groupby("date")["health_index"].agg(["mean", "std"]).reset_index()
    daily_stats.columns = ["date", "daily_mean", "daily_std"]

    # 合并统计信息到原始数据
    df = df.merge(daily_stats, on="date")

    # 计算每个科室偏离均值的程度
    df["deviation"] = df["health_index"] - df["daily_mean"]
    df["is_low"] = df["deviation"] < -std_threshold * df["daily_std"]

    anomalies = []

    # 按科室分组处理
    for dept_id, dept_df in df.groupby("dept_id"):
        dept_name = dept_df["dept_name"].iloc[0]
        dept_df = dept_df.sort_values("date")

        dates = dept_df["date"].tolist()
        is_low = dept_df["is_low"].tolist()
        deviations = dept_df["deviation"].tolist()
        indices = dept_df["health_index"].tolist()

        # 滑动窗口检测持续低迷
        i = 0
        while i <= len(is_low) - days_threshold:
            window_low = is_low[i:i + days_threshold]

            if all(window_low):
                # 计算平均偏离程度
                avg_deviation = sum(deviations[i:i + days_threshold]) / days_threshold
                latest_index = indices[i + days_threshold - 1]
                latest_date = dates[i + days_threshold - 1]

                # 判断严重程度
                if days_threshold >= 10 or avg_deviation < -2 * std_threshold:
                    severity = "critical"
                elif days_threshold >= 7 or avg_deviation < -1.5 * std_threshold:
                    severity = "warning"
                else:
                    severity = "info"

                start_date = dates[i]
                end_date = dates[i + days_threshold - 1]

                anomaly = AnomalyEvent(
                    dept_id=dept_id,
                    dept_name=dept_name,
                    date=start_date.strftime("%Y-%m-%d") if hasattr(start_date, "strftime") else str(start_date),
                    anomaly_type="sustained_low",
                    severity=severity,
                    description=f"{dept_name}持续{days_threshold}天低于均值（{start_date.strftime('%m-%d') if hasattr(start_date, 'strftime') else start_date}至{end_date.strftime('%m-%d') if hasattr(end_date, 'strftime') else end_date}），最新指数 {latest_index:.2f}",
                    value=latest_index,
                    details={
                        "start_date": start_date.strftime("%Y-%m-%d") if hasattr(start_date, "strftime") else str(start_date),
                        "end_date": end_date.strftime("%Y-%m-%d") if hasattr(end_date, "strftime") else str(end_date),
                        "days_threshold": days_threshold,
                        "std_threshold": std_threshold,
                        "avg_deviation": avg_deviation,
                        "latest_index": latest_index,
                        "daily_means": dept_df["daily_mean"].tolist()[i:i + days_threshold]
                    }
                )
                anomalies.append(anomaly)

                # 跳过这一段持续低迷
                i += days_threshold
            else:
                i += 1

    return anomalies


def detect_all_anomalies(
    health_df: pd.DataFrame,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, List[AnomalyEvent]]:
    """
    综合异常检测，检测所有类型的异常

    Args:
        health_df: 健康指数 DataFrame
        config: 异常检测配置，如果为 None 使用默认配置

    Returns:
        字典，包含各类异常事件列表：
        {
            'index_jump': [...],
            'consecutive_drop': [...],
            'sustained_low': [...]
        }
    """
    if config is None:
        # 默认配置
        config = {
            "index_jump": {"std_threshold": 2.0, "min_change": 1.0},
            "consecutive_drop": {"consecutive_days": 3},
            "sustained_low": {"days_threshold": 5, "std_threshold": 1.0}
        }

    # 检测各类异常
    jump_anomalies = detect_index_jump(
        health_df,
        std_threshold=config.get("index_jump", {}).get("std_threshold", 2.0),
        min_change=config.get("index_jump", {}).get("min_change", 1.0)
    )

    drop_anomalies = detect_consecutive_drop(
        health_df,
        consecutive_days=config.get("consecutive_drop", {}).get("consecutive_days", 3)
    )

    low_anomalies = detect_sustained_low(
        health_df,
        days_threshold=config.get("sustained_low", {}).get("days_threshold", 5),
        std_threshold=config.get("sustained_low", {}).get("std_threshold", 1.0)
    )

    return {
        "index_jump": jump_anomalies,
        "consecutive_drop": drop_anomalies,
        "sustained_low": low_anomalies
    }


def get_all_anomaly_events(
    health_df: pd.DataFrame,
    config: Optional[Dict[str, Any]] = None
) -> List[AnomalyEvent]:
    """
    获取所有异常事件的扁平列表

    Args:
        health_df: 健康指数 DataFrame
        config: 异常检测配置

    Returns:
        所有异常事件列表，按严重程度和日期排序
    """
    anomaly_dict = detect_all_anomalies(health_df, config)

    all_events = []
    all_events.extend(anomaly_dict["index_jump"])
    all_events.extend(anomaly_dict["consecutive_drop"])
    all_events.extend(anomaly_dict["sustained_low"])

    # 按严重程度和日期排序
    severity_order = {"critical": 0, "warning": 1, "info": 2}

    all_events.sort(key=lambda x: (
        severity_order.get(x.severity, 3),
        x.date
    ))

    return all_events


def format_anomaly_report(anomalies: List[AnomalyEvent]) -> str:
    """
    格式化异常事件列表为可读文本报告

    Args:
        anomalies: 异常事件列表

    Returns:
        格式化的文本报告
    """
    if not anomalies:
        return "未检测到异常事件 ✅"

    # 按类型分组统计
    by_type = {}
    for a in anomalies:
        if a.anomaly_type not in by_type:
            by_type[a.anomaly_type] = []
        by_type[a.anomaly_type].append(a)

    lines = []
    lines.append(f"检测到 {len(anomalies)} 个异常事件：\n")

    for anomaly_type, events in by_type.items():
        type_names = {
            "index_jump": "📈 指数突变",
            "consecutive_drop": "📉 连续下跌",
            "sustained_low": "⏰ 持续低迷"
        }
        lines.append(f"### {type_names.get(anomaly_type, anomaly_type)} ({len(events)} 个)")

        # 按严重程度分组
        by_severity = {}
        for e in events:
            if e.severity not in by_severity:
                by_severity[e.severity] = []
            by_severity[e.severity].append(e)

        for severity in ["critical", "warning", "info"]:
            if severity in by_severity:
                severity_names = {"critical": "🔴 严重", "warning": "🟡 警告", "info": "🔵 提示"}
                lines.append(f"\n{severity_names.get(severity, severity)}：")
                for e in by_severity[severity]:
                    lines.append(f"  - {e.description}")

        lines.append("")

    return "\n".join(lines)


def get_anomaly_summary(anomalies: List[AnomalyEvent]) -> Dict[str, Any]:
    """
    获取异常事件摘要统计

    Args:
        anomalies: 异常事件列表

    Returns:
        摘要统计字典
    """
    if not anomalies:
        return {
            "total": 0,
            "by_type": {},
            "by_severity": {},
            "by_dept": {}
        }

    by_type = {}
    by_severity = {}
    by_dept = {}

    for a in anomalies:
        # 按类型统计
        if a.anomaly_type not in by_type:
            by_type[a.anomaly_type] = 0
        by_type[a.anomaly_type] += 1

        # 按严重程度统计
        if a.severity not in by_severity:
            by_severity[a.severity] = 0
        by_severity[a.severity] += 1

        # 按科室统计
        if a.dept_id not in by_dept:
            by_dept[a.dept_id] = {"name": a.dept_name, "count": 0}
        by_dept[a.dept_id]["count"] += 1

    return {
        "total": len(anomalies),
        "by_type": by_type,
        "by_severity": by_severity,
        "by_dept": by_dept
    }