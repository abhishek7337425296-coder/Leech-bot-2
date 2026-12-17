FROM python:3.10-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=en_US.UTF-8 \
    LANGUAGE=en_US:en \
    LC_ALL=en_US.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    aria2 \
    qbittorrent-nox \
    p7zip-full \
    mediainfo \
    libmediainfo-dev \
    libmagic1 \
    git \
    curl \
    wget \
    rclone \
    procps \
    locales \
    build-essential \
    python3-dev \
    && sed -i -e 's/# en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/' /etc/locale.gen \
    && locale-gen \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir --upgrade setuptools pip uv
