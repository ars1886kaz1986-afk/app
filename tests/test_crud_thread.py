from sqlalchemy.orm import Session

from cruds import crud_threads
from schemas import ThreadCreate, ThreadUpdate, VisibilityEnum


def test_db_create_thread(db: Session, test_user):
    thread_data = ThreadCreate(
        title="test title",
        content="test contents",
        visibility=VisibilityEnum.public,
    )

    created_thread = crud_threads.db_create_thread(
        thread_data, test_user.id, db
    )

    assert created_thread.id is not None
    assert created_thread.title == "test title"
    assert created_thread.content == "test contents"
    assert created_thread.visibility == VisibilityEnum.public
    assert created_thread.user_id == test_user.id

    db_thread = crud_threads.db_get_single_thread(created_thread.id, db)
    assert db_thread.id == created_thread.id


def test_db_get_threads(db: Session, test_user):
    thread1 = crud_threads.db_create_thread(
        ThreadCreate(
            title="test title1",
            content="test contents1",
            visibility=VisibilityEnum.public,
        ),
        test_user.id,
        db,
    )
    thread2 = crud_threads.db_create_thread(
        ThreadCreate(
            title="test title2",
            content="test contents2",
            visibility=VisibilityEnum.public,
        ),
        test_user.id,
        db,
    )

    threads = crud_threads.db_get_threads(db)

    assert threads is not None
    for t in threads:
        assert t.id is not None
        assert t.title is not None
        assert t.content is not None
        assert t.user_id == test_user.id
        assert t.visibility == VisibilityEnum.public

    thread_ids = [t.id for t in threads]
    assert thread1.id in thread_ids
    assert thread2.id in thread_ids


def test_db_get_single_thread(db: Session, test_user):
    thread1 = crud_threads.db_create_thread(
        ThreadCreate(
            title="test title1",
            content="test contents1",
            visibility=VisibilityEnum.public,
        ),
        test_user.id,
        db,
    )
    thread2 = crud_threads.db_create_thread(
        ThreadCreate(
            title="test title2",
            content="test contents2",
            visibility=VisibilityEnum.public,
        ),
        test_user.id,
        db,
    )

    single_thread_1 = crud_threads.db_get_single_thread(thread1.id, db)
    single_thread_2 = crud_threads.db_get_single_thread(thread2.id, db)

    assert thread1.id == single_thread_1.id
    assert thread1.title == single_thread_1.title
    assert thread1.content == single_thread_1.content
    assert thread1.visibility == single_thread_1.visibility
    assert thread2.id == single_thread_2.id
    assert thread2.title == single_thread_2.title
    assert thread2.content == single_thread_2.content
    assert thread2.visibility == single_thread_2.visibility


def test_db_update_thread(db: Session, test_user):
    thread = crud_threads.db_create_thread(
        ThreadCreate(
            title="test title1",
            content="test contents1",
            visibility=VisibilityEnum.public,
        ),
        test_user.id,
        db,
    )
    new_thread_data = ThreadUpdate(
        visibility=VisibilityEnum.private,
    )
    new_thread = crud_threads.db_update_thread(thread.id, new_thread_data, db)
    assert new_thread.id == thread.id
    assert new_thread.title == "test title1"
    assert new_thread.content == "test contents1"
    assert new_thread.visibility == VisibilityEnum.private


def test_db_delete_thread(db: Session, test_user):
    thread = crud_threads.db_create_thread(
        ThreadCreate(
            title="test title1",
            content="test contents1",
            visibility=VisibilityEnum.public,
        ),
        test_user.id,
        db,
    )
    crud_threads.db_delete_thread(thread.id, db)
    assert crud_threads.db_get_single_thread(thread.id, db) is None
