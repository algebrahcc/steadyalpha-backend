"""
定时任务处理器注册表
所有具体的任务执行函数都在这里注册
"""
from typing import Callable, Dict, Optional
from sqlalchemy.orm import Session
import json

from app.core.logging import logging

logger = logging.getLogger(__name__)


class JobHandlerRegistry:
    """任务处理器注册表"""
    
    _handlers: Dict[str, Callable] = {}
    
    @classmethod
    def register(cls, job_type: str):
        """注册任务处理器的装饰器"""
        def decorator(func: Callable):
            cls._handlers[job_type] = func
            logger.info(f"已注册任务处理器：{job_type} -> {func.__name__}")
            return func
        return decorator
    
    @classmethod
    def get_handler(cls, job_type: str) -> Optional[Callable]:
        """获取指定类型的任务处理器"""
        return cls._handlers.get(job_type)
    
    @classmethod
    def execute_job(cls, job_type: str, db: Session, params: Optional[dict] = None):
        """执行任务"""
        handler = cls.get_handler(job_type)
        if not handler:
            raise ValueError(f"未找到任务类型：{job_type}")
        
        logger.info(f"执行任务：{job_type}, 参数：{params}")
        return handler(db, params or {})


# ============================================
# 下面是具体的任务处理器实现
# ============================================

@JobHandlerRegistry.register("fetch_jsl_bond")
def fetch_jsl_bond_handler(db: Session, params: dict):
    """
    抓取集思录转债数据
    
    参数示例:
    - manual_login: bool - 是否手动登录
    - headless: bool - 是否无头模式
    """
    from app.services.jsl_crawler import fetch_and_save_jsl_data
    
    logger.info(f"开始抓取集思录转债数据")
    
    try:
        # 执行抓取并保存到数据库
        fetch_and_save_jsl_data(db)
        
        logger.info("集思录转债数据抓取完成")
        return {"success": True}
    except Exception as e:
        logger.error(f"集思录转债数据抓取失败：{e}")
        raise


@JobHandlerRegistry.register("sync_stock_data")
def sync_stock_data_handler(db: Session, params: dict):
    """
    同步股票数据（示例，未实现）
    """
    logger.info("同步股票数据任务已调用（示例）")
    # TODO: 实现股票数据同步逻辑
    return {"success": True, "message": "示例任务"}


@JobHandlerRegistry.register("generate_report")
def generate_report_handler(db: Session, params: dict):
    """
    生成报表（示例，未实现）
    """
    report_type = params.get("type", "daily")
    logger.info(f"生成报表任务已调用，类型：{report_type}（示例）")
    # TODO: 实现报表生成逻辑
    return {"success": True, "message": f"生成{report_type}报表（示例）"}


@JobHandlerRegistry.register("clean_old_data")
def clean_old_data_handler(db: Session, params: dict):
    """
    清理旧数据（示例，未实现）
    """
    days = params.get("days", 30)
    logger.info(f"清理旧数据任务已调用，保留最近{days}天（示例）")
    # TODO: 实现数据清理逻辑
    return {"success": True, "message": f"清理{days}天前的数据（示例）"}


# 导出执行函数
execute_job = JobHandlerRegistry.execute_job
