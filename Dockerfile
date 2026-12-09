FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN python -m pip install --upgrade pip && pip install -r requirements.txt

COPY sync_excel_to_db.py goal_descriptions.py ./
COPY UEFA*.xlsx ./

CMD ["python", "sync_excel_to_db.py", "--apply"]
