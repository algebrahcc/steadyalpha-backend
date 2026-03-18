from typing import Optional, List
from sqlalchemy.orm import Session
from app.crud.base import CRUDBase
from app.models.rbac import User
from app.schemas.rbac import UserCreate, UserUpdate
from app.core.security import get_password_hash, verify_password
from app.crud.rbac import user_rbac

class CRUDUser(CRUDBase[User, UserCreate, UserUpdate]):
    def get_by_email(self, db: Session, *, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()

    def get_by_username(self, db: Session, *, username: str) -> Optional[User]:
        return db.query(User).filter(User.username == username).first()

    def create(self, db: Session, *, obj_in: UserCreate) -> User:
        db_obj = User(
            email=obj_in.email,
            hashed_password=get_password_hash(obj_in.password),
            username=obj_in.username,
            full_name=obj_in.full_name,
            phone=obj_in.phone,
            avatar=obj_in.avatar,
            is_active=obj_in.is_active,
            is_superuser=False,
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, *, db_obj: User, obj_in: UserUpdate) -> User:
        obj_data = obj_in.dict(exclude_unset=True)
        
        if "password" in obj_data and obj_data["password"]:
            obj_data["hashed_password"] = get_password_hash(obj_data.pop("password"))
        
        for field in obj_data:
            setattr(db_obj, field, obj_data[field])
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def authenticate(self, db: Session, *, username: str, password: str) -> Optional[User]:
        user = self.get_by_username(db, username=username)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    def get_with_roles_and_permissions(self, db: Session, *, user_id: int) -> Optional[User]:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.roles = user_rbac.get_user_role_codes(db, user_id=user_id)
            user.permissions = user_rbac.get_user_permissions(db, user_id=user_id)
        return user

    def get_users_with_roles(self, db: Session, *, skip: int = 0, limit: int = 100) -> List[User]:
        users = db.query(User).offset(skip).limit(limit).all()
        for user in users:
            user.roles = user_rbac.get_user_role_codes(db, user_id=user.id)
            user.permissions = user_rbac.get_user_permissions(db, user_id=user.id)
        return users

user = CRUDUser(User)
