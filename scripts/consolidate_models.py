#!/usr/bin/env python3
import json
import os
from pathlib import Path

def get_publisher_and_name_from_config(model_dir: Path) -> tuple[str, str] | None:
    """Try to read config.json to deduce HF repo ID or publisher."""
    config_path = model_dir / "config.json"
    if not config_path.exists():
        return None
    try:
        with open(config_path, "r") as f:
            data = json.load(f)
        # Check standard fields like _name_or_path
        name_or_path = data.get("_name_or_path", "")
        if name_or_path and "/" in name_or_path:
            parts = name_or_path.split("/")
            # Sometimes it is a local path, verify it has at least 2 parts
            if len(parts) >= 2:
                return parts[-2], parts[-1]
    except Exception:
        pass
    return None

def main():
    target_root = Path("/Users/localadmin/model_dir")
    hf_cache = Path("/Users/localadmin/.cache/huggingface/hub")
    omlx_models = Path("/Users/localadmin/.omlx/models")

    print(f"Creating consolidated model directory: {target_root}")
    target_root.mkdir(parents=True, exist_ok=True)

    consolidated_count = 0

    # 1. Consolidate from Hugging Face Cache
    if hf_cache.is_dir():
        print("\nScanning Hugging Face Hub Cache...")
        for repo_dir in sorted(hf_cache.iterdir()):
            if not repo_dir.name.startswith("models--") or not repo_dir.is_dir():
                continue
            
            # Name pattern: models--Publisher--ModelName
            parts = repo_dir.name.split("--")
            if len(parts) >= 3:
                publisher = parts[1]
                model_name = parts[2]
                
                # Find active snapshot via refs/main
                refs_main = repo_dir / "refs" / "main"
                if refs_main.exists():
                    try:
                        commit_hash = refs_main.read_text().strip()
                        snapshot = repo_dir / "snapshots" / commit_hash
                        if snapshot.is_dir() and (snapshot / "config.json").exists():
                            dest_dir = target_root / publisher
                            dest_dir.mkdir(parents=True, exist_ok=True)
                            dest_link = dest_dir / model_name
                            
                            if not dest_link.exists():
                                os.symlink(snapshot, dest_link)
                                print(f"  [HF] Linked: {publisher}/{model_name} -> {snapshot}")
                                consolidated_count += 1
                            else:
                                print(f"  [HF] Already exists: {publisher}/{model_name}")
                    except Exception as e:
                        print(f"  [HF] Error resolving snapshot for {repo_dir.name}: {e}")

    # 2. Consolidate from ~/.omlx/models
    if omlx_models.is_dir():
        print("\nScanning local oMLX models...")
        for entry in sorted(omlx_models.iterdir()):
            if entry.name.startswith(".") or not entry.is_dir():
                continue
            
            # Resolve symlinks to avoid duplicate links if we can
            real_entry = entry.resolve()

            # If it has config.json, it is a flat model directory
            if (entry / "config.json").exists():
                # Try to deduce publisher from config
                deduced = get_publisher_and_name_from_config(entry)
                if deduced:
                    publisher, model_name = deduced
                else:
                    publisher = "local"
                    model_name = entry.name
                
                dest_dir = target_root / publisher
                dest_dir.mkdir(parents=True, exist_ok=True)
                dest_link = dest_dir / model_name
                
                if not dest_link.exists():
                    os.symlink(real_entry, dest_link)
                    print(f"  [Local Flat] Linked: {publisher}/{model_name} -> {real_entry}")
                    consolidated_count += 1
                else:
                    print(f"  [Local Flat] Already exists: {publisher}/{model_name}")

            else:
                # This is likely a publisher directory containing subfolders with models
                publisher = entry.name
                for child in sorted(entry.iterdir()):
                    if child.name.startswith(".") or not child.is_dir():
                        continue
                    
                    real_child = child.resolve()
                    if (child / "config.json").exists():
                        dest_dir = target_root / publisher
                        dest_dir.mkdir(parents=True, exist_ok=True)
                        dest_link = dest_dir / child.name
                        
                        if not dest_link.exists():
                            os.symlink(real_child, dest_link)
                            print(f"  [Local Org] Linked: {publisher}/{child.name} -> {real_child}")
                            consolidated_count += 1
                        else:
                            print(f"  [Local Org] Already exists: {publisher}/{child.name}")

    print(f"\nConsolidation complete. Total new symlinks created: {consolidated_count}")

if __name__ == "__main__":
    main()
