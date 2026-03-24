"""
均线计算模块
实现技术分析均线计算：MA5（5日均线）和 MA20（20日均线）
识别多头发散（短期均线在长期均线上方）和空头发散
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional


def calculate_ma(series: pd.Series, window: int) -> pd.Series:
    """
    计算移动平均线

    Args:
        series: pandas Series，时序数据（按日期排序）
        window: 窗口大小（如5表示MA5，20表示MA20）

    Returns:
        pandas Series，与输入等长，前window-1个值为NaN
    """
    return series.rolling(window=window, min_periods=1).mean()


def calculate_ma_batch(df: pd.DataFrame, short_window: int = 5, long_window: int = 20) -> pd.DataFrame:
    """
    对所有科室计算 MA5 和 MA20

    Args:
        df: pandas DataFrame，包含健康指数数据，列：date, dept_id, dept_name, health_index
        short_window: 短期均线窗口，默认5
        long_window: 长期均线窗口，默认20

    Returns:
        pandas DataFrame，新增列：
        - ma_short: 短期均线（MA5）
        - ma_long: 长期均线（MA20）
        - ma_status: 均线状态（'多头发散' / '空头发散' / '中性'）
    """
    result = df.copy()
    result = result.sort_values(["dept_id", "date"])

    # 使用 groupby + transform 计算均线
    result["ma_short"] = result.groupby("dept_id")["health_index"].transform(
        lambda x: x.rolling(window=short_window, min_periods=1).mean()
    )
    result["ma_long"] = result.groupby("dept_id")["health_index"].transform(
        lambda x: x.rolling(window=long_window, min_periods=1).mean()
    )

    # 判断均线状态
    # 多头发散：短期均线 > 长期均线
    # 空头发散：短期均线 < 长期均线
    # 中性：两者相等或接近
    def get_ma_status(row):
        if pd.isna(row["ma_short"]) or pd.isna(row["ma_long"]):
            return "中性"
        diff = row["ma_short"] - row["ma_long"]
        threshold = 0.5  # 设置一个小的阈值避免频繁波动
        if diff > threshold:
            return "多头发散"
        elif diff < -threshold:
            return "空头发散"
        else:
            return "中性"

    result["ma_status"] = result.apply(get_ma_status, axis=1)

    return result.reset_index(drop=True)


def detect_ma_crossover(ma_df: pd.DataFrame, short_window: int = 5, long_window: int = 20) -> List[Dict]:
    """
    识别均线交叉事件（黄金交叉/死叉）

    Args:
        ma_df: pandas DataFrame，包含 ma_short, ma_long 列（由 calculate_ma_batch 返回）
        short_window: 短期均线窗口
        long_window: 长期均线窗口

    Returns:
        list of dict，每个元素包含：
        - dept_id: 科室编码
        - dept_name: 科室名称
        - date: 交叉日期
        - crossover_type: 交叉类型（'黄金交叉' / '死叉'）
        - ma_short: 交叉时短期均线值
        - ma_long: 交叉时长期均线值
    """
    if "ma_short" not in ma_df.columns or "ma_long" not in ma_df.columns:
        raise ValueError("数据缺少均线列，请先调用 calculate_ma_batch()")

    result = ma_df.copy()
    result = result.sort_values(["dept_id", "date"])

    crossover_events = []

    for dept_id, group in result.groupby("dept_id"):
        group = group.sort_values("date").reset_index(drop=True)

        for i in range(1, len(group)):
            prev_short = group.loc[i - 1, "ma_short"]
            prev_long = group.loc[i - 1, "ma_long"]
            curr_short = group.loc[i, "ma_short"]
            curr_long = group.loc[i, "ma_long"]

            # 检查是否发生交叉
            # 黄金交叉：短期均线从下方穿越到上方（之前 short < long，现在 short >= long）
            # 死叉：短期均线从上方穿越到下方（之前 short > long，现在 short <= long）
            if pd.isna(prev_short) or pd.isna(prev_long) or pd.isna(curr_short) or pd.isna(curr_long):
                continue

            # 黄金交叉
            if prev_short < prev_long and curr_short >= curr_long:
                crossover_events.append({
                    "dept_id": dept_id,
                    "dept_name": group.loc[i, "dept_name"],
                    "date": group.loc[i, "date"],
                    "crossover_type": "黄金交叉",
                    "ma_short": round(curr_short, 2),
                    "ma_long": round(curr_long, 2)
                })
            # 死叉
            elif prev_short > prev_long and curr_short <= curr_long:
                crossover_events.append({
                    "dept_id": dept_id,
                    "dept_name": group.loc[i, "dept_name"],
                    "date": group.loc[i, "date"],
                    "crossover_type": "死叉",
                    "ma_short": round(curr_short, 2),
                    "ma_long": round(curr_long, 2)
                })

    return crossover_events


def get_ma_summary(ma_df: pd.DataFrame) -> pd.DataFrame:
    """
    获取均线汇总信息

    Args:
        ma_df: pandas DataFrame，包含均线数据（由 calculate_ma_batch 返回）

    Returns:
        pandas DataFrame，每个科室的最新均线状态汇总：
        - dept_id: 科室编码
        - dept_name: 科室名称
        - latest_date: 最新数据日期
        - ma_short: 最新短期均线
        - ma_long: 最新长期均线
        - ma_status: 最新均线状态
        - trend: 趋势判断（'强势' / '弱势' / '中性'）
    """
    # 获取每个科室最新一天的数据
    latest = ma_df.sort_values("date").groupby("dept_id").last().reset_index()

    summary = latest[["dept_id", "dept_name", "date", "ma_short", "ma_long", "ma_status"]].copy()
    summary.columns = ["dept_id", "dept_name", "latest_date", "ma_short", "ma_long", "ma_status"]

    # 判断趋势
    # 如果多头发散且均线向上（短期 > 长期），判断为强势
    # 如果空头发散且均线向下（短期 < 长期），判断为弱势
    def get_trend(row):
        if pd.isna(row["ma_short"]) or pd.isna(row["ma_long"]):
            return "中性"
        if row["ma_status"] == "多头发散":
            return "强势"
        elif row["ma_status"] == "空头发散":
            return "弱势"
        else:
            return "中性"

    summary["trend"] = summary.apply(get_trend, axis=1)

    # 保留2位小数
    summary["ma_short"] = summary["ma_short"].round(2)
    summary["ma_long"] = summary["ma_long"].round(2)

    return summary


def get_ma_crossover_count(ma_df: pd.DataFrame) -> Dict:
    """
    统计各科室的均线交叉次数

    Args:
        ma_df: pandas DataFrame，包含均线数据

    Returns:
        dict，包含：
        - total_crossovers: 总交叉次数
        - golden_crosses: 黄金交叉次数
        - death_crosses: 死叉次数
        - by_dept: 按科室统计的交叉次数
    """
    crossovers = detect_ma_crossover(ma_df)

    if not crossovers:
        return {
            "total_crossovers": 0,
            "golden_crosses": 0,
            "death_crosses": 0,
            "by_dept": {}
        }

    golden_count = sum(1 for c in crossovers if c["crossover_type"] == "黄金交叉")
    death_count = sum(1 for c in crossovers if c["crossover_type"] == "死叉")

    by_dept = {}
    for c in crossovers:
        dept_id = c["dept_id"]
        if dept_id not in by_dept:
            by_dept[dept_id] = {"黄金交叉": 0, "死叉": 0, "total": 0}
        by_dept[dept_id][c["crossover_type"]] += 1
        by_dept[dept_id]["total"] += 1

    return {
        "total_crossovers": len(crossovers),
        "golden_crosses": golden_count,
        "death_crosses": death_count,
        "by_dept": by_dept
    }