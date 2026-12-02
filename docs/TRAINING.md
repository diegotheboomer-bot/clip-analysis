# Player correction loop

1. Record and keep the original clips, timestamp sidecars and session.json.
2. Process with the current exported model. Save its revision and the options used.
3. Review unclear identity meetings and detector failures. Identity decisions change names but do not establish detector boxes.
4. Correct all player boxes on chosen frames. Export JSON with frames entries containing frame, boxes and reviewed=true. Boxes are panorama pixel [left,top,right,bottom]. An empty boxes list is a confirmed negative. Frames count from zero. The current ball label page exports ball clicks, so use its export with make_ball_tiles.py. Player boxes need a box annotation tool or this explicit JSON format.
5. Run python pitchcam/training/correction_tiles.py clip.mp4 corrected.json extra-tiles --identity-decisions identity-decisions.json. Identity decisions are copied as provenance. Only reviewed box frames are used.
6. For a general fully labelled export use make_player_tiles.py VIDEO BOXES OUTPUT --split train. The grid uses 1280-pixel tiles and 1024 stride. It retains boxes with at least half their area in the tile and 15% of empty tiles, using seed zero. Training gets 25% grey-copy probability and hue shifts up to half the hue range. The notebook applies hue, saturation and brightness augmentation during training. Validation receives no augmentation.
7. Add these tiles to a training match split and retrain with the existing notebook. Keep whole physical matches together. Never train on the held-out match.
8. Export the model, process the held-out match with the same settings, then run hauk eval with the held-out frame threshold. Compare found players, extras, metre error and ID switches. The detector change must be scored before any tracking adjustment.

Synthetic tests verify crop geometry and saved labels. Real footage must confirm that corrected boxes improve coverage without increasing false detections. No weights or datasets are fetched by the tile scripts.
