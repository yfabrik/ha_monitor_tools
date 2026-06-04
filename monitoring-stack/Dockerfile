ARG BUILD_FROM=ghcr.io/hassio-addons/base/amd64:20.0.2
# hadolint ignore=DL3006
FROM ${BUILD_FROM}

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

ARG BUILD_ARCH=amd64
ARG BLACKBOX_VERSION="0.26.0"
ARG CONNTRACK_EXPORTER_VERSION="0.3.0"

RUN \
    ARCH="${BUILD_ARCH}" \
    && case "${BUILD_ARCH}" in \
        amd64) BB_ARCH="amd64"; CT_ARCH="amd64" ;; \
        aarch64) BB_ARCH="arm64"; CT_ARCH="arm64" ;; \
        *) echo "WARNING: unsupported BUILD_ARCH ${BUILD_ARCH}, using amd64 binaries" >&2; BB_ARCH="amd64"; CT_ARCH="amd64" ;; \
    esac \
    && apk add --no-cache \
        curl \
        tar \
        jq \
    && apk add --no-cache --repository=https://dl-cdn.alpinelinux.org/alpine/edge/community \
        prometheus \
        grafana \
    || apk add --no-cache prometheus grafana \
    && curl -fsSL \
        "https://github.com/prometheus/blackbox_exporter/releases/download/v${BLACKBOX_VERSION}/blackbox_exporter-${BLACKBOX_VERSION}.linux-${BB_ARCH}.tar.gz" \
        -o /tmp/blackbox.tar.gz \
    && tar -xzf /tmp/blackbox.tar.gz -C /tmp \
    && mv "/tmp/blackbox_exporter-${BLACKBOX_VERSION}.linux-${BB_ARCH}/blackbox_exporter" /usr/bin/blackbox_exporter \
    && chmod +x /usr/bin/blackbox_exporter \
    && rm -rf /tmp/blackbox* \
    && curl -fsSL \
        "https://github.com/rickraven/conntrack-exporter/releases/download/v${CONNTRACK_EXPORTER_VERSION}/conntrack-exporter_v${CONNTRACK_EXPORTER_VERSION}_linux_${CT_ARCH}" \
        -o /usr/bin/conntrack_exporter \
    && chmod +x /usr/bin/conntrack_exporter \
    && if [ -x /command/with-contenv ] && [ ! -e /usr/bin/with-contenv ]; then \
        ln -sf /command/with-contenv /usr/bin/with-contenv; \
    fi

COPY rootfs/ /

RUN find /etc/cont-init.d /etc/services.d -type f -exec sed -i 's/\r$//' {} + 2>/dev/null || true \
    && find /etc/cont-init.d -type f -name '*.sh' -exec chmod a+x {} + \
    && find /etc/services.d -type f \( -name run -o -name finish \) -exec chmod a+x {} +
