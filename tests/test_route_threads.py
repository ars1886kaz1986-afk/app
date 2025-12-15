import time
from datetime import datetime


def test_create_thread(client_with_auth):
    payload = {
        "title": "Test Thread",
        "content": "This is a Test Thread",
        "visibility": "public",
    }

    response = client_with_auth.post("/api/threads/", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Thread"
    assert data["content"] == "This is a Test Thread"
    assert data["visibility"] == "public"
    assert "id" in data
    assert "created_at" in data
    # datetime の形式を確認
    created_at = data["created_at"]
    dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    assert isinstance(dt, datetime)
    # 新しく作ったスレッドにアクセスできるURLをちゃんと返しているか？」を確認
    assert response.headers["Location"] == f"/api/threads/{data['id']}"


def test_get_threads(client, client_with_auth):
    payload_1 = {
        "title": "Test Thread1",
        "content": "This is a Test Thread1",
        "visibility": "public",
    }
    payload_2 = {
        "title": "Test Thread2",
        "content": "This is a Test Thread2",
        "visibility": "public",
    }

    client_with_auth.post("/api/threads/", json=payload_1)
    client_with_auth.post("/api/threads/", json=payload_2)

    response = client.get("/api/threads/")

    assert response.status_code == 200
    # DBによっては順番が保証されないのでソートして返す
    # lambda 引数: 式 # xにタイトルを入れてソートして返す
    data = sorted(response.json(), key=lambda x: x["title"])
    assert data[0]["title"] == "Test Thread1"
    assert data[0]["content"] == "This is a Test Thread1"
    assert data[0]["visibility"] == "public"

    assert data[1]["title"] == "Test Thread2"
    assert data[1]["content"] == "This is a Test Thread2"
    assert data[1]["visibility"] == "public"

    for thread in data:
        created_at_dt = datetime.fromisoformat(
            thread["created_at"].replace("Z", "+00:00")
        )
        assert isinstance(created_at_dt, datetime)


def test_get_single_thread(client, client_with_auth):
    payload_1 = {
        "title": "Test Thread",
        "content": "This is a Test Thread",
        "visibility": "public",
    }

    create_response = client_with_auth.post("/api/threads/", json=payload_1)
    assert create_response.status_code == 201

    created_data = create_response.json()

    thread_id = created_data["id"]

    get_response = client.get(f"/api/threads/{thread_id}")
    assert get_response.status_code == 200

    single_thread_data = get_response.json()

    assert single_thread_data["title"] == "Test Thread"
    assert single_thread_data["content"] == "This is a Test Thread"
    assert single_thread_data["visibility"] == "public"
    assert single_thread_data["id"] == thread_id
    created_at = single_thread_data["created_at"]
    dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    assert isinstance(dt, datetime)


def test_get_single_thread_noexistent(client):
    noexist_id = 1234
    response = client.get(f"/api/threads/{noexist_id}")
    # FastAPI の TestClient は HTTPException を FastAPI のルート内で捕捉し
    # HTTP レスポンスとして返される
    # HTTPExceptionは書かない
    assert response.status_code == 404
    assert (
        response.json()["detail"] == f"Thread of ID:{noexist_id} doesn't exist"
    )


def test_update_thread(client_with_auth):
    payload = {
        "title": "Test Thread",
        "content": "This is a Test Thread",
        "visibility": "public",
    }

    response = client_with_auth.post("/api/threads/", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Thread"
    assert data["content"] == "This is a Test Thread"
    assert data["visibility"] == "public"
    assert "created_at" in data
    created_at = data["created_at"]
    dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    assert isinstance(dt, datetime)
    assert "id" in data
    assert response.headers["Location"] == f"/api/threads/{data['id']}"

    # updated_at をずらす為 1秒待って更新
    time.sleep(1)

    new_payload = {
        "title": "New Test Thread",
        "content": "This is a New Test Thread",
        "visibility": "private",
    }

    # thread 更新時にも認証が必要な為 再度モックを呼び出す
    new_response = client_with_auth.patch(
        f"/api/threads/{data['id']}", json=new_payload
    )

    assert new_response.status_code == 200
    new_data = new_response.json()
    assert new_data["title"] == "New Test Thread"
    assert new_data["content"] == "This is a New Test Thread"
    assert new_data["visibility"] == "private"
    old_dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    new_dt = datetime.fromisoformat(
        new_data["updated_at"].replace("Z", "+00:00")
    )
    assert new_dt > old_dt
    assert new_data["id"] == data["id"]


def test_delete_thread(client_with_auth):
    payload = {
        "title": "Test Thread",
        "content": "This is a Test Thread",
        "visibility": "public",
    }
    response = client_with_auth.post("/api/threads/", json=payload)
    thread_id = response.json()["id"]

    delete_response = client_with_auth.delete(f"/api/threads/{thread_id}")
    assert delete_response.status_code == 200
    assert delete_response.json() == {
        "status": "success",
        "message": "Successfully deleted",
    }
