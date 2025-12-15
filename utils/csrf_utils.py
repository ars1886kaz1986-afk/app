import os

from fastapi import Depends, HTTPException, Request
from fastapi_csrf_protect import CsrfProtect


def verify_csrf(request: Request, csrf_protect: CsrfProtect = Depends()):
    env = os.getenv("ENV", "production")  # デフォルトを production に
    if env == "test":
        # テスト環境のみスキップ
        return True
    # 本番・開発では必ず CSRF 検証
    try:
        csrf_token = csrf_protect.get_csrf_from_headers(request.headers)
        csrf_protect.validate_csrf(csrf_token)
    except Exception:
        raise HTTPException(status_code=403, detail="CSRF validation failed")
