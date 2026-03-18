from sqlalchemy import Boolean, Column, Integer, String, ForeignKey, Text, text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base_class import Base


class User(Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    full_name = Column(String(100))
    phone = Column(String(20))
    avatar = Column(String(255))

    created_at = Column(Integer, server_default=text("(extract(epoch from now()))::integer"))
    updated_at = Column(Integer, onupdate=text("(extract(epoch from now()))::integer"))
    last_login = Column(Integer)

    # Relationships
    user_roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")


class Role(Base):
    __tablename__ = "role"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    description = Column(Text)
    is_default = Column(Boolean, default=False)
    is_system = Column(Boolean, default=False)

    created_at = Column(Integer, server_default=text("(extract(epoch from now()))::integer"))
    updated_at = Column(Integer, onupdate=text("(extract(epoch from now()))::integer"))

    # Relationships
    user_roles = relationship("UserRole", back_populates="role", cascade="all, delete-orphan")
    role_permissions = relationship("RolePermission", back_populates="role", cascade="all, delete-orphan")


class Permission(Base):
    __tablename__ = "permission"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(100), unique=True, nullable=False)
    module = Column(String(50))  # 模块：market, user, strategy等
    action = Column(String(50))   # 操作：create, read, update, delete等
    description = Column(Text)
    is_system = Column(Boolean, default=False)

    created_at = Column(Integer, server_default=text("(extract(epoch from now()))::integer"))
    updated_at = Column(Integer, onupdate=text("(extract(epoch from now()))::integer"))

    # Relationships
    role_permissions = relationship("RolePermission", back_populates="permission", cascade="all, delete-orphan")


class UserRole(Base):
    __tablename__ = "user_role"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    role_id = Column(Integer, ForeignKey("role.id", ondelete="CASCADE"), nullable=False)

    created_at = Column(Integer, server_default=text("(extract(epoch from now()))::integer"))

    # Relationships
    user = relationship("User", back_populates="user_roles")
    role = relationship("Role", back_populates="user_roles")


class RolePermission(Base):
    __tablename__ = "role_permission"

    id = Column(Integer, primary_key=True, index=True)
    role_id = Column(Integer, ForeignKey("role.id", ondelete="CASCADE"), nullable=False)
    permission_id = Column(Integer, ForeignKey("permission.id", ondelete="CASCADE"), nullable=False)

    created_at = Column(Integer, server_default=text("(extract(epoch from now()))::integer"))

    # Relationships
    role = relationship("Role", back_populates="role_permissions")
    permission = relationship("Permission", back_populates="role_permissions")
