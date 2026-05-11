FROM python:3.11-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chmod +x entrypoint.sh

RUN git init
RUN git config user.email "docker@local"
RUN git config user.name "Docker"
RUN git add -A
RUN git commit -m "baseline"

EXPOSE 8000

CMD ["./entrypoint.sh"]