import json
from pathlib import Path
import tempfile
import unittest
import boto3
from moto import mock_aws
from pitchcam.uploader import upload


class UploadTest(unittest.TestCase):
    @mock_aws
    def test_interruption_resume_and_verify(self):
        client=boto3.client("s3",region_name="us-east-1")
        client.create_bucket(Bucket="matches")
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/"session.json").write_text(json.dumps({"state":"done"}))
            payload=b"x"*(11*1024*1024)
            (folder/"cam0.mp4").write_bytes(payload)
            actual=client.upload_part
            calls=[]
            def interrupted(**kwargs):
                calls.append(kwargs["PartNumber"])
                if len(calls)==2:
                    raise ConnectionError("power loss")
                return actual(**kwargs)
            client.upload_part=interrupted
            with self.assertRaises(ConnectionError):
                upload(folder,client,"matches",["home"],network=lambda _:True)
            client.upload_part=actual
            upload(folder,client,"matches",["home"],network=lambda _:True)
            self.assertEqual(client.get_object(Bucket="matches",Key=folder.name+"/cam0.mp4")["Body"].read(),payload)
            self.assertTrue((folder/"cam0.mp4").exists())
            self.assertEqual(json.loads((folder/".upload.json").read_text())["status"],"verified")
            with self.assertRaises(ConnectionError):
                upload(folder,client,"matches",["home"],network=lambda _:False)
