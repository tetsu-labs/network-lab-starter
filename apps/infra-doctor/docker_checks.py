"""Read-only Docker inventory through the platform's default local transport."""
import os
import re


ENDPOINTS = {
    "windows": "npipe:////./pipe/docker_engine",
    "linux": "unix:///var/run/docker.sock",
    "wsl": "unix:///var/run/docker.sock",
}
LIMIT = 25


def docker_status(kind, command):
    endpoint = ENDPOINTS.get(kind)
    result = {"environment": kind, "endpoint": endpoint, "status": "UNKNOWN",
              "engine": None, "containers": None}
    if endpoint is None:
        return {**result, "detail": "Unsupported environment"}

    # Request a fixed local endpoint with no inherited Docker overrides.
    env = {key: value for key, value in os.environ.items()
           if not key.upper().startswith("DOCKER_")}
    args = ["docker", "--host", endpoint]
    version = command(args + ["version", "--format", "{{.Server.Version}}"], env=env)
    engine = version.get("stdout", version.get("detail", "")).strip()
    if version["status"] != "OK" or not re.fullmatch(r"[0-9][a-zA-Z0-9.+~_-]{0,79}", engine):
        return {**result, "detail": "Local Docker Engine version unavailable"}
    result["engine"] = engine

    listing = command(args + ["container", "ls", "--last", str(LIMIT), "--no-trunc",
                              "--format", "{{.ID}} {{.State}} {{.HealthStatus}}"], env=env)
    if listing["status"] != "OK":
        return {**result, "detail": "Container listing unavailable"}
    rows = []
    for line in listing.get("stdout", listing.get("detail", "")).splitlines():
        entry = re.fullmatch(r"([a-f0-9]{64}) ([a-z]+) ([a-z-]*)", line.rstrip("\r"))
        if not entry or len(rows) >= LIMIT:
            return {**result, "detail": "Unexpected container listing format"}
        identifier, state, health = entry.groups()
        rows.append({"id": identifier, "state": state, "health": health or None})
    return {**result, "status": "OK", "containers": rows, "container_limit": LIMIT}
