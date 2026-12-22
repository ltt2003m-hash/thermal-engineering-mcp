FROM python:3.12-slim
WORKDIR /app
COPY server.py server.json glama.json LICENSE README.md ./
COPY data ./data
ENTRYPOINT ["python3", "server.py"]
