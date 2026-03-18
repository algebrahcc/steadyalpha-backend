"""
定时任务管理 API
"""
from typing import List, Optional
from datetime import datetime
import asyncio
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger(__name__)

from app.db.session import get_db
from app.crud.scheduler_config import (
    get_scheduler_configs,
    get_enabled_configs,
    get_scheduler_config,
    create_scheduler_config,
    update_scheduler_config,
    delete_scheduler_config,
    update_execution_status
)
from app.models.scheduler_config import TriggerType, TargetDate
from app.core.response import success

router = APIRouter()


class SchedulerConfigCreate(BaseModel):
    """创建定时任务请求体"""
    name: str = Field(..., description="任务名称", min_length=1, max_length=100)
    description: Optional[str] = Field(None, description="任务描述", max_length=500)
    job_type: str = Field("fetch_jsl_bond", description="任务类型")
    job_params: Optional[dict] = Field(None, description="任务参数 (JSON 格式)")
    trigger_type: TriggerType = Field(..., description="触发器类型")
    cron_expression: Optional[str] = Field(None, description="Cron 表达式")
    exec_hour: Optional[int] = Field(None, description="执行小时", ge=0, le=23)
    exec_minute: Optional[int] = Field(None, description="执行分钟", ge=0, le=59)
    target_date: TargetDate = Field(TargetDate.TRADING_DAY, description="目标日期类型")
    enabled: bool = Field(True, description="是否启用")


class SchedulerConfigUpdate(BaseModel):
    """更新定时任务请求体"""
    name: Optional[str] = Field(None, description="任务名称", min_length=1, max_length=100)
    description: Optional[str] = Field(None, description="任务描述", max_length=500)
    job_type: Optional[str] = Field(None, description="任务类型")
    job_params: Optional[dict] = Field(None, description="任务参数 (JSON 格式)")
    trigger_type: Optional[TriggerType] = Field(None, description="触发器类型")
    cron_expression: Optional[str] = Field(None, description="Cron 表达式")
    exec_hour: Optional[int] = Field(None, description="执行小时", ge=0, le=23)
    exec_minute: Optional[int] = Field(None, description="执行分钟", ge=0, le=59)
    target_date: Optional[TargetDate] = Field(None, description="目标日期类型")
    enabled: Optional[bool] = Field(None, description="是否启用")


class SchedulerConfigResponse(BaseModel):
    """定时任务响应体"""
    id: int
    name: str
    description: Optional[str]
    job_type: str
    job_params: Optional[dict]
    trigger_type: str
    cron_expression: Optional[str]
    exec_hour: Optional[int]
    exec_minute: Optional[int]
    target_date: str
    enabled: bool
    last_executed_at: Optional[str]
    last_status: Optional[str]

    class Config:
        from_attributes = True
    
    @field_validator('job_params', mode='before')
    @classmethod
    def parse_job_params(cls, v):
        """将 JSON 字符串解析为 dict"""
        if isinstance(v, str):
            import json
            try:
                return json.loads(v)
            except:
                return None
        return v


