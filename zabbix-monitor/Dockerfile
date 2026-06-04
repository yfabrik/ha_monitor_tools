ARG BUILD_FROM=ghcr.io/hassio-addons/base/amd64:20.0.2
# hadolint ignore=DL3006
FROM ${BUILD_FROM}

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apk add --no-cache \
        curl \
        jq \
        bash \
        tzdata \
        nginx \
        mariadb \
        mariadb-client \
        mariadb-server-utils \
        php83 \
        php83-fpm \
        php83-session \
        php83-mbstring \
        php83-mysqli \
        php83-xml \
        php83-bcmath \
        php83-gd \
        php83-curl \
        php83-openssl \
        php83-ctype \
        php83-zip \
        php83-zlib \
    && apk add --no-cache --repository=https://dl-cdn.alpinelinux.org/alpine/edge/community \
        zabbix-mysql \
        zabbix-agent2 \
        zabbix-webif \
        zabbix-setup \
    || apk add --no-cache zabbix-mysql zabbix-agent2 zabbix-webif zabbix-setup \
    && if [ -x /command/with-contenv ] && [ ! -e /usr/bin/with-contenv ]; then \
        ln -sf /command/with-contenv /usr/bin/with-contenv; \
    fi

COPY rootfs/ /

RUN find /etc/cont-init.d /etc/services.d -type f -exec sed -i 's/\r$//' {} + 2>/dev/null || true \
    && find /etc/cont-init.d -type f -name '*.sh' -exec chmod a+x {} + \
    && find /etc/services.d -type f \( -name run -o -name finish \) -exec chmod a+x {} + \
    && mkdir -p /data/zabbix /run/mysqld /run/nginx /run/php-fpm83
