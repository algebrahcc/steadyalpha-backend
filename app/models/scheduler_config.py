from sqlalchemy import Column, Integer, String, Boolean, Time, Enum as SQLEnum
from datetime import time as dt_time
import enum

from app.db.base_class import Base


class TriggerType(str, enum.Enum):
    """触发器类型"""
    CRON = "cron"  # Cron 表达式
    INTERVAL = "interval"  # 间隔执行


class TargetDate(str, enum.Enum):
    """目标日期类型"""
    TRADING_DAY = "trading_day"  # 交易日
    EVERY_DAY = "every_day"  # 每天


class JobType(str, enum.Enum):
    """任务类型"""
    FETCH_JSL_BOND = "fetch_jsl_bond"  # 抓取集思录转债数据
    # 未来可以扩展更多任务类型
    # SYNC_STOCK_DATA = "sync_stock_data"  # 同步股票数据
    # GENERATE_REPORT = "generate_report"  # 生成报表
    # CLEAN_OLD_DATA = "clean_old_data"  # 清理旧数据


class SchedulerConfig(Base):
    """
    定时任务配置表
    """
    __tablename__ = "scheduler_config"

    id = Column(Integer, primary_key=True, index=True, comment="ID")
    
    # 任务基本信息
    name = Column(String(100), nullable=False, comment="任务名称")
    description = Column(String(500), comment="任务描述")
    
    # 任务类型 - 指定执行什么动作
    job_type = Column(
        SQLEnum(JobType),
        nullable=False,
        default=JobType.FETCH_JSL_BOND,
        comment="任务类型"
    )
    
    # 任务参数（JSON 格式，可选）
    job_params = Column(String(1000), comment="任务参数 (JSON 格式)")
    
    # 触发器配置
    trigger_type = Column(
        SQLEnum(TriggerType),
        nullable=False,
        default=TriggerType.CRON,
        comment="触发器类型"
    )
    cron_expression = Column(String(50), comment="Cron 表达式 (分 时 日 月 周)")
    
    # 执行时间（用于简单配置）
    exec_hour = Column(Integer, comment="执行小时 (0-23)")
    exec_minute = Column(Integer, comment="执行分钟 (0-59)")
    
    # 目标日期类型
    target_date = Column(
        SQLEnum(TargetDate),
        nullable=False,
        default=TargetDate.TRADING_DAY,
        comment="目标日期类型"
    )
    
    # 状态
    enabled = Column(Boolean, default=True, comment="是否启用")
    
    # 最后执行时间
    last_executed_at = Column(String(50), comment="最后执行时间")
    last_status = Column(String(20), comment="最后执行状态 (success/failed)")
    
    def __repr__(self):
        return f"<SchedulerConfig(id={self.id}, name='{self.name}', enabled={self.enabled})>"
