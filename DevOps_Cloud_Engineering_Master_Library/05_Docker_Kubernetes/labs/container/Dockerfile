# syntax note: needs BuildKit (default in current Docker versions)
# Build from the folder 17_Mobile_Money_Fintech/labs/wallet_api:  docker build -f ../../../05_Docker_Kubernetes/labs/container/Dockerfile -t wallet-api:1.0.0 .
FROM python:3.12-slim AS build
WORKDIR /w
COPY requirements.txt .
# The optional secret "ca" is for networks with a TLS-inspecting proxy. It never becomes part of the image.
RUN --mount=type=secret,id=ca,required=false \
    if [ -s /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir --target /deps -r requirements.txt

FROM python:3.12-slim
ARG APP_VERSION=dev
LABEL org.opencontainers.image.title="wallet-api" org.opencontainers.image.version="$APP_VERSION"
ENV PYTHONPATH=/deps PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 BIND=0.0.0.0 PORT=8085 APP_VERSION=$APP_VERSION
COPY --from=build /deps /deps
COPY wallet_api.py /app/wallet_api.py
USER 10001:10001
EXPOSE 8085
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s CMD ["python3", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8085/health/live', timeout=2)"]
# exec form: the program is process 1 and receives SIGTERM directly
CMD ["python3", "/app/wallet_api.py"]
