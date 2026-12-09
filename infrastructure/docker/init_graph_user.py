"""Provision the configured native account on the optional Community graph database."""

import base64
import json
import os
from urllib.request import Request, urlopen


def main():
    username = os.environ["LOCAL_USER"]
    if username == "neo4j":
        return
    password = os.environ["LOCAL_PASSWORD"]
    auth = base64.b64encode(f"neo4j:{password}".encode()).decode()
    statement = {
        "statement": "CREATE USER $name IF NOT EXISTS SET PASSWORD $password CHANGE NOT REQUIRED",
        "parameters": {"name": username, "password": password},
    }
    request = Request(
        "http://neo4j:7474/db/system/tx/commit",
        data=json.dumps({"statements": [statement]}).encode(),
        headers={"Authorization": f"Basic {auth}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=15) as response:
        errors = json.load(response)["errors"]
    if errors:
        raise RuntimeError(f"Graph account initialization failed ({errors[0]['code']})")


if __name__ == "__main__":
    main()
