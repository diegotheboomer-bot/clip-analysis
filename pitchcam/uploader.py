"""Resumable S3 multipart upload. Local recordings are always retained."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

import boto3
from filelock import FileLock


def home_wifi(allowed):
    result = subprocess.run(["nmcli", "-g", "GENERAL.CONNECTION,IP4.ADDRESS", "device", "show", "wlan0"],
                            capture_output=True, text=True, timeout=5, check=True).stdout.splitlines()
    return bool(result and result[0] in allowed and result[0] != "HaukCam"
                and not any("10.42.0.1/" in line for line in result[1:]))


def save(path, data):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w") as out:
        json.dump(data, out)
        out.flush()
        os.fsync(out.fileno())
    tmp.replace(path)


def upload(folder, client, bucket, allowed, prefix="", chunk=8*1024*1024, bandwidth=0, network=home_wifi):
    if chunk < 5*1024*1024:
        raise ValueError("S3 parts must be at least 5 MiB")
    state_path = folder / ".upload.json"
    with FileLock(str(folder / ".upload.lock"), timeout=0):
        meta = json.loads((folder/"session.json").read_text())
        if meta.get("state") != "done":
            raise ValueError("Only finished sessions can upload")
        state = json.loads(state_path.read_text()) if state_path.exists() else {"files":{}}
        state["status"] = "uploading"
        save(state_path,state)
        try:
            files = sorted(p for p in folder.iterdir() if p.is_file() and not p.name.startswith("."))
            for path in files:
                key = "/".join(filter(None,[prefix.strip("/"),folder.name,path.name]))
                signature = [path.stat().st_size,path.stat().st_mtime_ns,bucket,key,chunk]
                entry = state["files"].get(path.name,{})
                if entry.get("signature") != signature:
                    entry = {"signature":signature,"parts":[]}
                    state["files"][path.name] = entry
                def connected():
                    if not network(allowed):
                        raise ConnectionError("Waiting for configured home Wi-Fi")
                connected()
                sha = hashlib.sha256()
                with path.open("rb") as source:
                    for data in iter(lambda:source.read(chunk),b""):
                        sha.update(data)
                digest = sha.hexdigest()
                # A completed upload may have lost its final local checkpoint.
                try:
                    head = client.head_object(Bucket=bucket,Key=key)
                    complete = head["ContentLength"] == signature[0] and head.get("Metadata",{}).get("sha256") == digest
                except client.exceptions.ClientError as exc:
                    if exc.response["Error"]["Code"] not in ("404","NoSuchKey","NotFound"):
                        raise
                    complete = False
                if not complete:
                    if not entry.get("id"):
                        entry["id"] = client.create_multipart_upload(Bucket=bucket,Key=key,Metadata={"sha256":digest})["UploadId"]
                        entry["parts"] = []
                        save(state_path,state)
                    with path.open("rb") as source:
                        for number,data in enumerate(iter(lambda:source.read(chunk),b""),1):
                            connected()
                            md5 = hashlib.md5(data).hexdigest()
                            old = next((p for p in entry["parts"] if p["PartNumber"]==number),None)
                            if old and old["ETag"].strip('"') == md5:
                                continue
                            start = time.monotonic()
                            import base64
                            part = client.upload_part(Bucket=bucket,Key=key,UploadId=entry["id"],
                                PartNumber=number,Body=data,ContentMD5=base64.b64encode(bytes.fromhex(md5)).decode())
                            entry["parts"] = [p for p in entry["parts"] if p["PartNumber"]!=number]
                            entry["parts"].append({"PartNumber":number,"ETag":part["ETag"]})
                            save(state_path,state)
                            if bandwidth:
                                time.sleep(max(0,len(data)/bandwidth-(time.monotonic()-start)))
                    if [path.stat().st_size,path.stat().st_mtime_ns] != signature[:2]:
                        raise ValueError("Local file changed during upload")
                    connected()
                    client.complete_multipart_upload(Bucket=bucket,Key=key,UploadId=entry["id"],
                        MultipartUpload={"Parts":sorted(entry["parts"],key=lambda p:p["PartNumber"])})
                # Read-back hash also works with stores whose multipart ETags use encryption.
                connected()
                remote = client.get_object(Bucket=bucket,Key=key)["Body"]
                check = hashlib.sha256()
                with remote:
                    for data in iter(lambda:remote.read(chunk),b""):
                        connected()
                        check.update(data)
                        if bandwidth:
                            time.sleep(len(data)/bandwidth)
                if check.hexdigest()!=digest:
                    raise ValueError("Uploaded checksum mismatch")
                entry["verified"] = True
                save(state_path,state)
            state["status"] = "verified"
        except Exception as exc:
            state["status"] = "waiting"
            state["message"] = str(exc)
            raise
        finally:
            save(state_path,state)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--bucket",required=True)
    parser.add_argument("--endpoint")
    parser.add_argument("--home",action="append",required=True,help="Allowed NetworkManager connection name")
    parser.add_argument("--prefix",default="")
    parser.add_argument("--bandwidth",type=int,default=0,help="bytes/sec, zero means unlimited")
    a=parser.parse_args()
    client=boto3.client("s3",endpoint_url=a.endpoint)
    upload(a.folder,client,a.bucket,a.home,a.prefix,bandwidth=a.bandwidth)


if __name__=="__main__":
    main()
