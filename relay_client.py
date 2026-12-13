"""Explicit relay transport over a local SSH tunnel; never decrypts bundles."""
import argparse
import getpass
import hashlib
from pathlib import Path

import httpx
from device_sync import LIMIT
from sync_relay import DIGEST, valid_bundle


def status(client):
    response = client.get("/v1/status")
    response.raise_for_status()
    data = response.json()
    digest, size = data["digest"], data["size"]
    if type(size) is not int or (digest is None and size != 0) or (digest is not None and
        (not isinstance(digest,str) or not DIGEST.fullmatch(digest) or not 0 < size <= LIMIT)):
        raise ValueError("Invalid relay status.")
    return digest,size


def publish(client, blob, expected):
    if not valid_bundle(blob):
        raise ValueError("Invalid bundle envelope.")
    response = client.put("/v1/bundle", content=blob, headers={
        "Content-Type":"application/octet-stream","X-Expected-Digest":expected or "empty"})
    response.raise_for_status()
    digest = hashlib.sha256(blob).hexdigest()
    if response.json().get("digest") != digest:
        raise ValueError("Unexpected relay response.")
    return digest


def download(client, digest):
    if not isinstance(digest,str) or not DIGEST.fullmatch(digest):
        raise ValueError("Invalid expected digest.")
    with client.stream("GET", "/v1/bundle/"+digest) as response:
        response.raise_for_status()
        blob = bytearray()
        for part in response.iter_bytes(chunk_size=8192):
            blob.extend(part)
            if len(blob)>LIMIT:
                raise ValueError("Bundle too large.")
    data = bytes(blob)
    if not valid_bundle(data) or hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError("Bundle integrity failure.")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("status","upload","download"))
    parser.add_argument("file",nargs="?",type=Path)
    parser.add_argument("--port",type=int,default=8765)
    args = parser.parse_args()
    if not 1024<=args.port<=65535:
        parser.error("Choose a port from 1024 to 65535.")
    if args.action!="status" and (args.file is None or args.file.suffix.lower()!=".jarvis-sync"):
        parser.error("Provide a .jarvis-sync file.")
    token=getpass.getpass("Relay token: ")
    if not DIGEST.fullmatch(token):
        raise SystemExit("Invalid relay token.")
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{args.port}", headers={"Authorization":"Bearer "+token},
                          timeout=10.0, trust_env=False, follow_redirects=False) as client:
            digest,size=status(client)
            print("Mailbox:",digest or "empty","bytes:",size)
            if args.action=="upload":
                with args.file.open("rb") as source:
                    blob=source.read(LIMIT+1)
                if input("Type PUBLISH to replace the displayed mailbox version: ")!="PUBLISH":
                    return
                print("Published:",publish(client,blob,digest))
            elif args.action=="download":
                if digest is None:
                    print("Mailbox empty.")
                    return
                blob=download(client,digest)
                with args.file.open("xb") as target:
                    target.write(blob)
                print("Downloaded. Preview and import separately with device_sync.py.")
    except (httpx.HTTPError,OSError,ValueError,KeyError,TypeError):
        raise SystemExit("Relay operation failed. Check tunnel, token, file and mailbox status. Recheck status before retrying.") from None


if __name__=="__main__":
    main()
