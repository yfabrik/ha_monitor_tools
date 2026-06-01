ARG BUILD_FROM=ghcr.io/hassio-addons/base/amd64:20.0.2
# hadolint ignore=DL3006
FROM ${BUILD_FROM}

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# hassio-addons/base: s6 /init, bashio; ntopng not on Alpine — use conntrack
RUN apk add --no-cache \
        python3 \
        py3-pip \
        py3-setuptools \
        conntrack-tools \
        iproute2 \
        libpcap \
        curl \
        ca-certificates \
    && if [ -x /command/with-contenv ] && [ ! -e /usr/bin/with-contenv ]; then \
        ln -sf /command/with-contenv /usr/bin/with-contenv; \
    fi

COPY bridge/requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir -r /tmp/requirements.txt \
    && rm -f /tmp/requirements.txt

COPY bridge /bridge
COPY rootfs/ /

# Strip Windows CRLF if present; ensure s6 service scripts are executable
RUN find /etc/services.d -type f \( -name run -o -name finish \) -exec sed -i 's/\r$//' {} + \
    && chmod a+x /etc/services.d/ap-traffic/run /etc/services.d/ap-traffic/finish \
    && sed -i 's/\r$//' /run.sh 2>/dev/null || true \
    && chmod a+x /run.sh 2>/dev/null || true

# hassio-addons base ENTRYPOINT is /init — do not override with CMD
