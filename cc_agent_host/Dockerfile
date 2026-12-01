FROM ghcr.io/home-assistant/base:3.24

RUN apk add --no-cache bash git jq nginx py3-aiohttp py3-yaml python3 ripgrep su-exec tmux ttyd yamllint

# Unprivileged user for jobs; the HA configuration is mounted below /srv/ha (root only)
RUN adduser -D -H -h /data/agent/home -s /sbin/nologin -u 1000 cc_agent \
    && mkdir -p /srv/ha && chmod 700 /srv/ha \
    && ln -s /srv/ha/config /homeassistant

# Official Claude Code native build (musl), pinned and checksum-verified.
# Same binary the official installer would place; it is not modified.
ARG CLAUDE_CODE_VERSION=2.1.333
ARG SHA512_ARM64=b891554ff680f8a27be1753b2c5d86d6e041468d9dc7bdb1dcd9ed75b92a78e993e399ad5471f4f9844799d14ce3bb4adfda096c150d21452b1960efe9807c3e
ARG SHA512_X64=c2a52183a254dc1e7434da49de6f15b0b5d9b613905f8905df0a21f4b3c0d987459d3848d23df14e92a6b203ac3c2f4a8eee707cfdf10e85db08591452216ba8
SHELL ["/bin/ash", "-eo", "pipefail", "-c"]
RUN case "$(apk --print-arch)" in \
        aarch64) pkg=linux-arm64-musl; sum="$SHA512_ARM64" ;; \
        x86_64)  pkg=linux-x64-musl;   sum="$SHA512_X64" ;; \
        *) echo "unsupported architecture" >&2; exit 1 ;; \
    esac \
    && curl -fsSL -o /tmp/cc.tgz \
        "https://registry.npmjs.org/@anthropic-ai/claude-code-${pkg}/-/claude-code-${pkg}-${CLAUDE_CODE_VERSION}.tgz" \
    && echo "${sum}  /tmp/cc.tgz" | sha512sum -c - \
    && tar -xzf /tmp/cc.tgz -C /tmp package/claude \
    && install -D -m 0755 /tmp/package/claude /usr/lib/cc_agent_host/claude \
    && rm -rf /tmp/cc.tgz /tmp/package \
    && /usr/lib/cc_agent_host/claude --version

ARG BUILD_VERSION=dev
# USE_BUILTIN_RIPGREP=0: Claude Code on musl uses the system ripgrep (official setup for Alpine)
ENV CC_VERSION=$BUILD_VERSION \
    HOME=/data/home \
    CLAUDE_CONFIG_DIR=/data/claude \
    DISABLE_AUTOUPDATER=1 \
    USE_BUILTIN_RIPGREP=0 \
    YAMLLINT_CONFIG_FILE=/usr/share/cc_agent_host/session/yamllint.yaml \
    LANG=C.UTF-8

COPY rootfs /

# `claude` on PATH: the launcher picks the version installed through the update entity, else the image's
RUN ln -s /usr/lib/cc_agent_host/cli-launcher /usr/local/bin/claude && claude --version
