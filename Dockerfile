# TDBotDev Base Image Construction
FROM python:3.10-slim-bookworm AS tdbotdev-base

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
    autoconf \
    automake \
    m4 \
    libtool \
    libcurl4-gnutls-dev \
    libcrypto++-dev \
    libsqlite3-dev \
    libc-ares-dev \
    libsodium-dev \
    libssl-dev \
    libfreeimage-dev \
    swig \
    && sed -i -e 's/# en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/' /etc/locale.gen \
    && locale-gen \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir --upgrade setuptools pip uv

# Application Stage
FROM tdbotdev-base AS final

WORKDIR /usr/src/app
RUN chmod 777 /usr/src/app

RUN uv pip install --system --no-cache pymediainfo pyaes

COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt

# Build and install MEGA SDK Python binding
ENV MEGA_SDK_VERSION='3.12.0'
RUN git clone --depth 1 --branch v$MEGA_SDK_VERSION https://github.com/meganz/sdk.git /tmp/sdk \
    && cd /tmp/sdk \
    && ./autogen.sh \
    && ./configure --disable-silent-rules --enable-python --with-sodium --disable-examples \
    && make -j$(nproc) \
    && make install \
    && cd bindings/python/ \
    && python3 setup.py bdist_wheel \
    && uv pip install --system --no-cache dist/*.whl \
    && echo "/usr/local/lib" > /etc/ld.so.conf.d/mega.conf \
    && echo "$(python3 -c 'import mega, os; print(os.path.dirname(mega.__file__))')" >> /etc/ld.so.conf.d/mega.conf \
    && ldconfig \
    && rm -rf /tmp/sdk

COPY . .

ENTRYPOINT ["bash", "start.sh"]
