FROM python:3.12-alpine
RUN apk add --no-cache docker-cli docker-cli-compose docker-cli-buildx git openssh-client curl
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 GIT_TERMINAL_PROMPT=0 DOCKER_CONFIG=/tmp/docker
WORKDIR /updater
COPY auto_update.py ./
RUN chmod 644 /updater/auto_update.py
ENTRYPOINT ["python", "/updater/auto_update.py"]
