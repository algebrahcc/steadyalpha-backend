from typing import List, Optional
from pydantic import BaseModel, Field

class BondItem(BaseModel):
    """
    转债列表项响应模型
    """
    code: str = Field(..., description="转债代码")
    name: str = Field(..., description="转债名称")
    price: Optional[float] = Field(None, description="现价")
    increase_rt: Optional[float] = Field(None, description="涨跌幅(%)")
    volume: Optional[float] = Field(None, description="成交量(手)")
    amount: Optional[float] = Field(None, description="成交额(元)")
    turnover_rt: Optional[float] = Field(None, description="换手率(%)")
    
    stock_code: str = Field(..., description="正股代码")
    stock_name: str = Field(..., description="正股名称")
    sprice: Optional[float] = Field(None, description="正股现价")
    sincrease_rt: Optional[float] = Field(None, description="正股涨跌幅(%)")
    pb: Optional[float] = Field(None, description="市净率")
    
    convert_value: Optional[float] = Field(None, description="转股价值")
    premium_rate: Optional[float] = Field(None, description="溢价率(%)")
    double_low: Optional[float] = Field(None, description="双低")
    ytm: Optional[float] = Field(None, description="到期税前收益率(%)")
    
    curr_iss_amt: Optional[float] = Field(None, description="剩余规模(亿元)")
    year_left: Optional[float] = Field(None, description="剩余年限")
    rating: Optional[str] = Field(None, description="评级")
    redeem_icon: Optional[str] = Field(None, description="强赎状态")
    
    class Config:
        from_attributes = True

class BondListResponse(BaseModel):
    total: int
    items: List[BondItem]
