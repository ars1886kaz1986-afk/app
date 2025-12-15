# ================================
# 開発用ステージ
# ================================
FROM python:3.12-slim AS dev
# コンテナに/appという名前のディレクトリを作る
WORKDIR /app
COPY requirements-dev.txt requirements.txt pyproject.toml ./
# rm -rf /var/lib/apt/lists/*; で Docker を軽量にするためにapt-get update で取得したパッケージリスト(キャッシュ)を削除
# --no-cache-dir でキャッシュを残さない → イメージを軽くできる
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements-dev.txt
COPY . .
# FastAPI が使うポートを宣言 メタ情報
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]


# =========================
# テスト用ステージ
# =========================
FROM python:3.12-slim AS test
WORKDIR /app
COPY requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY . .
CMD ["pytest", "tests/"]


# ================================
# 本番用ステージ
# ================================
FROM python:3.12-slim AS prod
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]