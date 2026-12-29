FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app


COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py .
COPY core/ ./core/
COPY agents/ ./agents/
COPY data/ ./data/
COPY infra/ ./infra/

ENTRYPOINT ["python", "main.py"]
CMD ["--case", "0"]