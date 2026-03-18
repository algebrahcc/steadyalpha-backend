"""
定时任务配置 CRUD 操作
"""
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.scheduler_config import SchedulerConfig


def get_scheduler_configs(db: Session, skip: int = 0, limit: int = 100) -> List[SchedulerConfig]:
    """获取所有定时任务配置"""
    return db.query(SchedulerConfig).offset(skip).limit(limit).all()


def get_enabled_configs(db: Session) -> List[SchedulerConfig]:
    """获取所有启用的定时任务配置"""
    return db.query(SchedulerConfig).filter(SchedulerConfig.enabled == True).all()


def get_scheduler_config(db: Session, config_id: int) -> Optional[SchedulerConfig]:
    """获取单个定时任务配置"""
    return db.query(SchedulerConfig).filter(SchedulerConfig.id == config_id).first()


def create_scheduler_config(
    db: Session, 
    name: str, 
    trigger_type: str,
    job_type: str = "fetch_jsl_bond",
    job_params: Optional[dict] = None,
    cron_expression: Optional[str] = None,
    exec_hour: Optional[int] = None,
    exec_minute: Optional[int] = None,
    target_date: str = "trading_day",
    description: Optional[str] = None,
    enabled: bool = True
) -> SchedulerConfig:
    """创建定时任务配置"""
    import json as json_module
    
    db_config = SchedulerConfig(
        name=name,
        trigger_type=trigger_type,
        job_type=job_type,
        job_params=json_module.dumps(job_params) if job_params else None,
        cron_expression=cron_expression,
        exec_hour=exec_hour,
        exec_minute=exec_minute,
        target_date=target_date,
        description=description,
        enabled=enabled
    )
    db.add(db_config)
    db.commit()
    db.refresh(db_config)
    return db_config


def update_scheduler_config(
    db: Session, 
    config_id: int, 
    **kwargs
) -> Optional[SchedulerConfig]:
    """更新定时任务配置"""
    import json as json_module
    
    config = db.query(SchedulerConfig).filter(SchedulerConfig.id == config_id).first()
    if not config:
        return None
    
    # 特殊处理 job_params，如果是 dict 需要转成 JSON 字符串
    if 'job_params' in kwargs and isinstance(kwargs['job_params'], dict):
        kwargs['job_params'] = json_module.dumps(kwargs['job_params'])
    
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    db.commit()
    db.refresh(config)
    return config


def delete_scheduler_config(db: Session, config_id: int) -> bool:
    """删除定时任务配置"""
    db_config = get_scheduler_config(db, config_id)
    if not db_config:
        return False
        
    db.delete(db_config)
    db.commit()
    return True


def update_execution_status(
    db: Session,
    config_id: int,
    status: str,
    executed_at: str
) -> Optional[SchedulerConfig]:
    """更新执行状态"""
    db_config = get_scheduler_config(db, config_id)
    if not db_config:
        return None
        
    db_config.last_executed_at = executed_at
    db_config.last_status = status
    db.commit()
    db.refresh(db_config)
    return db_config
