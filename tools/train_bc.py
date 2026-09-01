"""BC training for Kaggriculture - 1706->35 action heads, pure NumPy inference.

Feature spec (1706 dims):
  - 10x10x14 farm grid (1400): tile type one-hot (empty/locked/plant 5 types/weed/coop/pasture/animal 3 types) + plant age/water/fert/yield
  - 10x10x2 future maturity (200): days until harvest / decay
  - 60 market (60): inventory and price per product (9*2 + 42 padding)
  - 46 agent dynamic (46): farmer pos, hands, money, day/hour, etc.

Action spec (35 heads):
  0-3: NORTH/SOUTH/EAST/WEST, 4:PASS, 5:PLANT WHEAT, 6:CARROT, 7:TOMATO, 8:STRAWBERRY, 9:MELON,
  10:WATER, 11:HARVEST, 12:FERTILIZE, 13:DIG, 14:BUILD_COOP, 15:BUILD_PASTURE,
  16:FEED, 17:CARE, 18:COLLECT, 19:PICKUP, 20:PLACE, 21:DROP,
  22-26: BUY_SEED (5), 27-29: BUY_ANIMAL (3), 30-31: BUY_PRODUCT (2), 32:HIRE, 33:BUY_LAND, 34:SELL (grouped)

This is a minimal viable BC for the competition - not SOTA, but fast and robust.
"""
import json
import glob
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import random
from pathlib import Path

import numpy as np

try:
    import torch
    import torch.nn as nn
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False
    print("torch not found, using numpy only")

DATA_DIR = Path("data")
CROP_LIST = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]
ANIMAL_LIST = ["GOOSE", "COW", "SHEEP"]
PRODUCT_LIST = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]

def tile_to_vec(tile, day):
    """14-dim per tile: [empty, locked, plant_wheat, carrot, tomato, strawberry, melon, weed, coop, pasture, goose, cow, sheep, age_norm]"""
    v = np.zeros(14, dtype=np.float32)
    if tile is None:
        v[0] = 1
    elif tile == "LOCKED":
        v[1] = 1
    elif isinstance(tile, dict):
        kind = tile.get("kind")
        if kind == "PLANT":
            crop = tile.get("crop")
            idx = {"WHEAT": 2, "CARROT": 3, "TOMATO": 4, "STRAWBERRY": 5, "MELON": 6}.get(crop, 2)
            v[idx] = 1
            age = day - tile.get("planted_day", day)
            v[13] = np.clip(age / 16.0, 0, 1)
        elif kind == "WEED":
            v[7] = 1
        elif kind in ("COOP", "PASTURE"):
            if "animal" in tile:
                animal = tile["animal"]
                aidx = {"GOOSE": 10, "COW": 11, "SHEEP": 12}.get(animal, 10)
                v[aidx] = 1
            else:
                v[8 if kind == "COOP" else 9] = 1
    return v

def obs_to_features(obs):
    """1706-dim feature vector."""
    day = obs.get("day", 0)
    hour = obs.get("hour", 0)
    player = obs.get("player", 0)
    farm = obs["farms"][player]
    tiles = farm["tiles"]
    market = obs["market"]
    private = obs["private"]

    feats = []

    # 10x10x14 farm grid
    for y in range(10):
        for x in range(10):
            feats.extend(tile_to_vec(tiles[y][x], day))
    # 10x10x2 future maturity (simplified: days until first yield / decay)
    for y in range(10):
        for x in range(10):
            t = tiles[y][x]
            if isinstance(t, dict) and t.get("kind") == "PLANT":
                age = day - t.get("planted_day", day)
                # days until first yield
                from kaggriculture_agent.constants import CROPS
                cd = CROPS.get(t.get("crop"), {"first_yield_day": 2})
                feats.append(np.clip((cd["first_yield_day"] - age) / 16.0, -1, 1))
                feats.append(1.0 if t.get("watered_today") else 0.0)
            else:
                feats.extend([0.0, 0.0])
    # 60 market: 9 inv (norm by 10000) + 9 price (norm by 250) + padding
    for prod in PRODUCT_LIST:
        feats.append(market["inventory"].get(prod, 10000) / 10000.0 - 1.0)
    for prod in PRODUCT_LIST:
        feats.append(market["prices"].get(prod, 100) / 250.0)
    # pad to 60 (already 18, need 42 more)
    feats.extend([0.0] * 42)
    # 46 agent dynamic
    feats.append(farm["farmer"][0] / 10.0)
    feats.append(farm["farmer"][1] / 10.0)
    feats.append(len(farm.get("hands", [])) / 10.0)
    feats.append(farm["money"] / 20000.0)
    feats.append(day / 30.0)
    feats.append(hour / 24.0)
    feats.append(private["shed"].get("WHEAT", 0) / 100.0)
    feats.append(private["shed"].get("FERTILIZER", 0) / 100.0)
    # pad to 46
    feats.extend([0.0] * (46 - 8))
    arr = np.array(feats, dtype=np.float32)
    assert arr.shape[0] == 1706, f"got {arr.shape[0]}"
    return arr

