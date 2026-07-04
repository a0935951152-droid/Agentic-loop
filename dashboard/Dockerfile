FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" pyyaml
COPY dashboard/ dashboard/
ENV AGENT_RUNS_DIR=/app/runs
EXPOSE 8600
CMD ["uvicorn", "dashboard.app:app", "--host", "0.0.0.0", "--port", "8600"]
