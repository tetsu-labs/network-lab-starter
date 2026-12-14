#!/usr/bin/env bash
set -u

echo "# Docker status collection"
echo "## Date"
date

echo "## Host"
hostname

echo "## Docker version"
docker version 2>&1 || true

echo "## Docker info summary"
docker info 2>&1 | sed -n '1,60p' || true

echo "## Running containers"
docker ps 2>&1 || true

echo "## All containers"
docker ps -a 2>&1 || true

echo "## Images"
docker images 2>&1 || true

echo "## Networks"
docker network ls 2>&1 || true

echo "## Volumes"
docker volume ls 2>&1 || true

echo "## Resource usage"
docker stats --no-stream 2>&1 || true
