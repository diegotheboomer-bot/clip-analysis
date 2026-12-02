# Experimental pitch proposal

Run python -m pitchcam.autocalib pano.background.jpg proposed-points.json --length 100 --width 64.

The prototype reuses white-line extraction and landmark geometry from pitchmap. It finds a full visible boundary quadrilateral and fits a homography using known pitch dimensions. An optional Geometry object passed to propose enables refinement through pitchmap.calibrate. The command writes a separate proposal and leaves the processing configuration alone.

The confidence is capped at 0.6 because four boundary corners cannot establish orientation or fixed penalty-box geometry. Every proposal requires manual confirmation. Incomplete boundaries and low line support return zero confidence. This conservative prototype remains off by default.

Three generated perspective views produced mean corner errors of 0.318, 0.585 and 0.340 metres. These are geometric checks on full synthetic boundaries. The camera-aware refinement was not validated on match geometry. Worn paint, shadows, artificial turf seams, white advertisements and 3G surface markings can create incorrect boundaries. A cropped pitch usually omits corners. Distorted stitched lines need the original camera geometry. None of the synthetic errors establish real-pitch accuracy.
