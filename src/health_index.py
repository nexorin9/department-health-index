"""
健康指数计算模块
根据标准化后的指标和权重配置，计算每个科室每天的综合健康指数
"""

import pandas as pd
import numpy as np
from typing import Dict, Any


def calculate_health_index(normalized_df: pd.DataFrame, weights: Dict[str, float]) -> pd.DataFrame:
    """
    根据标准化后的指标和权重配置，计算综合健康指数

    健康指数 = sum(normalized_indicator * weight) for each indicator

    Args:
        normalized_df: pandas DataFrame，包含标准化后的指标列（normalized_* 前缀）
        weights: 权重字典，如 {"bed_turnover": 0.2, "outpatient_vol": 0.15, ...}
                或包含 'weights' 键的完整配置字典

    Returns:
        pandas DataFrame，包含以下列：
        - date: 日期
        - dept_id: 科室编码
        - dept_name: 科室名称
        - health_index: 综合健康指数（0-100）
    """
    result = normalized_df[["date", "dept_id", "dept_name"]].copy()

    # 处理 weights 可能是完整配置或仅权重字典的情况
    if "weights" in weights:
        weight_dict = weights["weights"]
    else:
        weight_dict = weights

    # 构建加权健康指数
    health_index = pd.Series(0.0, index=normalized_df.index)

    for indicator, weight in weight_dict.items():
        normalized_col = f"normalized_{indicator}"
        if normalized_col in normalized_df.columns:
            health_index += normalized_df[normalized_col] * weight
        else:
            # 如果没有标准化列，跳过该指标但发出警告
            print(f"警告: 找不到标准化列 {normalized_col}，已忽略")

    # 确保指数在0-100区间内（由于标准化确保了这点，但做边界保护）
    health_index = health_index.clip(0, 100)

    result["health_index"] = health_index

    return result.reset_index(drop=True)


def calculate_index_by_dept(df: pd.DataFrame, weights: Dict[str, float]) -> pd.DataFrame:
    """
    按科室计算健康指数序列

    该函数先对数据进行标准化，再计算健康指数

    Args:
        df: pandas DataFrame，包含原始KPI数据和标准化指标
        weights: 权重字典

    Returns:
        pandas DataFrame，按科室分组，包含每个科室的健康指数时间序列
        列：date, dept_id, dept_name, health_index
    """
    # 如果数据已经标准化（包含normalized_列），直接计算
    if "normalized_bed_turnover" in df.columns:
        normalized_df = df
    else:
        # 需要先标准化（这里假设调用者已经处理了标准化）
        raise ValueError("数据未标准化，请先使用 normalizer.normalize_all() 处理")

    # 计算健康指数
    health_df = calculate_health_index(normalized_df, weights)

    # 按科室和日期排序
    health_df = health_df.sort_values(["dept_id", "date"]).reset_index(drop=True)

    return health_df


def get_dept_index_stats(health_df: pd.DataFrame) -> pd.DataFrame:
    """
    获取各科室健康指数统计信息

    Args:
        health_df: 健康指数 DataFrame（由 calculate_health_index 返回）

    Returns:
        pandas DataFrame，包含各科室的统计信息：
        - dept_id: 科室编码
        - dept_name: 科室名称
        - avg_index: 平均健康指数
        - min_index: 最低健康指数
        - max_index: 最高健康指数
        - std_index: 健康指数标准差
        - latest_index: 最新一天的健康指数
    """
    stats = health_df.groupby(["dept_id", "dept_name"])["health_index"].agg([
        ("avg_index", "mean"),
        ("min_index", "min"),
        ("max_index", "max"),
        ("std_index", "std"),
    ])

    # 获取每个科室最新一天的健康指数
    latest = health_df.sort_values("date").groupby("dept_id").last()[["health_index"]]
    latest.columns = ["latest_index"]

    stats = stats.join(latest)
    stats = stats.reset_index()

    return stats


def calculate_index_change(health_df: pd.DataFrame) -> pd.DataFrame:
    """
    计算健康指数的变化（较昨日）

    Args:
        health_df: 健康指数 DataFrame

    Returns:
        pandas DataFrame，新增 index_change 列（当日较昨日变化）
    """
    result = health_df.copy()
    result = result.sort_values(["dept_id", "date"])

    # 按科室计算较昨日变化
    result["index_change"] = result.groupby("dept_id")["health_index"].diff()

    return result


def calculate_market_index(health_df: pd.DataFrame) -> pd.DataFrame:
    """
    计算大盘指数（全院每日平均健康指数）

    Args:
        health_df: 健康指数 DataFrame

    Returns:
        pandas DataFrame，包含：
        - date: 日期
        - market_index: 大盘健康指数（全院平均）
        - market_change: 较昨日变化
    """
    market = health_df.groupby("date")["health_index"].mean().reset_index()
    market.columns = ["date", "market_index"]

    # 计算大盘变化
    market["market_change"] = market["market_index"].diff()

    return market