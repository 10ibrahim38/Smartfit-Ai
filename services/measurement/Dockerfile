# SmartFit AI measurement service (internal; called only by the API gateway)
FROM python:3.12-slim
# libgomp1: LightGBM (OpenMP). libgl1 + libglib2.0-0: OpenCV; libegl1 + libgles2: MediaPipe's pose engine (BM-01).
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libgl1 libglib2.0-0 libegl1 libgles2 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY model ./model
# Download the pose model at build time (checked by SHA-256), so the service never downloads at run time.
RUN python -m app.pose_model
ENV PORT=8080
EXPOSE 8080
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
