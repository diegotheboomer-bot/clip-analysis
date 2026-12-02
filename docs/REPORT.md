# Match report

Run hauk report MATCH_FOLDER after processing. It writes report.json and report.html. The HTML embeds its own styles and works offline.

The positions CSV uses frame,time_s,track_id,role,x_m,y_m,estimated. An optional half column overrides session.json's match.half for combined matches. Otherwise each recording is one half. Distances use consecutive sightings at most one second apart within the same player and half. Missing spans are excluded. Speeds are interval averages. A sprint is a continuous series of intervals above 6 m/s. High-intensity distance and seconds include intervals above 4 m/s. A gap or slower interval ends the sprint. Reported speed is susceptible to tracking jitter and needs validation against observed motion.

The report requires match.length and match.width in session.json. Coordinates are centred on the pitch. Width and depth use the full range of outfield players in each frame with at least two players. Line height averages the four deepest available outfield positions from the defended goal. The median keeper position determines each team's defended end independently for each half. If the keeper is absent or too near midfield, line height is unavailable. Team shape is a mean over sampled frames.

Each numeric metric has value and uses_estimated_positions in JSON. The page marks estimates with an asterisk. Markers are conservative across contributing intervals. Distance excludes a gap over one second even if estimated values bracket it. Zero distance for a single sighting means no measurable interval.

## Ball proximity

Place an optional pano.ball-path.json in the match folder. It has coordinates="pitch_metres" and frames with frame,x_m,y_m,half,estimated. Set airborne=true to exclude a sample from ground proximity. Counts mean that a player's sampled position was within two metres of the ball. They do not establish possession or touches.

balltrack.track returns frame-indexed pixel tuples [x,y,confidence,estimated]. These require verified geometry and a ground-contact decision before metre statistics are valid. A raw pixel path is never silently treated as metres. Projecting an airborne ball onto the ground creates misleading speed and proximity. Ground projection remains an explicit preparation step.

## Optional physics review

Run python -m pitchcam.ball_physics BALL_PATH pano.positions.csv flags.json --fps 25. This module is invoked separately and leaves all tracks intact. It flags speed above 40 m/s and direction changes over 60 degrees at sampled speeds above 2 m/s without a player within three metres. Gaps over half a second and half boundaries are excluded. If measured z_m values exist, a low local height minimum can flag a probable bounce. A 2D pixel curve cannot establish a bounce.

Real footage must confirm calibration scale, stable IDs, half assignment, movement estimates and the interpretation of ball ground contact before these figures are used in coaching or fitness decisions.