@router.get("/configs", summary="获取所有定时任务配置")
def list_scheduler_configs(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """获取所有定时任务配置列表"""
    configs = get_scheduler_configs(db, skip=skip, limit=limit)
    return success([SchedulerConfigResponse.model_validate(c) for c in configs])


@router.get("/configs/enabled", summary="获取启用的定时任务")
def list_enabled_configs(db: Session = Depends(get_db)):
    """获取所有启用的定时任务配置"""
    configs = get_enabled_configs(db)
    return success([SchedulerConfigResponse.model_validate(c) for c in configs])


@router.get("/configs/{config_id}", summary="获取单个定时任务配置")
def get_config(config_id: int, db: Session = Depends(get_db)):
    """获取单个定时任务配置详情"""
    config = get_scheduler_config(db, config_id=config_id)
    if not config:
        raise HTTPException(status_code=404, detail="定时任务配置不存在")
    return success(SchedulerConfigResponse.model_validate(config))


@router.post("/configs", summary="创建定时任务配置")
def create_config(
    config_in: SchedulerConfigCreate,
    db: Session = Depends(get_db)
):
    """创建新的定时任务配置"""
    # 验证 cron 表达式
    if config_in.trigger_type == TriggerType.CRON and not config_in.cron_expression:
        raise HTTPException(status_code=400, detail="Cron 触发器必须提供 cron 表达式")
    
    # 将 dict 转为 JSON 字符串
    import json as json_module
    job_params_str = None
    if config_in.job_params:
        if isinstance(config_in.job_params, dict):
            job_params_str = json_module.dumps(config_in.job_params)
        else:
            job_params_str = config_in.job_params
    
    config = create_scheduler_config(
        db=db,
        name=config_in.name,
        trigger_type=config_in.trigger_type.value,
        cron_expression=config_in.cron_expression,
        exec_hour=config_in.exec_hour,
        exec_minute=config_in.exec_minute,
        target_date=config_in.target_date.value,
        description=config_in.description,
        enabled=config_in.enabled,
        job_params=job_params_str
    )
    
    # 通知调度器重新加载任务
    from app.scheduler.scheduler import scheduler_service
    if scheduler_service:
        try:
            # 尝试在事件循环中执行
            loop = asyncio.get_event_loop()
            asyncio.run_coroutine_threadsafe(scheduler_service.reload_jobs(), loop)
            logger.info(f"已触发调度器重新加载任务")
        except Exception as e:
            # 如果无法获取事件循环，记录但不影响主流程
            logger.debug(f"触发调度器重新加载失败（不影响任务执行）：{e}")
    
    return success(SchedulerConfigResponse.model_validate(config))


@router.put("/configs/{config_id}", summary="更新定时任务配置")
def update_config(
    config_id: int,
    config_in: SchedulerConfigUpdate,
    db: Session = Depends(get_db)
):
    """更新定时任务配置"""
    # 将 dict 转为 JSON 字符串
    import json as json_module
    update_data = config_in.model_dump(exclude_unset=True)
    if 'job_params' in update_data and isinstance(update_data['job_params'], dict):
        update_data['job_params'] = json_module.dumps(update_data['job_params'])
    
    config = update_scheduler_config(
        db=db,
        config_id=config_id,
        **update_data
    )
    
    if not config:
        raise HTTPException(status_code=404, detail="定时任务配置不存在")
    
    # TODO: 通知调度器重新加载配置
    from app.scheduler.scheduler import scheduler_service
    if scheduler_service:
        try:
            loop = asyncio.get_event_loop()
            asyncio.run_coroutine_threadsafe(scheduler_service.reload_jobs(), loop)
            logger.info(f"已触发调度器重新加载任务")
        except Exception as e:
            logger.debug(f"触发调度器重新加载失败（不影响任务执行）：{e}")
    
    return success(SchedulerConfigResponse.model_validate(config))


@router.delete("/configs/{config_id}", summary="删除定时任务配置")
def delete_config(config_id: int, db: Session = Depends(get_db)):
    """删除定时任务配置"""
    success_flag = delete_scheduler_config(db, config_id=config_id)
    if not success_flag:
        raise HTTPException(status_code=404, detail="定时任务配置不存在")
    
    # TODO: 通知调度器移除任务
    from app.scheduler.scheduler import scheduler_service
    if scheduler_service:
        try:
            loop = asyncio.get_event_loop()
            asyncio.run_coroutine_threadsafe(scheduler_service.reload_jobs(), loop)
            logger.info(f"已触发调度器重新加载任务")
        except Exception as e:
            logger.debug(f"触发调度器重新加载失败（不影响任务执行）：{e}")
    
    return success(message="删除成功")


@router.post("/configs/{config_id}/toggle", summary="启用/禁用定时任务")
def toggle_config(config_id: int, db: Session = Depends(get_db)):
    """切换定时任务的启用状态"""
    config = get_scheduler_config(db, config_id=config_id)
    if not config:
        raise HTTPException(status_code=404, detail="定时任务配置不存在")
    
    new_status = not config.enabled
    config = update_scheduler_config(db, config_id=config_id, enabled=new_status)
    
    # 触发调度器重新加载
    from app.scheduler.scheduler import scheduler_service
    if scheduler_service:
        try:
            # 在线程池中使用 run_coroutine_threadsafe
            loop = asyncio.get_event_loop()
            future = asyncio.run_coroutine_threadsafe(scheduler_service.reload_jobs(), loop)
            # 等待完成以确保任务被正确添加/移除
            future.result(timeout=2)
            logger.info(f"已触发调度器重新加载任务")
        except Exception as e:
            logger.warning(f"触发调度器重新加载失败：{e}")
    
    return success(SchedulerConfigResponse.model_validate(config))
