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

    def test_server_process_kill(self):
        from moto.server import ThreadedMotoServer
        import os
        import subprocess
        import sys
        server=ThreadedMotoServer(port=0,verbose=False)
        server.start()
        self.addCleanup(server.stop)
        host,port=server.get_host_and_port()
        endpoint=f"http://127.0.0.1:{port}"
        client=boto3.client("s3",endpoint_url=endpoint,region_name="us-east-1",
                            aws_access_key_id="test",aws_secret_access_key="test")
        client.create_bucket(Bucket="matches")
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/"session.json").write_text('{"state":"done"}')
            (folder/"cam0.mp4").write_bytes(b"a"*(11*1024*1024))
            code="""
import sys,os
from pathlib import Path
import boto3
from pitchcam.uploader import upload
client=boto3.client('s3',endpoint_url=sys.argv[2],region_name='us-east-1',aws_access_key_id='test',aws_secret_access_key='test')
original=client.upload_part
def part(**kw):
 if kw['PartNumber']==2: os._exit(9)
 return original(**kw)
client.upload_part=part
upload(Path(sys.argv[1]),client,'matches',['home'],network=lambda _:True)
"""
            result=subprocess.run([sys.executable,"-c",code,tmp,endpoint],env={**os.environ,"NO_PROXY":"127.0.0.1,localhost"})
            self.assertEqual(result.returncode,9)
            entry=json.loads((folder/".upload.json").read_text())["files"]["cam0.mp4"]
            upload_id=entry["id"]
            self.assertEqual(len(entry["parts"]),1)
            upload(folder,client,"matches",["home"],network=lambda _:True)
            state=json.loads((folder/".upload.json").read_text())
            self.assertEqual(state["files"]["cam0.mp4"]["id"],upload_id)
            self.assertEqual(state["status"],"verified")
