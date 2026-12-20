# Data and perception boundary

Generate a fixture from Python with `generate("noisy", seed=7, hz=20, noise_m=0.3)` from adas_lab.scenarios. Each Scenario contains equal-length frames and truth tuples and a separate tuple of labelled windows. A missing frame is None. Truth stores time, x and y. Windows store object_id, start and end. No detector should consume these annotations.

## CSV input

Use UTF-8 with the header in [observations.csv](../examples/observations.csv). All required column names must appear once, even when the file contains no observations. Numeric fields must be finite.

| Column | Contract |
|---|---|
| time | Seconds since start, nonnegative and strictly increasing per ID |
| object_id | Stable nonempty string |
| kind | vehicle or pedestrian |
| x | Longitudinal position in metres, positive ahead |
| y | Lateral position in metres, positive right |
| distance | Positive estimated longitudinal gap in metres, not slant range |
| ego_speed | Nonnegative speed in m/s, contextual metadata |
| confidence | Observation quality from 0 to 1 |

The synthetic input uses measured x as distance. The traces use true_x and true_y for reference coordinates, lateral for measured y and warning for event emission. Missing numeric values serialize as null in JSON.

Run this example from the repository root:

```python
from pathlib import Path
from adas_lab.config import Config
from adas_lab.providers import read_csv
from adas_lab.risk import assess
from adas_lab.tracking import Tracker
from adas_lab.warnings import WarningManager

config = Config()
tracker = Tracker(config)
warnings = WarningManager(config)
for obs in read_csv(Path("examples/observations.csv")):
    speed = tracker.update(obs.object_id, obs.time, obs)
    risk = assess(obs, speed, config)
    warnings.update(obs.object_id, obs.time, risk)
print(warnings.events)
```

The file contains complete ticks for one ID. A sparse CSV cannot distinguish dropped frames from slower sampling. For known gaps, reconstruct the acquisition clock and call both state machines at absent ticks using None for the observation and the resulting invalid risk. Do not compute precision or recall without independent event labels.

## Future YOLO and OpenCV adapter

Implement the iterable Provider protocol or write the same CSV columns. Record capture timestamps before inference. Map supported YOLO classes, associate detections across frames upstream and synchronize ego speed. Bounding boxes alone give no metric depth. Calibrate camera intrinsics and extrinsics, correct distortion and project bottom-centre ground contacts onto a validated road plane or use synchronized depth. Transform to the ego frame and account for the sensor offset. Lane estimates can supply a local centreline for lateral offsets once the corridor model is extended.

Reject unreliable projections and occluded contacts. Validate range error separately with independent measurements. Detector confidence alone does not quantify geometric uncertainty. Keep model loading outside the risk package.
