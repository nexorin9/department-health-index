"""
大盘汇总模块
计算全院当日平均健康指数、指数涨跌、强势科室和弱势科室
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple


def calculate_market_summary(health_df: pd.DataFrame) -> Dict[str, Any]:
    """
    计算大盘汇总指标

    Args:
        health_df: 健康指数 DataFrame，包含 date, dept_id, dept_name, health_index 列

    Returns:
        字典，包含：
        - date: 最新日期
        - market_index: 全院平均健康指数
        - market_change: 较昨日变化
        - market_change_pct: 变化百分比
        - trend: 涨跌趋势（up/down/stable）
        - total_depts: 科室总数
        - rising_depts: 上涨科室数
        - falling_depts: 下跌科室数
        - stable_depts: 平稳科室数
    """
    # 获取最新日期
    latest_date = health_df["date"].max()
    yesterday = pd.to_datetime(latest_date) - pd.Timedelta(days=1)

    # 转换为datetime以便比较
    health_df = health_df.copy()
    health_df["date"] = pd.to_datetime(health_df["date"])

    # 过滤最新日期和昨日数据
    latest_data = health_df[health_df["date"] == latest_date]
    yesterday_data = health_df[health_df["date"] == yesterday]

    # 计算大盘平均指数
    market_index = latest_data["health_index"].mean()

    # 计算大盘变化
    if len(yesterday_data) > 0:
        yesterday_market_index = yesterday_data["health_index"].mean()
        market_change = market_index - yesterday_market_index
        if yesterday_market_index > 0:
            market_change_pct = (market_change / yesterday_market_index) * 100
        else:
            market_change_pct = 0.0
    else:
        market_change = 0.0
        market_change_pct = 0.0

    # 判断涨跌趋势
    if market_change > 0.5:
        trend = "up"
    elif market_change < -0.5:
        trend = "down"
    else:
        trend = "stable"

    # 计算各状态科室数量
    if len(yesterday_data) > 0:
        # 按科室合并最新和昨日数据
        merged = latest_data[["dept_id", "health_index"]].merge(
            yesterday_data[["dept_id", "health_index"]],
            on="dept_id",
            suffixes=("_today", "_yesterday")
        )

        merged["change"] = merged["health_index_today"] - merged["health_index_yesterday"]

        rising_depts = len(merged[merged["change"] > 0.5])
        falling_depts = len(merged[merged["change"] < -0.5])
        stable_depts = len(merged) - rising_depts - falling_depts
    else:
        rising_depts = 0
        falling_depts = 0
        stable_depts = len(latest_data)

    total_depts = len(latest_data)

    return {
        "date": latest_date,
        "market_index": round(market_index, 2),
        "market_change": round(market_change, 2),
        "market_change_pct": round(market_change_pct, 2),
        "trend": trend,
        "total_depts": total_depts,
        "rising_depts": rising_depts,
        "falling_depts": falling_depts,
        "stable_depts": stable_depts,
    }


def get_top_depts(health_df: pd.DataFrame, n: int = 3) -> pd.DataFrame:
    """
    获取指数最高的N个科室

    Args:
        health_df: 健康指数 DataFrame
        n: 返回数量，默认3

    Returns:
        DataFrame，包含指数最高的N个科室信息：
        - dept_id: 科室编码
        - dept_name: 科室名称
        - health_index: 健康指数
        - rank: 排名
    """
    # 获取最新日期
    latest_date = health_df["date"].max()

    # 过滤最新日期数据
    latest_data = health_df[health_df["date"] == latest_date].copy()

    # 按健康指数降序排序
    top_depts = latest_data.nlargest(n, "health_index")[["dept_id", "dept_name", "health_index"]]

    # 添加排名
    top_depts = top_depts.reset_index(drop=True)
    top_depts["rank"] = range(1, len(top_depts) + 1)

    return top_depts


def get_bottom_depts(health_df: pd.DataFrame, n: int = 3) -> pd.DataFrame:
    """
    获取指数最低的N个科室

    Args:
        health_df: 健康指数 DataFrame
        n: 返回数量，默认3

    Returns:
        DataFrame，包含指数最低的N个科室信息：
        - dept_id: 科室编码
        - dept_name: 科室名称
        - health_index: 健康指数
        - rank: 排名（倒序）
    """
    # 获取最新日期
    latest_date = health_df["date"].max()

    # 过滤最新日期数据
    latest_data = health_df[health_df["date"] == latest_date].copy()

    # 按健康指数升序排序
    bottom_depts = latest_data.nsmallest(n, "health_index")[["dept_id", "dept_name", "health_index"]]

    # 添加排名（倒序，越低越靠前）
    bottom_depts = bottom_depts.reset_index(drop=True)
    bottom_depts["rank"] = range(1, len(bottom_depts) + 1)

    return bottom_depts


def get_dept_index_series(health_df: pd.DataFrame, dept_id: str) -> pd.DataFrame:
    """
    获取指定科室的健康指数时间序列

    Args:
        health_df: 健康指数 DataFrame
        dept_id: 科室编码

    Returns:
        DataFrame，包含该科室的健康指数时间序列
    """
    dept_data = health_df[health_df["dept_id"] == dept_id].copy()
    dept_data = dept_data.sort_values("date")
    return dept_data[["date", "dept_id", "dept_name", "health_index"]]


def calculate_market_trend(health_df: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """
    计算大盘趋势（多日移动平均）

    Args:
        health_df: 健康指数 DataFrame
        window: 移动窗口大小，默认5天

    Returns:
        DataFrame，包含：
        - date: 日期
        - market_index: 当日大盘指数
        - market_ma: 移动平均指数
        - market_trend: 趋势方向（up/down/stable）
    """
    # 计算每日大盘平均指数
    daily_market = health_df.groupby("date")["health_index"].mean().reset_index()
    daily_market.columns = ["date", "market_index"]
    daily_market = daily_market.sort_values("date")

    # 计算移动平均
    daily_market["market_ma"] = daily_market["market_index"].rolling(window=window, min_periods=1).mean()

    # 判断趋势
    daily_market["trend"] = "stable"
    for i in range(1, len(daily_market)):
        if daily_market.loc[i, "market_ma"] > daily_market.loc[i - 1, "market_ma"] + 0.3:
            daily_market.loc[i, "trend"] = "up"
        elif daily_market.loc[i, "market_ma"] < daily_market.loc[i - 1, "market_ma"] - 0.3:
            daily_market.loc[i, "trend"] = "down"

    return daily_market


def format_market_summary_text(summary: Dict[str, Any]) -> str:
    """
    格式化大盘汇总为可读文本

    Args:
        summary: calculate_market_summary 返回的字典

    Returns:
        格式化的文本字符串
    """
    trend_emoji = {
        "up": "上涨",
        "down": "下跌",
        "stable": "平稳"
    }

    trend_icon = {
        "up": "📈",
        "down": "📉",
        "stable": "➡️"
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

    trend_text = trend_emoji.get(trend, "平稳")
    trend_icon_text = trend_icon.get(trend, "➡️")

    # 格式化变化
    if change >= 0:
        change_str = f"+{change:.2f}"
        change_pct_str = f"+{change_pct:.2f}%"
    else:
        change_str = f"{change:.2f}"
        change_pct_str = f"{change_pct:.2f}%"

    text = f"""大盘日报 - {date_str}
{'=' * 30}
{trend_icon_text} 大盘健康指数: {market_index:.2f} ({change_str}, {change_pct_str})
趋势: {trend_text}
科室总数: {total}
涨跌分布: 📈上涨{rising} | 📉下跌{falling} | ➡️平稳{stable}
"""

    return text