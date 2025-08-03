FROM python:3.11-bullseye

RUN apt-get update && apt-get install -y gcc libpq-dev \
                           libcairo2 libcairo2-dev libpangocairo-1.0-0 weasyprint

COPY requirement.txt /app/requirement.txt
WORKDIR /app/

ENV XDG_RUNTIME_DIR=/tmp

RUN pip install -r requirement.txt