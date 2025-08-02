FROM python:3.11-bullseye

RUN apt-get update && apt-get install -y \
        wget \
        xfonts-75dpi \
        libxrender1 \
        libfontconfig1 \
        libx11-dev \
        libasound2 \
        libxtst6 \
        libssl-dev \
        wkhtmltopdf

COPY requirement.txt /app/requirement.txt
WORKDIR /app/

RUN pip install -r requirement.txt