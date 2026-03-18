from typing import Optional
from pydantic import BaseModel, Field

class JslBondItem(BaseModel):
    """
    集思录接口返回的单条转债数据结构
    """
    bond_id: str = Field(..., description="转债代码")
    bond_nm: str = Field(..., description="转债名称")
    stock_id: str = Field(..., description="正股代码")
    stock_nm: str = Field(..., description="正股名称")
    btype: str = Field(..., description="债券类型 (C:转债, E:交换债)")
    
    # 行情数据 (可能为空)
    price: Optional[float] = Field(None, description="最新价")
    increase_rt: Optional[float] = Field(None, description="涨跌幅(%)")
    volume: Optional[float] = Field(None, description="成交额(万元)")
    
    # 核心指标
    premium_rt: Optional[float] = Field(None, description="溢价率(%)")
    ytm_rt: Optional[float] = Field(None, description="到期税前收益率(%)")
    dblow: Optional[float] = Field(None, description="双低值")
    
    # 条款
    curr_iss_amt: Optional[float] = Field(None, description="剩余规模(亿元)")
    rating_cd: Optional[str] = Field(None, description="评级")
    year_left: Optional[float] = Field(None, description="剩余年限")
    
    # 强赎/回售/下修 状态
    force_redeem_price: Optional[float] = Field(None, description="强赎触发价")
    put_convert_price: Optional[float] = Field(None, description="回售触发价")
    convert_price: Optional[float] = Field(None, description="最新转股价")

class JslResponse(BaseModel):
    """
    集思录接口返回的整体结构
    """
    page: int
    rows: list[dict]  # 原始数据包含 cell 字段
