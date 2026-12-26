FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY frontend/dist frontend/dist
RUN chmod -R a+rX backend frontend && mkdir .run && chown 10001 .run
USER 10001
CMD ["python","-m","uvicorn","app.main:app","--app-dir","backend","--host","0.0.0.0","--port","8790","--no-access-log","--no-proxy-headers"]
