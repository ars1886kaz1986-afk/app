from sqlalchemy.orm import Session

from models import Thread
from schemas import ThreadCreate, ThreadUpdate


def db_create_thread(
    thread_data: ThreadCreate, user_id: int, db: Session
) -> Thread:
    db_thread = Thread(
        title=thread_data.title,
        content=thread_data.content,
        visibility=thread_data.visibility.value,
        user_id=user_id,
    )
    db.add(db_thread)
    db.commit()
    db.refresh(db_thread)
    return db_thread


def db_get_threads(db: Session) -> list:
    threads = db.query(Thread).all()  # リスト型で返される
    return threads


def db_get_single_thread(id: int, db: Session) -> Thread:
    thread = db.query(Thread).filter(Thread.id == id).first()
    return thread


def db_update_thread(
    id: int, thread_data: ThreadUpdate, db: Session
) -> Thread:
    thread = db.query(Thread).filter(Thread.id == id).first()
    if thread is None:
        return None

    # exclude_unset=True を使うと送られてきた値だけを更新できる
    for key, value in thread_data.model_dump(exclude_unset=True).items():
        if key == "visibility":
            value = value.value  # Enum の場合は値を取り出す
        setattr(thread, key, value)

    # 新規作成以外はdb.add()は要らない
    db.commit()
    db.refresh(thread)
    return thread


def db_delete_thread(id: int, db: Session) -> Thread:
    thread = db.query(Thread).filter(Thread.id == id).first()
    if thread is None:
        return None
    db.delete(thread)
    db.commit()
    return thread
