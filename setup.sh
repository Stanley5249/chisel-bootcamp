#!/bin/bash
set -e

# Download cs if not present
if [ ! -f "cs" ]; then
    echo "Downloading coursier..."
    curl -fL "https://github.com/coursier/launchers/raw/master/cs-x86_64-pc-linux.gz" | gzip -d > cs
    chmod +x cs
fi

# Install almond
SCALA_VERSION=2.12.12
ALMOND_VERSION=0.10.9

./cs bootstrap \
    almond:${ALMOND_VERSION} \
    --scala ${SCALA_VERSION} \
    -o almond --force
./almond --install --force

# Install scalafmt for code formatting
echo "Installing scalafmt..."
./cs install scalafmt

python patch_kernel.py
