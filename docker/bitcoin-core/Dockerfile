# syntax=docker/dockerfile:1.7
FROM debian:bookworm-20260713-slim@sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818

ARG TARGETARCH
ARG SOURCE_DATE_EPOCH=1767225600
ARG BITCOIN_ARCHIVE_SHA256

LABEL org.opencontainers.image.source="https://bitcoincore.org/bin/bitcoin-core-30.3/" \
      org.opencontainers.image.version="30.3" \
      org.opencontainers.image.base.digest="sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818" \
      org.bitcoin-village.component="bitcoin-core-regtest" \
      org.bitcoin-village.archive.sha256="${BITCOIN_ARCHIVE_SHA256}"

RUN case "${TARGETARCH}:${BITCOIN_ARCHIVE_SHA256}" in \
      amd64:4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e|arm64:a4687d825d8afa62b7b04dd6f3e53ac6bb1d12d8377979c27423c6746eca52f2) ;; \
      *) exit 64 ;; \
    esac \
    && mkdir -p /etc/bitcoin /usr/local/libexec /var/lib/bitcoin /run/bitcoin /home/bitcoin \
    && chown -R 10001:10001 /var/lib/bitcoin /run/bitcoin /home/bitcoin \
    && chmod 0755 /etc/bitcoin /usr/local/libexec /var/lib/bitcoin /run/bitcoin /home/bitcoin

COPY --chmod=0555 .tools/bitcoin-core/30.3/linux-${TARGETARCH}/bin/bitcoind /usr/local/bin/bitcoind
COPY --chmod=0555 .tools/bitcoin-core/30.3/linux-${TARGETARCH}/bin/bitcoin-cli /usr/local/bin/bitcoin-cli
COPY --chmod=0444 docker/bitcoin-core/bitcoin.conf /etc/bitcoin/bitcoin.conf
COPY --chmod=0555 docker/bitcoin-core/entrypoint.sh /usr/local/libexec/entrypoint.sh
COPY --chmod=0555 docker/bitcoin-core/init-data-dir.sh /usr/local/libexec/init-data-dir.sh
COPY --chmod=0555 docker/bitcoin-core/healthcheck.sh /usr/local/libexec/healthcheck.sh
COPY --chmod=0555 docker/bitcoin-core/mocktime-control.sh /usr/local/libexec/mocktime-control.sh
COPY --chmod=0555 docker/bitcoin-core/rpc-probe.sh /usr/local/libexec/rpc-probe.sh
COPY --chmod=0444 docker/bitcoin-core/mocktime.initial /usr/local/share/bitcoin-village/mocktime.initial

ENV HOME=/home/bitcoin
USER 10001:10001
ENTRYPOINT ["/usr/local/libexec/entrypoint.sh"]
CMD []
