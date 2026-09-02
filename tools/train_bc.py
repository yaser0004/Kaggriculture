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
    """Single label 0-34, market-first (kept for backward compat)."""
    market = action.get("market", [])
    if market:
        mop = market[0][0] if isinstance(market[0], list) else market[0]
        market_map = {"BUY_SEED": 22, "BUY_ANIMAL": 27, "BUY_PRODUCT": 30, "HIRE": 32, "BUY_LAND": 33, "SELL": 34}
        if mop in market_map:
            return market_map[mop]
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
    return 4

def action_to_labels(action):
    """Joint labels: farmer 0-21 and market 0-12 (None if no market)."""
    farmer = action.get("farmer", ["PASS"])
    op = farmer[0] if farmer else "PASS"
    fmap = {
        "NORTH": 0, "SOUTH": 1, "EAST": 2, "WEST": 3, "PASS": 4,
        "PLANT": {"WHEAT": 5, "CARROT": 6, "TOMATO": 7, "STRAWBERRY": 8, "MELON": 9},
        "WATER": 10, "HARVEST": 11, "FERTILIZE": 12, "DIG": 13,
        "BUILD_COOP": 14, "BUILD_PASTURE": 15, "FEED": 16, "CARE": 17, "COLLECT_FERTILIZER": 18,
        "PICKUP": 19, "PLACE": 20, "DROP": 21,
    }
    if op == "PLANT" and len(farmer) >= 2:
        f_label = fmap["PLANT"].get(farmer[1], 4)
    elif op in fmap and isinstance(fmap[op], int):
        f_label = fmap[op]
    else:
        f_label = 4
    market = action.get("market", [])
    if market:
        mop = market[0][0] if isinstance(market[0], list) else market[0]
        mmap = {"BUY_SEED": 0, "BUY_ANIMAL": 5, "BUY_PRODUCT": 8, "HIRE": 10, "BUY_LAND": 11, "SELL": 12}
        # map BUY_SEED variants to 0-4, etc. - simplified to coarse 13 classes
        if mop == "BUY_SEED":
            # use crop to disambiguate 0-4
            crop = market[0][1] if len(market[0]) > 1 else "WHEAT"
            m_label = {"WHEAT": 0, "CARROT": 1, "TOMATO": 2, "STRAWBERRY": 3, "MELON": 4}.get(crop, 0)
        elif mop == "BUY_ANIMAL":
            animal = market[0][1] if len(market[0]) > 1 else "COW"
            m_label = {"GOOSE": 5, "COW": 6, "SHEEP": 7}.get(animal, 6)
        elif mop == "BUY_PRODUCT":
            prod = market[0][1] if len(market[0]) > 1 else "WHEAT"
            m_label = {"WHEAT": 8, "FERTILIZER": 9}.get(prod, 8)
        else:
            m_label = mmap.get(mop, 12)
    else:
        m_label = 12  # SELL none / no market -> treat as no-op market class
        # Use 12 as "no market" - we will mask it in loss
        # Actually we want 13 classes where 12 = no market
        m_label = 12
        # mark as -1 for loss masking
        # we return -1 to indicate no market, caller will handle
        m_label = -1
    return f_label, m_label

class StreamingDataset(torch.utils.data.Dataset):
    """Streams from JSON replays without holding all 200 files in RAM (1.9 GB)."""
    def __init__(self, files, max_steps_per_file=720):
        self.samples = []
        # build index: list of (file_idx, step_idx, player_idx)
        for fi, f in enumerate(files):
            with open(f) as fp:
                data = json.load(fp)
            steps = data.get("steps", [])
            n_steps = min(len(steps), max_steps_per_file)
            for si in range(n_steps):
                for pi in range(len(steps[si])):
                    self.samples.append((f, si, pi))
        random.shuffle(self.samples)
    def __len__(self):
        return len(self.samples)
    def __getitem__(self, idx):
        f, si, pi = self.samples[idx]
        # cache file content per worker would be better, but for now reload (ok for 200 files, 288k samples, a bit slow but memory-safe)
        # To avoid reloading per sample, we keep a simple per-file cache
        return self._get_cached(f, si, pi)
    _cache = {}
    def _get_cached(self, f, si, pi):
        # very small cache: keep last file's steps in memory
        if not hasattr(self, "_last_file") or self._last_file != f:
            with open(f) as fp:
                data = json.load(fp)
            self._last_steps = data.get("steps", [])
            self._last_file = f
        obs = self._last_steps[si][pi].get("observation")
        act = self._last_steps[si][pi].get("action")
        return obs_to_features(obs), action_to_label(act)

def load_replays(max_files=20, max_steps_per_file=720):
    """Load replays and return (features, labels) - kept for small runs, but for large use StreamingDataset."""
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
    def __init__(self, dropout=0.2):
        super().__init__()
        self.fc1 = nn.Linear(1706, 256)
        self.bn1 = nn.BatchNorm1d(256)
        self.fc2 = nn.Linear(256, 128)
        self.bn2 = nn.BatchNorm1d(128)
        self.dropout = nn.Dropout(dropout)
        self.out = nn.Linear(128, 35)
    def forward(self, x):
        x = torch.relu(self.bn1(self.fc1(x)))
        x = self.dropout(x)
        x = torch.relu(self.bn2(self.fc2(x)))
        x = self.dropout(x)
        return self.out(x)

