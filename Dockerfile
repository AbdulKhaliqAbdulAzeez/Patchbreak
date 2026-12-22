FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends tzdata ca-certificates && rm -rf /var/lib/apt/lists/* && mkdir /data && chown 10001 /data
WORKDIR /app
COPY briefing.py delivery.py editorial.py patchbreak.py ranking.py sources.py preferences.json schedule.py ./
USER 10001
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-u", "schedule.py"]
