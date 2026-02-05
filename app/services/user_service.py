from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
import logging
from datetime import datetime, timedelta

from models.models import User, UserRole, AuditLog
from schemas.auth import UserCreate, UserUpdate
from core.security import get_password_hash, verify_password
from services.base_service import BaseService

logger = logging.getLogger(__name__)


class UserService(BaseService[User, UserCreate, UserUpdate]):
    def __init__(self, db: Session):
        super().__init__(User, db)

    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email).first()

    def authenticate(self, email: str, password: str) -> Optional[User]:
        user = self.get_by_email(email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    def create_user(self, user_in: UserCreate) -> User:
        # Проверяем, существует ли пользователь
        existing_user = self.get_by_email(user_in.email)
        if existing_user:
            raise ValueError(f"User with email {user_in.email} already exists")

        # Создаем пользователя
        hashed_password = get_password_hash(user_in.password)
        db_user = User(
            email=user_in.email,
            hashed_password=hashed_password,
            full_name=user_in.full_name,
            role=UserRole.CUSTOMER,
            is_active=True
        )

        self.db.add(db_user)
        self.db.commit()
        self.db.refresh(db_user)

        # Логируем создание пользователя
        self.log_audit_action(
            user_id=db_user.id,
            action="register",
            entity_type="user",
            entity_id=str(db_user.id),
            details={"email": db_user.email}
        )

        return db_user

    def update_user_profile(self, user_id: int, update_data: UserUpdate) -> Optional[User]:
        user = self.get(user_id)
        if not user:
            return None

        update_dict = update_data.dict(exclude_unset=True)

        # Обновляем данные
        for field, value in update_dict.items():
            setattr(user, field, value)

        user.updated_at = datetime.utcnow()

        self.db.commit()
        self.db.refresh(user)

        # Логируем обновление
        self.log_audit_action(
            user_id=user_id,
            action="update_profile",
            entity_type="user",
            entity_id=str(user_id),
            details={"updated_fields": list(update_dict.keys())}
        )

        return user

    def deactivate_user(self, user_id: int) -> bool:
        user = self.get(user_id)
        if not user:
            return False

        user.is_active = False
        user.updated_at = datetime.utcnow()

        self.db.commit()

        self.log_audit_action(
            user_id=user_id,
            action="deactivate",
            entity_type="user",
            entity_id=str(user_id),
            details={}
        )

        return True

    def change_password(self, user_id: int, current_password: str, new_password: str) -> bool:
        user = self.get(user_id)
        if not user:
            return False

        # Проверяем текущий пароль
        if not verify_password(current_password, user.hashed_password):
            return False

        # Обновляем пароль
        user.hashed_password = get_password_hash(new_password)
        user.updated_at = datetime.utcnow()

        self.db.commit()

        self.log_audit_action(
            user_id=user_id,
            action="change_password",
            entity_type="user",
            entity_id=str(user_id),
            details={}
        )

        return True

    def search_users(
        self,
        search: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[User], int]:
        query = self.db.query(User)

        if search:
            query = query.filter(
                or_(
                    User.email.ilike(f"%{search}%"),
                    User.full_name.ilike(f"%{search}%")
                )
            )

        if role:
            query = query.filter(User.role == role)

        if is_active is not None:
            query = query.filter(User.is_active == is_active)

        total = query.count()
        users = query.offset(skip).limit(limit).all()

        return users, total

    def log_audit_action(
        self,
        user_id: int,
        action: str,
        entity_type: str,
        entity_id: str,
        details: Dict[str, Any],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent
        )

        self.db.add(audit_log)
        self.db.commit()
