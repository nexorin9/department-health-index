"""
数据加载模块
负责加载科室KPI数据和指标权重配置
"""

import pandas as pd
import json
from pathlib import Path
from typing import Tuple, Dict, Any


# KPI CSV 必要字段
REQUIRED_KPI_FIELDS = [
    "date",
    "dept_id",
    "dept_name",
    "bed_turnover",
    "outpatient_vol",
    "complaint_rate",
    "hai_rate",
    "avg_cost",
    "nurse_staffing",
]


def load_kpi_data(csv_path: str) -> pd.DataFrame:
    """
    加载科室KPI数据

    Args:
        csv_path: CSV文件路径

    Returns:
        pandas DataFrame，包含以下处理：
        - 日期列转换为datetime类型
        - 数值列确保为numeric类型

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 缺少必要字段或数据格式错误
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"KPI数据文件不存在: {csv_path}")

    # 读取CSV
    df = pd.read_csv(csv_path)

    # 验证必要字段
    missing_fields = set(REQUIRED_KPI_FIELDS) - set(df.columns)
    if missing_fields:
        raise ValueError(f"KPI数据缺少必要字段: {missing_fields}")

    # 转换日期格式
    df["date"] = pd.to_datetime(df["date"])

    # 确保数值列为numeric类型
    numeric_fields = [
        "bed_turnover",
        "outpatient_vol",
        "complaint_rate",
        "hai_rate",
        "avg_cost",
        "nurse_staffing",
    ]
    for field in numeric_fields:
        df[field] = pd.to_numeric(df[field], errors="coerce")

    # 按日期和科室排序
    df = df.sort_values(["date", "dept_id"]).reset_index(drop=True)

    return df


def load_weights(config_path: str) -> Dict[str, Any]:
    """
    加载指标权重配置

    Args:
        config_path: JSON配置文件路径

    Returns:
        字典，包含权重配置和阈值配置

    Raises:
        FileNotFoundError: 文件不存在
        json.JSONDecodeError: JSON格式错误
    """
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"权重配置文件不存在: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    # 验证必要字段
    if "weights" not in config:
        raise ValueError("配置文件缺少 'weights' 字段")

    # 验证权重总和是否为1.0
    weight_sum = sum(config["weights"].values())
    if abs(weight_sum - 1.0) > 0.001:
        raise ValueError(f"权重总和不等于1.0，当前总和: {weight_sum}")

    return config


def get_data_info(df: pd.DataFrame) -> Dict[str, Any]:
    """
    获取数据集基本信息

    Args:
        df: KPI DataFrame

    Returns:
        包含数据集信息的字典
    """
    return {
        "total_rows": len(df),
        "date_range": (df["date"].min(), df["date"].max()),
        "num_depts": df["dept_id"].nunique(),
        "dept_list": df[["dept_id", "dept_name"]].drop_duplicates().to_dict("records"),
        "fields": list(df.columns),
    }
