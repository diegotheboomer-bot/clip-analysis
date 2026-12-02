# SPDX-License-Identifier: MIT
"""Two-stage IoU association with constant-velocity box prediction."""
import numpy as np
from scipy.optimize import linear_sum_assignment


def overlap(boxes, others):
    a, b = np.asarray(boxes)[:, None], np.asarray(others)[None, :]
    intersection = np.maximum(0, np.minimum(a[..., 2:], b[..., 2:]) -
                              np.maximum(a[..., :2], b[..., :2])).prod(-1)
    area = np.maximum(0, a[..., 2:] - a[..., :2]).prod(-1)
    other_area = np.maximum(0, b[..., 2:] - b[..., :2]).prod(-1)
    return intersection / np.maximum(area + other_area - intersection, 1e-9)


class Tracker:
    def __init__(self, max_gap=30):
        self.tracks = {}
        self.next_id = 1
        self.max_gap = max_gap

    def update(self, frame, boxes, scores):
        self.tracks = {k:v for k,v in self.tracks.items() if frame-v[2] <= self.max_gap}
        ids = [None] * len(boxes)
        remaining = list(self.tracks)
        high = np.flatnonzero(scores >= .35)
        for group in (high, np.flatnonzero(scores < .35)):
            if not len(group) or not remaining:
                continue
            predicted = [box + velocity * (frame - last)
                         for box, velocity, last in (self.tracks[k] for k in remaining)]
            iou = overlap(predicted, boxes[group])
            costs = np.where(iou >= .25, 1 - iou, 1e4)
            rows, cols = linear_sum_assignment(costs)
            matched = set()
            for row, col in zip(rows, cols):
                if costs[row, col] > 1:
                    continue
                key, idx = remaining[row], group[col]
                box, _, last = self.tracks[key]
                self.tracks[key] = boxes[idx], (boxes[idx]-box)/(frame-last), frame
                ids[idx] = key
                matched.add(key)
            remaining = [k for k in remaining if k not in matched]
        for idx in high:
            if ids[idx] is None:
                ids[idx] = self.next_id
                self.tracks[self.next_id] = boxes[idx], np.zeros(4), frame
                self.next_id += 1
        return ids
