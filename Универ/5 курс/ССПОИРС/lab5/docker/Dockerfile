FROM python:3.12-slim

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
       iproute2 iputils-ping tcpdump tshark \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app
CMD ["sleep", "infinity"]
