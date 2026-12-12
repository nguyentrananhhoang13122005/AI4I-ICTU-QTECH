import os
os.environ["HF_HUB_DISABLE_XET"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["PYTHONUNBUFFERED"] = "1"

from huggingface_hub import snapshot_download

CACHE_DIR = r"c:\Users\ADMIN\Desktop\hackathon\models_cache"
os.makedirs(CACHE_DIR, exist_ok=True)

MODELS = [
    ("AITeamVN/Vietnamese_Embedding", os.path.join(CACHE_DIR, "Vietnamese_Embedding")),
    ("AITeamVN/Vietnamese_Reranker", os.path.join(CACHE_DIR, "Vietnamese_Reranker")),
]

for repo_id, local_dir in MODELS:
    print(f"\n=== Downloading {repo_id} -> {local_dir} ===", flush=True)
    snapshot_download(
        repo_id=repo_id,
        local_dir=local_dir,
        max_workers=4,
    )
    print(f"[DONE] {repo_id}", flush=True)

print("\nALL MODELS READY FOR 100% OFFLINE USE!", flush=True)
