FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PAYCORE_HOME=/tmp/paycore_home
ENV PUBLIC_DEMO=1
ENV DEMO_PASSWORD=PayCoreDemo2026!
ENV PORT=10000

EXPOSE 10000

CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-10000} --proxy-headers --forwarded-allow-ips='*'"]
