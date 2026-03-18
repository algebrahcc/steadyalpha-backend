"""
定时任务调度器
独立于主应用运行，负责在交易日定时抓取数据
"""
import asyncio
import logging
from datetime import datetime, time as dt_time
from typing import Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.jsl_crawler import fetch_and_save_jsl_data
from app.core.config import settings

logger = logging.getLogger(__name__)


# 全局调度器实例
scheduler_service = None


async def init_scheduler():
    """初始化并启动调度器"""
    global scheduler_service
    scheduler_service = SchedulerService()
    await scheduler_service.start()
    

async def shutdown_scheduler():
    """关闭调度器"""
    global scheduler_service
    if scheduler_service:
        await scheduler_service.stop()
        scheduler_service = None


class SchedulerService:
    """定时任务服务"""
    
    def __init__(self):
        self.scheduler: Optional[AsyncIOScheduler] = None
        self.is_running = False
        
    async def start(self):
        """启动调度器"""
        if self.is_running:
            logger.warning("调度器已在运行中")
            return
            
        self.scheduler = AsyncIOScheduler(
            timezone=settings.TIMEZONE or 'Asia/Shanghai',
            job_defaults={
                'coalesce': True,  # 合并错过的执行
                'max_instances': 1,  # 同一任务最多只运行 1 个实例
                'misfire_grace_time': 3600  # 错过执行的容忍时间（秒）
            }
        )
        
        self.scheduler.start()
        self.is_running = True
        logger.info("定时任务调度器已启动")
        
        # 从数据库加载定时任务配置（必须在 scheduler.start() 之后）
        await self.reload_jobs()
        
    async def stop(self):
        """停止调度器"""
        if not self.is_running:
            return
            
        if self.scheduler:
            self.scheduler.shutdown(wait=True)
            self.is_running = False
            logger.info("定时任务调度器已停止")
    
    async def reload_jobs(self):
        """重新从数据库加载任务（添加新任务、移除已删除的任务）"""
        if not self.scheduler or not self.is_running:
            logger.warning("调度器未运行，无法重新加载任务")
            return
        
        db = SessionLocal()
        try:
            from app.crud.scheduler_config import get_enabled_configs
            configs = get_enabled_configs(db)
            
            # 获取当前所有任务 ID
            current_job_ids = set(job.id for job in self.scheduler.get_jobs())
            # 数据库中配置的任务 ID
            db_job_ids = set(f"job_{config.id}" for config in configs)
            
            # 1. 移除数据库中不存在的任务
            jobs_to_remove = current_job_ids - db_job_ids
            for job_id in jobs_to_remove:
                self.scheduler.remove_job(job_id)
                logger.info(f"已移除任务：{job_id}")
            
            # 2. 添加或更新数据库中的任务
            for config in configs:
                try:
                    job_id = f"job_{config.id}"
                    # 如果任务已存在，先移除
                    if job_id in current_job_ids:
                        self.scheduler.remove_job(job_id)
                    
                    # 解析 job_params
                    job_params = None
                    if config.job_params:
                        import json
                        try:
                            job_params = json.loads(config.job_params)
                        except:
                            pass
                    
                    # 添加任务
                    self.add_job(
                        job_id=job_id,
                        trigger_type=config.trigger_type,
                        cron_expression=config.cron_expression,
                        exec_hour=config.exec_hour,
                        exec_minute=config.exec_minute,
                        target_date=config.target_date,
                        enabled=config.enabled,
                        job_type=config.job_type,
                        job_params=job_params
                    )
                    logger.info(f"已{'更新' if job_id in current_job_ids else '添加'}任务：{job_id}")
                except Exception as e:
                    logger.error(f"添加/更新任务 {config.id} 失败：{e}")
            
            logger.info(f"任务重新加载完成，共 {len(configs)} 个任务")
        finally:
            db.close()
            
    def add_job(
        self,
        job_id: str,
        trigger_type: str,
        cron_expression: Optional[str] = None,
        exec_hour: Optional[int] = None,
        exec_minute: Optional[int] = None,
        target_date: Optional[str] = None,
        enabled: bool = True,
        job_type: str = "fetch_jsl_bond",
        job_params: Optional[dict] = None
    ):
        """添加或更新定时任务"""
        if not enabled:
            self.remove_job(job_id)
            return
        
        # 检查是否是交易日执行
        is_trading_day = target_date == "trading_day"
        
        # 创建触发器
        if trigger_type == "cron":
            if cron_expression:
                # 解析 cron 表达式 (分 时 日 月 周)
                parts = cron_expression.split()
                if len(parts) == 5:
                    minute, hour, day, month, day_of_week = parts
                    
                    trigger = CronTrigger(
                        minute=minute,
                        hour=hour,
                        day=day if day != '*' else None,
                        month=month if month != '*' else None,
                        day_of_week=day_of_week if day_of_week != '*' else None,
                        timezone=settings.TIMEZONE or 'Asia/Shanghai'
                    )
                    
                    # 添加任务，包装执行函数以检查交易日并调用对应的处理器
                    def job_wrapper():
                        db = SessionLocal()
                        try:
                            # 如果是交易日类型，先检查
                            if is_trading_day and not self._is_trading_day():
                                logger.info(f"任务 {job_id} 不是交易日，跳过")
                                return
                            
                            # 执行对应的任务处理器
                            from app.scheduler.job_handlers import execute_job
                            result = execute_job(job_type, db, job_params)
                            logger.info(f"任务 {job_id} 执行成功：{result}")
                            
                        except Exception as e:
                            logger.error(f"任务 {job_id} 执行失败：{e}")
                            raise
                        finally:
                            db.close()
                    
                    self.scheduler.add_job(
                        job_wrapper,
                        trigger=trigger,
                        id=job_id,
                        name=f"{job_type}-{job_id}",
                        replace_existing=True
                    )
                    logger.info(f"添加定时任务：{job_id}, type={job_type}, cron={cron_expression}")
                    
        elif trigger_type == "interval":
            # 间隔执行（用于测试）
            from apscheduler.triggers.interval import IntervalTrigger
            minutes = int(cron_expression or 0)
            if minutes > 0:
                trigger = IntervalTrigger(minutes=minutes)
                self.scheduler.add_job(
                    fetch_and_save_jsl_data,
                    trigger=trigger,
                    id=job_id,
                    name=f"转债数据抓取-{job_id}",
                    args=[SessionLocal()]
                )
                logger.info(f"添加间隔任务：{job_id}, interval={minutes}分钟")
                
    def remove_job(self, job_id: str):
        """移除定时任务"""
        if self.scheduler and self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)
            logger.info(f"移除定时任务：{job_id}")
            
    def _trading_day_job_wrapper(self, exec_func=None):
        """交易日执行包装器"""
        if self._is_trading_day():
            logger.info("今天是交易日，执行数据抓取任务")
            db = SessionLocal()
            try:
                exec_func(db)
            finally:
                db.close()
        else:
            logger.info("今天不是交易日，跳过数据抓取")
            
    def _is_trading_day(self) -> bool:
        """检查是否是交易日"""
        try:
            import akshare as ak
            import pandas as pd
            
            df = ak.tool_trade_date_hist_sina()
            if df is None or df.empty:
                return False
                
            col = "trade_date" if "trade_date" in df.columns else df.columns[0]
            s = pd.to_datetime(df[col], errors="coerce").dt.date
            s = s.dropna()
            
            today = datetime.now().date()
            return today in s.values
        except Exception as e:
            logger.error(f"检查交易日失败：{e}")
            # 默认周一到周五为交易日
            weekday = datetime.now().weekday()
            return weekday < 5
            
    def get_job_ids(self):
        """获取所有任务 ID"""
        if not self.scheduler:
            return []
        return [job.id for job in self.scheduler.get_jobs()]


# 全局调度器实例
scheduler_service = SchedulerService()


async def init_scheduler():
    """初始化并启动调度器"""
    await scheduler_service.start()
    

async def shutdown_scheduler():
    """关闭调度器"""
    await scheduler_service.stop()
