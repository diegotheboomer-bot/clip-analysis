# Upload recordings

Install the pinned dependencies. Supply bucket credentials through the normal AWS credential provider, outside the repository. Run the uploader through a timer or repeat the command after a failed connection.

```sh
python pitchcam/uploader.py ~/recordings/SESSION --bucket matches   --endpoint https://your-s3-endpoint --home 'Home connection'   --bandwidth 2000000
```

The allowed home value is the NetworkManager connection name for wlan0. Repeat --home for additional home networks. HaukCam and its hotspot address are rejected. Each upload part and each verification chunk checks the network. The minimum multipart size is 5 MiB. Progress is persisted in .upload.json. Local files are retained. The final checksum verification downloads the object again, so account for both upload and verification traffic. Orphan multipart uploads can occur if power fails between remote creation and the local checkpoint. Configure a bucket lifecycle rule to expire abandoned multipart uploads.

The recorder status shows saved upload receipts. This command is manually scheduled. It has yet to be verified against a production storage provider or on Pi home Wi-Fi.
