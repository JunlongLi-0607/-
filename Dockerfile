FROM python:3.13-slim
WORKDIR /app
COPY . .
RUN python prepare_data.py
ENV HOST=0.0.0.0 PORT=10000 PYTHONUNBUFFERED=1
EXPOSE 10000
CMD ["python", "server.py"]
