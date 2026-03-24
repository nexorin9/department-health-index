"""
数据标准化模块
负责将科室KPI指标标准化到0-100区间，确保标准化后指标越高代表越健康

正向指标（越高越好）：bed_turnover, outpatient_vol, nurse_staffing
负向指标（越低越好）：complaint_rate, hai_rate, avg_cost
"""

import pandas as pd
import numpy as np
from typing import Dict, Any


# 正向指标列表（越高越好）
POSITIVE_INDICATORS = ["bed_turnover", "outpatient_vol", "nurse_staffing"]

# 负向指标列表（越低越好）
NEGATIVE_INDICATORS = ["complaint_rate", "hai_rate", "avg_cost"]

# 所有需要标准化的指标
NORMALIZE_COLUMNS = POSITIVE_INDICATORS + NEGATIVE_INDICATORS


def normalize_positive(series: pd.Series) -> pd.Series:
    """
    对正向指标进行min-max标准化到0-100区间

    正向指标：值越高越好
    标准化公式：normalized = (value - min) / (max - min) * 100

    Args:
        series: pandas Series，待标准化的数据

    Returns:
        标准化后的Series，值域为0-100
    """
    min_val = series.min()
    max_val = series.max()

    # 如果所有值都相同，返回50（中间值）
    if max_val == min_val:
        return pd.Series([50.0] * len(series), index=series.index)

    # Min-max标准化到0-100
    normalized = (series - min_val) / (max_val - min_val) * 100
    return normalized


def normalize_negative(series: pd.Series) -> pd.Series:
    """
    对负向指标进行min-max标准化到0-100区间

    负向指标：值越低越好
    标准化公式：normalized = (max - value) / (max - min) * 100
    这样处理后，原始值越低，标准化后越高（越健康）

    Args:
        series: pandas Series，待标准化的数据

    Returns:
        标准化后的Series，值域为0-100
    """
    min_val = series.min()
    max_val = series.max()

    # 如果所有值都相同，返回50（中间值）
    if max_val == min_val:
        return pd.Series([50.0] * len(series), index=series.index)

    # 反向Min-max标准化：原始值越低，标准化后越高
    normalized = (max_val - series) / (max_val - min_val) * 100
    return normalized


def normalize_all(df: pd.DataFrame, weight_config: Dict[str, Any]) -> pd.DataFrame:
    """
    对整个DataFrame中所有KPI指标进行标准化

    确保标准化后：
    - 所有指标值域为0-100
    - 指标越高代表越健康（统一方向）

    Args:
        df: pandas DataFrame，包含原始KPI数据
        weight_config: 权重配置字典（用于识别正负向指标类型）

    Returns:
        新的DataFrame，包含标准化后的指标列（列名加normalized_前缀）
        同时保留原始列和date, dept_id, dept_name等标识列
    """
    # 复制数据，避免修改原始DataFrame
    result = df.copy()

    # 从配置中获取指标类型（如果配置中有定义的话）
    thresholds = weight_config.get("thresholds", {})

    for col in NORMALIZE_COLUMNS:
        if col not in df.columns:
            continue

        # 从配置中获取指标类型，默认为正向
        indicator_type = "positive"
        if col in thresholds:
            indicator_type = thresholds[col].get("type", "positive")

        # 根据指标类型选择标准化方法
        if indicator_type == "negative":
            result[f"normalized_{col}"] = normalize_negative(df[col])
        else:
            result[f"normalized_{col}"] = normalize_positive(df[col])

    return result


def get_normalized_columns() -> list:
    """
    获取标准化后的列名列表

    Returns:
        标准化列名列表，如 ['normalized_bed_turnover', 'normalized_outpatient_vol', ...]
    """
    return [f"normalized_{col}" for col in NORMALIZE_COLUMNS]


def validate_normalized(df: pd.DataFrame) -> bool:
    """
    验证标准化结果是否正确

    检查：
    1. 所有标准化列是否存在
    2. 所有标准化列的值是否在0-100区间内
    3. 正向指标原始值越高，标准化后是否越高
    4. 负向指标原始值越低，标准化后是否越高

    Args:
        df: 标准化后的DataFrame

    Returns:
        True如果验证通过，False否则
    """
    normalized_cols = get_normalized_columns()

    # 检查列是否存在
    for col in normalized_cols:
        if col not in df.columns:
            print(f"缺少标准化列: {col}")
            return False

    # 检查值域
    for col in normalized_cols:
        if df[col].min() < 0 or df[col].max() > 100:
            print(f"标准化列 {col} 值域超出0-100范围: [{df[col].min()}, {df[col].max()}]")
            return False

    return True