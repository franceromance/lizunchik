import secrets
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from qrapp import models, schemas

def get_user_by_session_id(db: Session, session_id: str):
    return db.query(models.User).filter(models.User.session_id == session_id).first()

def get_user_by_db_id(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()

def create_user(db: Session, user: schemas.UserCreate):
    db_user = models.User(
        session_id=user.session_id,
        full_name=user.full_name
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def delete_user(db: Session, user: models.User):
    db.delete(user)
    db.commit()


def create_qr_code(db: Session, user_id: int):
    #генерирует случайный код (20 символов)
    secret_code = secrets.token_hex(10)
    expires_at = datetime.now() + timedelta(minutes=5)
    # создание записи в БД
    db_qr = models.QRCode(user_id=user_id, code=secret_code, expires_at=expires_at)
    db.add(db_qr)
    db.commit()
    db.refresh(db_qr)
    return db_qr


def get_user_qr_codes(db: Session, user_id: int):
    return db.query(models.QRCode).filter(models.QRCode.user_id == user_id).order_by(models.QRCode.created_at.desc()).all()