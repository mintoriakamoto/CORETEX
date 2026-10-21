import numpy as np, torch, torch.nn as nn, json
from sklearn.model_selection import train_test_split
import fanin_core as C
rows = []
for seed in range(5):
    net, Xte, yte, Wh_raw, bh_raw, Wo_raw, bo_raw = C.train(seed)
    mask = net.h.mask.numpy()
    for S in [16, 64, 256, 1024, 4096]:
        Wh = np.round(Wh_raw * S).astype(np.int64); bh = np.round(bh_raw * S).astype(np.int64)
        Wo = np.round(Wo_raw * S).astype(np.int64); bo = np.round(bo_raw * S).astype(np.int64)
        ht = C.tables(Wh, bh, mask)
        hid_int = C.eval_tables(ht, Xte.astype(np.int64), 128)
        hid_float = ((Xte.astype(np.float64) @ Wh_raw.T + bh_raw) >= 0).astype(np.uint8)
        pred_int = (hid_int.astype(np.int64) @ Wo.T + bo).argmax(1)
        pred_float = (hid_float.astype(np.float64) @ Wo_raw.T + bo_raw).argmax(1)
        rows.append(dict(seed=seed, S=S, hidden_dis=float((hid_int != hid_float).mean()),
                         pred_dis=float((pred_int != pred_float).mean())))
        print(rows[-1], flush=True)
    # must-fail: threshold convention > 0 instead of >= 0 on the float side
    hid_gt = ((Xte.astype(np.float64) @ Wh_raw.T + bh_raw) > 0).astype(np.uint8)
    print("must-fail (>0 vs >=0) hidden disagreement:", float((hid_gt != hid_gt.copy()).mean()) if False else float(((Xte.astype(np.float64) @ Wh_raw.T + bh_raw) == 0).mean()))
json.dump(rows, open("scale_sweep.json", "w"), indent=1)
