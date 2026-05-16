#!/usr/bin/env bash
set -euo pipefail

sudo dnf -y update
sudo dnf -y install dnf-utils ca-certificates curl

sudo dnf config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
sudo dnf -y install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"

echo "Docker installed. Log out and back in to use docker without sudo."
