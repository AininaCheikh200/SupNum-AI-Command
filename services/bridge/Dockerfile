# SUPNUM Bridge — container image (Phase 1: health endpoints + full API).
#
# Base image is tag-pinned for reproducibility; pin a digest at deployment freeze
# (PROJECT_SPEC §4.2). The compose service publishes no host port — the container
# interface is reachable only on the private compose network unless Phase 2 adds
# the reverse proxy / Tailscale path.
FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    SUPNUM_BRIDGE_PORT=8787 \
    SUPNUM_LOG_LEVEL=info

WORKDIR /srv/bridge

# Create non-root user
RUN groupadd -r supnum && useradd -r -g supnum -d /srv/bridge -s /sbin/nologin supnum \
    && chown -R supnum:supnum /srv/bridge

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY --chown=supnum:supnum app ./app

# Ensure data directory exists and is writable by supnum user
RUN mkdir -p /app/data && chown -R supnum:supnum /app/data

USER supnum

EXPOSE 8787

# Port and log level are overridable at runtime via SUPNUM_BRIDGE_PORT /
# SUPNUM_LOG_LEVEL; no secrets are baked in.
# Use exec for proper signal forwarding; lowercase log level for uvicorn CLI.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${SUPNUM_BRIDGE_PORT:-8787} --log-level ${SUPNUM_LOG_LEVEL:-info}"]