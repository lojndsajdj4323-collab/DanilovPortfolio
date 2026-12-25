FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY shared /app/shared
COPY 02_corporate_rag_assistant/backend/app.py /app/app.py
COPY 02_corporate_rag_assistant/fixtures /app/fixtures
