FROM python:3.13-slim
WORKDIR /opt/sajha
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements-postgres.txt .
RUN python -m pip install --no-cache-dir -r requirements-postgres.txt && useradd --create-home sajha && mkdir instance && chown sajha instance
COPY server ./server
COPY dist ./dist
COPY app.py test_sajha.py test_postgres.py ./
USER sajha
CMD ["waitress-serve","--listen=0.0.0.0:5206","app:app"]
