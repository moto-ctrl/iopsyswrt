FROM ubuntu:20.04

# Install prerequisites for the "iop" script and iopsys-taas
ENV TZ=UTC

RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && \
    echo $TZ > /etc/timezone

RUN DEBIAN_FRONTEND=noninteractive dpkg --add-architecture i386 && \
    apt-get -y update && \
    apt-get -y install \
        locales \
        sudo \
        wget \
        expect \
        socat \
        curl \
        gnupg \
        sshpass \
        tzdata \
        trickle \
        python3-mako \
        python3-pip \
        python3-yaml && \
    rm -rf /var/lib/apt/lists/*

RUN pip install keycloak-client

# Install Node.js
ARG NODEJS_VERSION_MAJOR=16
RUN mkdir -p /etc/apt/keyrings && \
    curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key | gpg --dearmor -o /etc/apt/keyrings/nodesource.gpg && \
    echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_${NODEJS_VERSION_MAJOR}.x nodistro main" > /etc/apt/sources.list.d/nodesource.list && \
    apt-get -y update && \
    apt-get install -y nodejs && \
    npm install --global typescript yarn && \
    rm -rf /var/lib/apt/lists/*

# 1. Create new unprivileged user "dev"
# 2. Install fixuid to accomodate for the host machine UID/GID
ARG FIXUID_VERSION=0.5.1
RUN useradd -m -s /bin/bash dev && \
    curl -fsSL "https://github.com/boxboat/fixuid/releases/download/v${FIXUID_VERSION}/fixuid-${FIXUID_VERSION}-linux-amd64.tar.gz" | tar -C /usr/local/bin -xzf -

# Copy fixuid configuration
COPY docker/fixuid.yml /etc/fixuid/config.yml

# Copy git configuration to dev's home folder
COPY --chown=dev:dev docker/gitconfig /home/dev/.gitconfig

# Run "iop setup_host" inside image to install necessary SDK dependencies
COPY iop /

RUN echo 'debconf debconf/frontend select Noninteractive' | sudo debconf-set-selections && \
    ln -fs /usr/share/zoneinfo/Etc/UTC /etc/localtime && \
    yes | /iop setup_host && \
    rm /iop && \
    rm -rf /var/lib/apt/lists/*

# Install Coccinelle
ARG COCCINELLE_VERSION=1.1.1
RUN apt-get -y update && \
    apt-get -y install ocaml \
        ocaml-native-compilers \
        libpycaml-ocaml-dev \
        libpcre-ocaml-dev \
        libmenhir-ocaml-dev && \
    git clone --branch=${COCCINELLE_VERSION} https://github.com/coccinelle/coccinelle.git /tmp/coccinelle-src && \
    cd /tmp/coccinelle-src && \
    ./autogen && \
    ./configure && \
    make && \
    make install && \
    apt-get -y autoremove --purge ocaml \
        ocaml-native-compilers \
        libpycaml-ocaml-dev \
        libpcre-ocaml-dev \
        libmenhir-ocaml-dev  && \
    rm -r /tmp/coccinelle-src && \
    rm -rf /var/lib/apt/lists/*

RUN echo "dev ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers.d/10-dev

ENTRYPOINT ["/usr/local/bin/fixuid", "-q"]
CMD ["bash"]

RUN mkdir -p /home/dev/iopsyswrt /home/dev/.ssh \
    && chown -R dev:dev /home/dev

USER dev:dev
WORKDIR /home/dev/iopsyswrt
VOLUME ["/home/dev/iopsyswrt"]
