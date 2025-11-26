#!/bin/bash
set -e

# Download cs if not present
if [ ! -f "cs" ]; then
    echo "Downloading coursier..."
    curl -fL "https://github.com/coursier/launchers/raw/master/cs-x86_64-pc-linux.gz" | gzip -d > cs
    chmod +x cs
fi

# Install almond
SCALA_VERSION=2.12.10
ALMOND_VERSION=0.9.1

./cs bootstrap \
    -r jitpack \
    --shared-target user \
    --shared sh.almond:scala-kernel-api_${SCALA_VERSION}@user \
    sh.almond:scala-kernel_${SCALA_VERSION}:${ALMOND_VERSION} \
    -o almond
./almond --install --force

python patch_kernel.py

