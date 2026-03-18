from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import jwt, JWTError

from app.db.session import get_db
from app import crud
from app.core.config import settings
from app.core.jwt import create_access_token
from app.core.response import success, error
from app.schemas.rbac import UserLoginData

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/login/access_token")

@router.post("/refresh_token", summary="刷新Access Token")
def refresh_token(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> Any:
    """
    刷新Access Token接口
    如果token即将过期，可以使用此接口获取新的token
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # 解码旧token
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    # 获取用户信息
    user = crud.user.get_by_username(db, username=username)
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    
    # 根据用户类型设置新的token有效期
    if user.is_superuser:
        access_token_expires = timedelta(days=3650)  # 超级管理员10年
    else:
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)  # 普通用户30分钟
    
    # 创建新token
    new_access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires
    )
    
    # 获取用户的角色和权限
    from app.crud.rbac import user_rbac
    roles = user_rbac.get_user_role_codes(db, user_id=user.id)
    permissions = user_rbac.get_user_permissions(db, user_id=user.id)
    
    data = UserLoginData(
        userId=str(user.id),
        userName=user.username,
        roles=roles,
        permissions=permissions,
        accessToken=new_access_token
    )
    
    return success(data=data)