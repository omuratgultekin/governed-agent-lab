FROM python:3.12-slim
WORKDIR /app
COPY governed_agent/ /app/governed_agent/
RUN useradd --uid 10001 --create-home lab && mkdir /data && chown lab:lab /data
USER lab
ENV LAB_HOST=0.0.0.0 AUDIT_PATH=/data/audit.jsonl
EXPOSE 8080
CMD ["python", "-m", "governed_agent.server"]
