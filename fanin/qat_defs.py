# Copyright (c) 2026 Jonathan Cook. QAT fan-in network per PREREG_qat.md.
import json, numpy as np, torch, torch.nn as nn
from fanin_core import X, B, y, K, sparse_mask, FanIn, neuron_tables, eval_tables
from sklearn.model_selection import train_test_split

from sklearn.neural_network import MLPClassifier
S = 64
class QATLayer(FanIn):
    def forward(self, x):
        W = self.W * self.mask
        Wq = W + ((torch.round(W * S) / S) - W).detach()     # straight-through: forward uses integer-rounded weights
        bq = self.b + ((torch.round(self.b * S) / S) - self.b).detach()
        return x @ Wq.T + bq
class QATNet(nn.Module):
    def __init__(self, rng):
        super().__init__()
        self.h = QATLayer(sparse_mask(128, 64, rng), 128); self.o = QATLayer(sparse_mask(10, 128, rng), 10)
    def forward(self, x):
        z = self.h(x)
        hard = (z >= 0).float()
        soft = torch.sigmoid(8 * z)
        hv = soft + (hard - soft).detach()                    # straight-through hard threshold
        return self.o(hv)
