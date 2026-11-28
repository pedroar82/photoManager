"""Content search with CLIP: photos and text are mapped into the same vector space,
so a query like "dog on the beach" can be matched against every photo. Runs on CPU, offline
after the one-time model download."""
import threading

import numpy as np

MODEL_NAME = "ViT-B-32"
PRETRAINED = "laion2b_s34b_b79k"
MODEL_ID = f"{MODEL_NAME}/{PRETRAINED}"

_lock = threading.Lock()
_model = None
_preprocess = None
_tokenizer = None


def load():
    global _model, _preprocess, _tokenizer
    with _lock:
        if _model is None:
            import torch
            import open_clip
            torch.set_num_threads(max(1, (torch.get_num_threads() or 4)))
            model, _, preprocess = open_clip.create_model_and_transforms(MODEL_NAME, pretrained=PRETRAINED)
            model.eval()
            _tokenizer = open_clip.get_tokenizer(MODEL_NAME)
            _preprocess = preprocess
            _model = model
    return _model


def embed_images(images) -> np.ndarray:
    import torch
    model = load()
    batch = torch.stack([_preprocess(im) for im in images])
    with torch.no_grad():
        feats = model.encode_image(batch)
    feats = feats / feats.norm(dim=-1, keepdim=True)
    return feats.cpu().numpy().astype(np.float16)


_text_cache: dict[str, np.ndarray] = {}


def embed_text(text: str) -> np.ndarray:
    if text in _text_cache:
        return _text_cache[text]
    import torch
    model = load()
    # Prompt ensembling gives noticeably better matches than the bare query
    prompts = [text, f"a photo of {text}", f"a picture of {text}"]
    with torch.no_grad():
        feats = model.encode_text(_tokenizer(prompts))
    feats = feats / feats.norm(dim=-1, keepdim=True)
    v = feats.mean(dim=0)
    v = (v / v.norm()).cpu().numpy().astype(np.float32)
    if len(_text_cache) > 500:
        _text_cache.clear()
    _text_cache[text] = v
    return v


class VectorIndex:
    """All photo embeddings in one in-memory matrix for fast search."""

    def __init__(self):
        self._lock = threading.Lock()
        self.ids = np.zeros(0, dtype=np.int64)
        self.mat = np.zeros((0, 512), dtype=np.float32)
        self.dirty = True

    def invalidate(self):
        self.dirty = True

    def _refresh(self):
        from . import db
        with db.ro() as con:
            rows = con.execute("SELECT photo_id, vec FROM embeddings WHERE model=?", (MODEL_ID,)).fetchall()
        if rows:
            self.ids = np.array([r[0] for r in rows], dtype=np.int64)
            self.mat = np.stack([np.frombuffer(r[1], dtype=np.float16) for r in rows]).astype(np.float32)
        else:
            self.ids = np.zeros(0, dtype=np.int64)
            self.mat = np.zeros((0, 512), dtype=np.float32)
        self.dirty = False

    def scores(self, text: str) -> dict[int, float]:
        with self._lock:
            if self.dirty:
                self._refresh()
            if not len(self.ids):
                return {}
            ids, mat = self.ids, self.mat
        q = embed_text(text)
        sims = mat @ q
        return dict(zip(ids.tolist(), sims.tolist()))

    def count(self) -> int:
        with self._lock:
            if self.dirty:
                self._refresh()
            return len(self.ids)


index = VectorIndex()


def select_relevant(scored: list[tuple[int, float]]) -> list[tuple[int, float]]:
    """Keep only results that look like real matches (CLIP scores are relative, so
    combine an absolute floor with distance from the best hit)."""
    if not scored:
        return []
    scored.sort(key=lambda x: -x[1])
    top = scored[0][1]
    # Calibrated on ViT-B-32: real matches score ~0.22-0.33, unrelated photos ~0.10-0.20
    floor = max(0.21, top - 0.07)
    return [s for s in scored if s[1] >= floor]
