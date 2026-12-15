# UAS AKSO - Studi Kasus C (N = 139)
FROM python:3.13-slim

ENV MPLBACKEND=Agg \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY experiment_c.py compare_results.py ./

CMD ["python", "experiment_c.py", "--out", "results"]