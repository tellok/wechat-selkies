ARG BASE_IMAGE=wechat-selkies-baidu:local
FROM ${BASE_IMAGE}
USER 0
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends xrdp x11vnc && \
    rm -f /etc/ssl/certs/ssl-cert-snakeoil.pem /etc/ssl/private/ssl-cert-snakeoil.key && \
    rm -rf /var/lib/apt/lists/*
COPY entrypoint.sh /usr/local/sbin/selkies-rdp-entrypoint
RUN chmod 0755 /usr/local/sbin/selkies-rdp-entrypoint
ENTRYPOINT ["/usr/local/sbin/selkies-rdp-entrypoint"]
