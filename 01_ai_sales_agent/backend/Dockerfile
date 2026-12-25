FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY shared /app/shared
COPY 01_ai_sales_agent/backend/app.py /app/app.py
COPY 01_ai_sales_agent/fixtures /app/fixtures
