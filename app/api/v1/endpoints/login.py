from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.db.session import get_db
from app import crud
from app.core import security
from app.core.config import settings
from app.core.jwt import create_access_token
from app.core.response import success, error
from app.schemas.rbac import UserLoginData

router = APIRouter()

@router.post("/login/access_token", summary="用户登录")
def login_access_token(
    db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    """
    OAuth2 兼容 Token 登录，获取 Access Token
    """
    user = crud.user.authenticate(
        db, username=form_data.username, password=form_data.password
    )
    if not user:
        return error(message="Incorrect username or password", code=status.HTTP_400_BAD_REQUEST)
    elif not user.is_active:
        return error(message="Inactive user", code=status.HTTP_400_BAD_REQUEST)
    
    # 超级管理员token有效期10年，普通用户30分钟
    if user.is_superuser:
        access_token_expires = timedelta(days=3650)  # 10年
    else:
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    access_token = create_access_token(
        data={"sub": user.username}, 
        expires_delta=access_token_expires
    )
    
    # 获取用户的角色和权限
    from app.crud.rbac import user_rbac
    roles = user_rbac.get_user_role_codes(db, user_id=user.id)
    permissions = user_rbac.get_user_permissions(db, user_id=user.id)
    
    # 如果用户没有角色且不是超级用户，分配默认角色
    if not roles and not user.is_superuser:
        from app.crud.rbac import role as role_crud
        default_role = role_crud.get_by(db, is_default=True)
        if default_role:
            from app.crud.rbac import user_role as ur_crud
            ur_crud.assign_roles(db, user_id=user.id, role_ids=[default_role.id])
            roles = [default_role.code]
            permissions = user_rbac.get_user_permissions(db, user_id=user.id)
    
    from datetime import datetime
    expire_date = datetime.now() + access_token_expires
    expire_str = expire_date.strftime("%Y/%m/%d %H:%M:%S")

    data = UserLoginData(
        userId=str(user.id),
        userName=user.username,
        roles=roles,
        permissions=permissions,
        accessToken=access_token
    )
    
    return success(data=data)
