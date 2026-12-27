#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a server against a delivery index (`resource-index/1`) the way a host would use it.

    python3 Tools/check_delivery.py <base> [--index <file>] [--license <id> ...] [--family <id> ...]

Fetches every file of the selected families and compares size, SHA-256 and headers. Then it asks
for the font files of all families whose licence is not selected, which must not be there. Works
with the index of any provider. It sends no credentials and changes nothing.
"""
import argparse
import concurrent.futures
import hashlib
import json
import pathlib
import urllib.error
import urllib.parse
import urllib.request

from build_delivery_index import HOSTED_LICENSES

INDEX = pathlib.Path(__file__).resolve().parents[1] / "Sources/Fonts/Resources/Fonts/delivery-index.json"
ORIGIN = "https://example.org"
LOCAL = {"127.0.0.1", "localhost", "::1"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


opener = urllib.request.build_opener(NoRedirect)


def address(base, file):
    return f"{base}/files/{file['sha256']}/{urllib.parse.quote(file['path'].rsplit('/', 1)[-1])}"


def request(url, method):
    # The origin makes the server answer as it would for a web page of another site.
    return urllib.request.Request(url, method=method, headers={
        "User-Agent": "delivery-check/1", "Origin": ORIGIN})


def present(base, file):
    """The reasons why this file is not served as announced."""
    url = address(base, file)
    try:
        with opener.open(request(url, "GET"), timeout=60) as answer:
            data, headers = answer.read(file["bytes"] + 1), answer.headers
    except urllib.error.HTTPError as error:
        return [f"{url}: status {error.code}"]
    except OSError as error:
        return [f"{url}: {error}"]
    problems = []
    if len(data) != file["bytes"] or hashlib.sha256(data).hexdigest() != file["sha256"]:
        problems.append(f"{url}: other bytes than announced")
    if "immutable" not in (headers.get("Cache-Control") or ""):
        problems.append(f"{url}: Cache-Control is {headers.get('Cache-Control')!r}")
    if file["role"] == "font" and not (headers.get("Content-Type") or "").startswith("font/"):
        problems.append(f"{url}: Content-Type is {headers.get('Content-Type')!r}")
    if file["role"] == "font" and headers.get("Access-Control-Allow-Origin") not in ("*", ORIGIN):
        problems.append(f"{url}: web pages of other sites can't use it (no CORS header)")
    return problems


def absent(base, file):
    url = address(base, file)
    try:
        with opener.open(request(url, "HEAD"), timeout=60) as answer:
            return [f"{url}: served with status {answer.status}, but its licence is not selected"]
    except urllib.error.HTTPError as error:
        return [] if error.code == 404 else [f"{url}: status {error.code} instead of 404"]
    except OSError as error:
        return [f"{url}: {error}"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    parser.add_argument("--index", type=pathlib.Path, default=INDEX)
    parser.add_argument("--license", action="append")
    parser.add_argument("--family", action="append", default=[])
    args = parser.parse_args()
    base = args.base.rstrip("/")
    parts = urllib.parse.urlsplit(base)
    if parts.scheme != "https" and parts.hostname not in LOCAL:
        raise SystemExit("delivery FAIL: the base must use https")
    index = json.loads(args.index.read_text(encoding="utf-8"))
    if index["format"] != "resource-index/1":
        raise SystemExit(f"delivery FAIL: unknown index format {index['format']}")
    licenses = set(args.license or HOSTED_LICENSES)
    admitted = [p for p in index["packs"] if p["license"] in licenses]
    if unknown := set(args.family) - {p["id"] for p in admitted}:
        raise SystemExit(f"delivery FAIL: unknown or not selected {sorted(unknown)}")
    chosen = [p for p in admitted if not args.family or p["id"] in args.family]
    if not chosen:
        raise SystemExit("delivery FAIL: no family selected")
    wanted = {address(base, f): f for p in chosen for f in p["files"]}
    allowed = {f["sha256"] for p in admitted for f in p["files"]}
    refused = {address(base, f): f for p in index["packs"] if p["license"] not in licenses
               for f in p["files"] if f["role"] != "notice" and f["sha256"] not in allowed}
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        problems = [line for lines in pool.map(lambda f: present(base, f), wanted.values()) for line in lines]
        problems += [line for lines in pool.map(lambda f: absent(base, f), refused.values()) for line in lines]
    if problems:
        print("\n".join(problems[:20]))
        raise SystemExit(f"delivery FAIL: {len(problems)} problems")
    print(f"delivery PASS: {len(chosen)} families, {len(wanted)} files, "
          f"{sum(f['bytes'] for f in wanted.values())} bytes; {len(refused)} other files not served")


if __name__ == "__main__":
    main()
