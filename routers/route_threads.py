from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session
from starlette.status import HTTP_201_CREATED

from cruds import crud_threads, crud_user
from db.session import get_db
from schemas import SuccessMsg, ThreadCreate, ThreadResponse, ThreadUpdate
from utils import (
    access_token_utils,
    csrf_utils,
    refresh_token_utils,
    token_utils,
)

router = APIRouter(prefix="/api/threads", tags=["Threads"])
acs_token_auth = access_token_utils.AccessTokenAuth()
ref_token_auth = refresh_token_utils.RefreshTokenAuth()


@router.post("/", response_model=ThreadResponse, status_code=HTTP_201_CREATED)
def create_thread(
    request: Request,
    response: Response,
    thread_data: ThreadCreate,
    db: Session = Depends(get_db),
    _csrf=Depends(csrf_utils.verify_csrf),
):
    current_user_email = token_utils.verify_and_refresh_tokens(
        request, response, db
    )
    user = crud_user.db_get_user_by_email(current_user_email, db)
    new_thread = crud_threads.db_create_thread(thread_data, user.id, db)
    if not new_thread:
        raise HTTPException(status_code=400, detail="Thread creation failed")
    response.headers["Location"] = f"/api/threads/{new_thread.id}"
    return new_thread


@router.get("/", response_model=list[ThreadResponse])
def get_threads(request: Request, db: Session = Depends(get_db)):
    res = crud_threads.db_get_threads(db)
    return res


@router.get("/{id}", response_model=ThreadResponse)
def get_single_thread(id: int, db: Session = Depends(get_db)):
    res = crud_threads.db_get_single_thread(id, db)
    if res:
        return res
    raise HTTPException(
        status_code=404, detail=f"Thread of ID:{id} doesn't exist"
    )


@router.patch("/{id}", response_model=ThreadResponse, status_code=200)
def update_thread(
    request: Request,
    response: Response,
    id: int,
    thread_data: ThreadUpdate,
    db: Session = Depends(get_db),
    _csrf=Depends(csrf_utils.verify_csrf),
):
    current_user_email = token_utils.verify_and_refresh_tokens(
        request, response, db
    )
    user = crud_user.db_get_user_by_email(current_user_email, db)
    thread = crud_threads.db_get_single_thread(id, db)
    if not thread:
        raise HTTPException(
            status_code=404, detail=f"Thread of ID:{id} not found"
        )

    if thread.user_id != user.id:
        raise HTTPException(
            status_code=403, detail="Not authorized to update this thread"
        )

    updated_thread = crud_threads.db_update_thread(id, thread_data, db)
    return updated_thread


# delete メソッドでメッセージを返さないなら status_code=204 にする
@router.delete("/{id}", response_model=SuccessMsg, status_code=200)
def delete_thread(
    request: Request,
    response: Response,
    id: int,
    db: Session = Depends(get_db),
    _csrf=Depends(csrf_utils.verify_csrf),
):
    current_user_email = token_utils.verify_and_refresh_tokens(
        request, response, db
    )
    user = crud_user.db_get_user_by_email(current_user_email, db)
    thread = crud_threads.db_get_single_thread(id, db)
    if not thread:
        raise HTTPException(
            status_code=404, detail=f"Thread of ID:{id} not found"
        )

    if thread.user_id != user.id:
        raise HTTPException(
            status_code=403, detail="Not authorized to delete this thread"
        )

    crud_threads.db_delete_thread(id, db)
    return {"status": "success", "message": "Successfully deleted"}
