FROM --platform=linux/amd64 debian:trixie-slim@sha256:4876fdea29cac1a33a3195f1eb1952feb1fca7dd6dd00be3e2f1879cf20d34d2

# Freeze the linker, compiler and dependency resolution. Keep APT signature checks.
RUN rm -f /etc/apt/sources.list /etc/apt/sources.list.d/* \
    && printf '%s\n' \
       'deb [check-valid-until=no] http://snapshot.debian.org/archive/debian/20261230T000000Z/ trixie main' \
       'deb [check-valid-until=no] http://snapshot.debian.org/archive/debian/20261230T000000Z/ trixie-backports main' \
       'deb [check-valid-until=no] http://snapshot.debian.org/archive/debian-security/20261230T000000Z/ trixie-security main' \
       > /etc/apt/sources.list \
    && apt-get -o Acquire::Retries=3 update \
    && apt-get install -y --no-install-recommends \
       gcc=4:14.2.0-1 gcc-14=14.2.0-19 libgcc-14-dev=14.2.0-19 \
       binutils=2.44-3 libc6=2.41-12+deb13u6 libc6-dev=2.41-12+deb13u6 \
       python3 \
       rustc=1.99.1+dfsg1-1~bpo13+1 cargo=1.99.1+dfsg1-1~bpo13+1 \
       libstd-rust-dev=1.99.1+dfsg1-1~bpo13+1 libstd-rust-1.99=1.99.1+dfsg1-1~bpo13+1 \
       libstd-rust-dev-wasm32=1.99.1+dfsg1-1~bpo13+1 \
       libllvm22=1:22.1.8-1~deb13u5 lld-22=1:22.1.8-1~deb13u5 llvm-22=1:22.1.8-1~deb13u5 \
    && rm -rf /var/lib/apt/lists/*

ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC
WORKDIR /build
ENTRYPOINT ["python3", "/source/build/campaign.py"]
