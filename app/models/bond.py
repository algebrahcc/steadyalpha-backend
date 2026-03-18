from sqlalchemy import Column, String, Float, Date, Integer, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.db.base_class import Base

class BondBasic(Base):
    """
    可转债基础信息表
    """
    __tablename__ = "bond_basic"

    code = Column(String, primary_key=True, index=True, comment="转债代码")
    name = Column(String, index=True, comment="转债名称")
    stock_code = Column(String, index=True, comment="正股代码")
    stock_name = Column(String, comment="正股名称")
    
    # 发行信息
    issue_date = Column(Date, comment="发行日期")
    maturity_date = Column(Date, comment="到期日期")
    issue_amount = Column(Float, comment="发行规模(亿元)")
    rating = Column(String, comment="信用评级(AAA/AA+...)")
    
    # 核心条款
    convert_price = Column(Float, comment="最新转股价")
    force_redeem_price = Column(Float, comment="强赎触发价")
    put_back_price = Column(Float, comment="回售触发价")
    
    # 关联
    daily_quotes = relationship("BondDaily", back_populates="bond", cascade="all, delete-orphan")

    # 扩展字段 (根据 JSL 数据)
    year_left = Column(Float, comment="剩余年限")
    market_cd = Column(String, comment="市场代码(sh/sz)")

class BondDaily(Base):
    """
    可转债日线行情表 (包含双低、溢价率等衍生指标)
    """
    __tablename__ = "bond_daily"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, index=True, nullable=False, comment="交易日期")
    code = Column(String, ForeignKey("bond_basic.code"), index=True, nullable=False)
    
    # 基础行情
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float, comment="收盘价/现价")
    increase_rt = Column(Float, comment="涨跌幅(%)")
    volume = Column(Float, comment="成交量(手)")
    amount = Column(Float, comment="成交额(元)")
    turnover_rt = Column(Float, comment="换手率(%)")
    
    # 正股相关
    sprice = Column(Float, comment="正股现价")
    sincrease_rt = Column(Float, comment="正股涨跌幅(%)")
    pb = Column(Float, comment="市净率")
    
    # 核心衍生指标 (JSL核心数据)
    convert_value = Column(Float, comment="转股价值")
    premium_rate = Column(Float, comment="转股溢价率(%)")
    double_low = Column(Float, comment="双低值(价格+溢价率*100)")
    ytm = Column(Float, comment="到期税前收益率(%)")
    curr_iss_amt = Column(Float, comment="剩余规模(亿元)")
    
    # 状态标记
    redeem_icon = Column(String, comment="强赎状态图标(R/O/G等)")
    
    bond = relationship("BondBasic", back_populates="daily_quotes")

    # 联合索引：同一天同一只转债只能有一条记录
    __table_args__ = (
        Index('idx_date_code', 'date', 'code', unique=True),
    )
