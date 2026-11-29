FROM quay.io/fedora/python-313 AS base
USER 0
WORKDIR /rx
RUN  curl -fsSL https://pixi.sh/install.sh | PIXI_VERSION=v0.83.0 sh
ENV  PATH="$HOME/.pixi/bin:${PATH}"
ENV  CONTAINER_HOME=$HOME

# ---------- development gpu image ----------
FROM base AS rx_full_gpu
RUN  pixi config set --global detached-environments /opt/pixi-envs
COPY pixi.toml pixi.lock ./
RUN  pixi install --frozen -e dev-gpu
CMD  pixi install --frozen -e dev-cpu && pixi shell -e dev-cpu
# ---------- development gpu image ----------
FROM base AS rx_full_cpu
RUN  pixi config set --global detached-environments /opt/pixi-envs
COPY pixi.toml pixi.lock ./
RUN  pixi install --frozen -e dev-cpu
CMD  pixi install --frozen -e dev-cpu && pixi shell -e dev-cpu
# ---------- CI/CD image ----------
FROM base AS rx_cicd
COPY pixi.toml pixi.lock ./
RUN  pixi install --frozen -e ci-cd
COPY src/             ./src
RUN  pixi run --as-is -e ci-cd sh -c 'uv pip install --no-deps $(for d in src/*/; do printf -- "-e %s " "$d"; done)'
CMD  ["pixi", "shell", "-e", "ci-cd"]