def action_to_label(action):
    """Map action dict to 0-34 label."""
    farmer = action.get("farmer", ["PASS"])
    op = farmer[0] if farmer else "PASS"
    mapping = {
        "NORTH": 0, "SOUTH": 1, "EAST": 2, "WEST": 3, "PASS": 4,
        "PLANT": {"WHEAT": 5, "CARROT": 6, "TOMATO": 7, "STRAWBERRY": 8, "MELON": 9},
        "WATER": 10, "HARVEST": 11, "FERTILIZE": 12, "DIG": 13,
        "BUILD_COOP": 14, "BUILD_PASTURE": 15, "FEED": 16, "CARE": 17, "COLLECT_FERTILIZER": 18,
        "PICKUP": 19, "PLACE": 20, "DROP": 21,
    }
    if op == "PLANT" and len(farmer) >= 2:
        return mapping["PLANT"].get(farmer[1], 4)
    if op in mapping and isinstance(mapping[op], int):
        return mapping[op]
    # market actions -> map to 22-34 based on first market order
    market = action.get("market", [])
    if market:
        mop = market[0][0] if isinstance(market[0], list) else market[0]
        market_map = {"BUY_SEED": 22, "BUY_ANIMAL": 27, "BUY_PRODUCT": 30, "HIRE": 32, "BUY_LAND": 33, "SELL": 34}
        return market_map.get(mop, 4)
    return 4

def load_replays(max_files=20, max_steps_per_file=720):
    """Load replays and return (features, labels)."""
    files = glob.glob(str(DATA_DIR / "*.json"))
    if not files:
        raise FileNotFoundError(f"no json in {DATA_DIR}")
    files = files[:max_files]
    print(f"loading {len(files)} files... first {files[0] if files else 'none'}")
    feats, labels = [], []
    for fi, f in enumerate(files):
        with open(f) as fp:
            data = json.load(fp)
        steps = data.get("steps", [])
        ok_before = len(feats)
        fails = []
        for step in steps[:max_steps_per_file]:
            for player_dict in step:
                obs = player_dict.get("observation")
                act = player_dict.get("action")
                if obs is None or act is None:
                    continue
                try:
                    feats.append(obs_to_features(obs))
                    labels.append(action_to_label(act))
                except Exception as e:
                    fails.append(str(e)[:100])
                    continue
        if fi < 3:
            print(f"  file {fi} {Path(f).name} steps {len(steps)} ok {len(feats)-ok_before} expected {len(steps[:max_steps_per_file])*2} fails {fails[:3]}")
    feats = np.stack(feats) if feats else np.zeros((0,1706))
    labels = np.array(labels, dtype=np.int64)
    print(f"loaded {feats.shape[0]} samples, label dist: {np.bincount(labels, minlength=35)[:10]}...")
    return feats, labels

class BCPolicy(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc1 = nn.Linear(1706, 256)
        self.fc2 = nn.Linear(256, 128)
        self.out = nn.Linear(128, 35)
    def forward(self, x):
        x = torch.relu(self.fc1(x))
        x = torch.relu(self.fc2(x))
        return self.out(x)

def train(max_files=20, epochs=5, batch=256):
    feats, labels = load_replays(max_files=max_files)
    if len(feats) == 0:
        print("no data")
        return
    # split 90/10
    n = len(feats)
    idx = np.random.permutation(n)
    split = int(n*0.9)
    train_idx, val_idx = idx[:split], idx[split:]
    train_feats, train_labels = feats[train_idx], labels[train_idx]
    val_feats, val_labels = feats[val_idx], labels[val_idx]

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"using {device}, train {len(train_feats)}, val {len(val_feats)}")
    model = BCPolicy().to(device)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    crit = nn.CrossEntropyLoss()

    train_feats_t = torch.from_numpy(train_feats).to(device)
    train_labels_t = torch.from_numpy(train_labels).to(device)
    val_feats_t = torch.from_numpy(val_feats).to(device)
    val_labels_t = torch.from_numpy(val_labels).to(device)

    for epoch in range(epochs):
        model.train()
        # mini-batch
        perm = torch.randperm(len(train_feats_t))
        total_loss = 0
        for i in range(0, len(train_feats_t), batch):
            batch_idx = perm[i:i+batch]
            xb = train_feats_t[batch_idx]
            yb = train_labels_t[batch_idx]
            opt.zero_grad()
            logits = model(xb)
            loss = crit(logits, yb)
            loss.backward()
            opt.step()
            total_loss += loss.item() * len(xb)
        # val
        model.eval()
        with torch.no_grad():
            val_logits = model(val_feats_t)
            val_loss = crit(val_logits, val_labels_t).item()
            val_acc = (val_logits.argmax(1) == val_labels_t).float().mean().item()
        print(f"epoch {epoch+1}/{epochs} train_loss {total_loss/len(train_feats):.3f} val_loss {val_loss:.3f} val_acc {val_acc:.3f}")

    # save numpy weights for fast inference
    state = model.state_dict()
    np.savez("data/model_weights.npz",
             w1=state["fc1.weight"].cpu().numpy().T, b1=state["fc1.bias"].cpu().numpy(),
             w2=state["fc2.weight"].cpu().numpy().T, b2=state["fc2.bias"].cpu().numpy(),
             w_out=state["out.weight"].cpu().numpy().T, b_out=state["out.bias"].cpu().numpy())
    print("saved data/model_weights.npz")
    # also save pytorch
    torch.save(model.state_dict(), "data/bc_policy.pt")
    print("saved data/bc_policy.pt")

if __name__ == "__main__":
    train(max_files=20, epochs=5)
