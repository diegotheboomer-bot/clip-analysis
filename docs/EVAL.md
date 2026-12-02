# Evaluate processed matches

Run hauk eval MATCH --player-key players.json --points points.json --ball-key ball.json --id-key identities.json --min-frame 451. All keys are optional. Each run prints a table and writes a uniquely named JSON file under MATCH/evaluations, with key hashes and the held-out frame threshold.

The player adapter accepts the existing pixel key with frames containing frame and dots entries [x,y,role]. Supply calibration points and the panorama geometry and background. A second format uses coordinates="pitch_metres" and frames containing frame and players. Each player has x, y and role. Matching is one-to-one within two metres. Extra predictions are counted on keyed frames only.

The existing ball key contains frames with frame and ball=[x,y] or null. It evaluates pano.ball.json candidates through the existing tracker. The tracker sees its full sequence as context. Only scored frames are filtered by --min-frame.

Persistent identity keys use the pitch_metres format and add a stable id to each player. Label the same physical person consistently across observations. A switch is a change in the matched predicted ID for that person between keyed observations, including across a missed observation. The converter accepts CSV columns frame,person_id,x_m,y_m,role.

python pitchcam/training/convert_id_key.py checked.csv identities.json

Convert manually checked observations. Copying predicted identities into a key would measure agreement with itself. ID-switch coverage depends on the density of human observations. Real match keys must establish identity through meetings and occlusions.
