FROM bvs-pinned-python-base

ARG SOURCE_DATE_EPOCH=1767225600

LABEL org.opencontainers.image.version="3.12.13" \
      org.bitcoin-village.component="bitcoin-gateway-actor-wallets" \
      org.bitcoin-village.python.locator="python:3.12.13-slim-bookworm"

ENV HOME=/opt/bitcoin-village/home \
    PYTHONPATH=/opt/bitcoin-village/site-packages:/opt/bitcoin-village/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONHASHSEED=0 \
    PYTHONUNBUFFERED=1

RUN python --version 2>&1 | grep -Fx 'Python 3.12.13' >/dev/null \
    && mkdir -p \
        /opt/bitcoin-village/home \
        /opt/bitcoin-village/site-packages \
        /opt/bitcoin-village/src \
        /opt/bitcoin-village/scenarios/bootstrap \
        /opt/bitcoin-village/scenarios/wallets \
        /var/lib/bitcoin-gateway \
    && chown -R 10001:10001 /opt/bitcoin-village /var/lib/bitcoin-gateway \
    && chmod 0700 /opt/bitcoin-village/home /var/lib/bitcoin-gateway \
    && chmod 0755 /opt/bitcoin-village /opt/bitcoin-village/src \
    && command -v getent >/dev/null \
    && ! getent hosts registry-1.docker.io

COPY --chmod=0444 requirements.gateway.lock /opt/bitcoin-village/requirements.gateway.lock
RUN --mount=type=bind,from=bvs-gateway-wheels,source=/,target=/wheels,ro \
    python -m pip install \
        --disable-pip-version-check \
        --no-cache-dir \
        --no-compile \
        --no-index \
        --require-hashes \
        --find-links=/wheels \
        --target=/opt/bitcoin-village/site-packages \
        --requirement=/opt/bitcoin-village/requirements.gateway.lock

COPY --chown=10001:10001 src/bitcoin_village/ /opt/bitcoin-village/src/bitcoin_village/
COPY --chmod=0444 scenarios/bootstrap/closed_supply_150m_v1.yaml /opt/bitcoin-village/scenarios/bootstrap/closed_supply_150m_v1.yaml
COPY --chmod=0444 scenarios/wallets/actor_wallet_isolation_v1.yaml /opt/bitcoin-village/scenarios/wallets/actor_wallet_isolation_v1.yaml
RUN find /opt/bitcoin-village/src/bitcoin_village -type d -exec chmod 0555 {} + \
    && find /opt/bitcoin-village/src/bitcoin_village -type f -exec chmod 0444 {} +

USER 10001:10001
ENTRYPOINT ["python", "-m", "bitcoin_village.bitcoin_gateway.service"]
CMD ["serve"]
