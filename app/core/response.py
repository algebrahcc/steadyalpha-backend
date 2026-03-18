from typing import Any, Optional
from pydantic import BaseModel
from fastapi import status

class ResponseModel(BaseModel):
    code: int = status.HTTP_200_OK
    message: str = "success"
    success: bool = True
    data: Optional[Any] = None
    # 允许额外的字段
    class Config:
        extra = "allow"

def success(data: Any = None, message: str = "success", code: int = status.HTTP_200_OK, **kwargs):
    response_data = {
        "code": code,
        "message": message,
        "success": True,
        "data": data
    }
    response_data.update(kwargs)
    return ResponseModel(**response_data)

def error(message: str = "error", code: int = status.HTTP_400_BAD_REQUEST, data: Any = None):
    return ResponseModel(code=code, message=message, success=False, data=data)