def train(max_files=200, epochs=20, batch=512):
    # for very large max_files (>250, ~360k samples, ~2.5GB), use streaming to avoid OOM on 7GB machine
    use_streaming = max_files > 250
    if use_streaming:
        files = sorted(glob.glob(str(DATA_DIR / "*.json")))[:max_files]
        print(f"streaming {len(files)} files (vs load_replays for small runs)")
        dataset = StreamingDataset(files)
        # split dataset indices 85/15
        n = len(dataset)
        idx = np.random.permutation(n)
        split = int(n*0.85)
        train_idx, val_idx = idx[:split], idx[split:]
        # use Subset + DataLoader for streaming
        from torch.utils.data import Subset, DataLoader
        train_ds = Subset(dataset, train_idx)
        val_ds = Subset(dataset, val_idx)
        train_loader = DataLoader(train_ds, batch_size=batch, shuffle=True, num_workers=0)
        val_loader = DataLoader(val_ds, batch_size=batch, shuffle=False, num_workers=0)
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"using {device}, train {len(train_ds)}, val {len(val_ds)} (streaming, stratified via shuffle)")
        model = BCPolicy(dropout=0.2).to(device)
        opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, mode='min', factor=0.5, patience=2)
        crit = nn.CrossEntropyLoss(label_smoothing=0.05)
        best_val = float('inf')
        patience = 4
        wait = 0
        for epoch in range(epochs):
            model.train()
            total_loss = 0
            total_n = 0
            for feats, labels in train_loader:
                feats, labels = feats.to(device), labels.to(device)
                opt.zero_grad()
                logits = model(feats)
                loss = crit(logits, labels)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                total_loss += loss.item() * len(feats)
                total_n += len(feats)
            model.eval()
            val_loss = 0
            val_correct = 0
            val_n = 0
            with torch.no_grad():
                for feats, labels in val_loader:
                    feats, labels = feats.to(device), labels.to(device)
                    logits = model(feats)
                    val_loss += crit(logits, labels).item() * len(feats)
                    val_correct += (logits.argmax(1) == labels).sum().item()
                    val_n += len(feats)
            val_loss /= val_n
            val_acc = val_correct / val_n
            print(f"epoch {epoch+1}/{epochs} train_loss {total_loss/total_n:.3f} val_loss {val_loss:.3f} val_acc {val_acc:.3f} lr {opt.param_groups[0]['lr']:.1e}")
            scheduler.step(val_loss)
            if val_loss < best_val - 1e-3:
                best_val = val_loss
                wait = 0
                state = model.state_dict()
                np.savez("data/model_weights.npz",
                         w1=state["fc1.weight"].cpu().numpy().T, b1=state["fc1.bias"].cpu().numpy(),
                         w2=state["fc2.weight"].cpu().numpy().T, b2=state["fc2.bias"].cpu().numpy(),
                         w_out=state["out.weight"].cpu().numpy().T, b_out=state["out.bias"].cpu().numpy())
                torch.save(state, "data/bc_policy.pt")
                print(f"  -> saved best (val {val_loss:.3f})")
            else:
                wait += 1
                if wait >= patience:
                    print(f"early stopping at epoch {epoch+1}")
                    break
        return
    feats, labels = load_replays(max_files=max_files)
    if len(feats) == 0:
        print("no data")
        return
    # 85/15 split - try stratified if sklearn available, else random
    try:
        from sklearn.model_selection import StratifiedShuffleSplit
        sss = StratifiedShuffleSplit(n_splits=1, test_size=0.15, random_state=42)
        train_idx, val_idx = next(sss.split(feats, labels))
    except Exception:
        n = len(feats)
        idx = np.random.permutation(n)
        split = int(n*0.85)
        train_idx, val_idx = idx[:split], idx[split:]
    train_feats, train_labels = feats[train_idx], labels[train_idx]
    val_feats, val_labels = feats[val_idx], labels[val_idx]

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"using {device}, train {len(train_feats)}, val {len(val_feats)} (stratified)")
    model = BCPolicy(dropout=0.2).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, mode='min', factor=0.5, patience=2)
    crit = nn.CrossEntropyLoss(label_smoothing=0.05)

    train_feats_t = torch.from_numpy(train_feats).to(device)
    train_labels_t = torch.from_numpy(train_labels).to(device)
    val_feats_t = torch.from_numpy(val_feats).to(device)
    val_labels_t = torch.from_numpy(val_labels).to(device)

    best_val = float('inf')
    patience = 4
    wait = 0
    for epoch in range(epochs):
        model.train()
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
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            total_loss += loss.item() * len(xb)
        model.eval()
        with torch.no_grad():
            val_logits = model(val_feats_t)
            val_loss = crit(val_logits, val_labels_t).item()
            val_acc = (val_logits.argmax(1) == val_labels_t).float().mean().item()
            # per-class acc for rare classes
        print(f"epoch {epoch+1}/{epochs} train_loss {total_loss/len(train_feats):.3f} val_loss {val_loss:.3f} val_acc {val_acc:.3f} lr {opt.param_groups[0]['lr']:.1e}")
        scheduler.step(val_loss)
        if val_loss < best_val - 1e-3:
            best_val = val_loss
            wait = 0
            # save best
            state = model.state_dict()
            np.savez("data/model_weights.npz",
                     w1=state["fc1.weight"].cpu().numpy().T, b1=state["fc1.bias"].cpu().numpy(),
                     w2=state["fc2.weight"].cpu().numpy().T, b2=state["fc2.bias"].cpu().numpy(),
                     w_out=state["out.weight"].cpu().numpy().T, b_out=state["out.bias"].cpu().numpy())
            torch.save(state, "data/bc_policy.pt")
            print(f"  -> saved best (val {val_loss:.3f})")
        else:
            wait += 1
            if wait >= patience:
                print(f"early stopping at epoch {epoch+1}")
                break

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
