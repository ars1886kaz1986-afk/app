from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import RefreshToken


def db_insert_refresh_token(
    refresh_token, user_id, expires_at, db: Session
) -> RefreshToken:
    refresh_token = RefreshToken(
        token=refresh_token, user_id=user_id, expires_at=expires_at
    )
    db.add(refresh_token)
    db.commit()
    db.refresh(refresh_token)
    return refresh_token.token


def db_delete_refresh_token(refresh_token_value, db: Session) -> RefreshToken:
    refresh_token = (
        db.query(RefreshToken)
        .filter(RefreshToken.token == refresh_token_value)
        .first()
    )
    if refresh_token is None:
        return None
    db.delete(refresh_token)
    db.commit()


def db_validate_refresh_token(
    refresh_token_value, db: Session
) -> RefreshToken:
    refresh_token_record = (
        db.query(RefreshToken)
        .filter(RefreshToken.token == refresh_token_value)
        .first()
    )
    if not refresh_token_record:
        raise HTTPException(
            status_code=401, detail="Refresh token invalid or already used"
        )
    # 期限切れチェック（秒単位で比較）
    # timestamp() は Pythonのdatetimeオブジェクトのメソッド
    # その日時をUnixタイムスタンプ1970年1月1日0時0分0秒UTCからの秒数に変換する→1763217600.0
    if int(
        refresh_token_record.expires_at.replace(
            tzinfo=timezone.utc
        ).timestamp()
    ) < int(datetime.now(timezone.utc).timestamp()):
        db.delete(refresh_token_record)
        db.commit()
        raise HTTPException(status_code=401, detail="Refresh token expired")

    return refresh_token_record
