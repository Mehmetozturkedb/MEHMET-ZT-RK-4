import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

OUTPUT_NAME = "MEHMET ÖZTÜRK 4"
OUTPUT_ID = "mehmet_ozturk_4"
REPO_SLUG = os.environ.get("GITHUB_REPOSITORY", "Mehmetozturkedb/MEHMET-ZT-RK-4")
REPO_OWNER, REPO_NAME = (REPO_SLUG.split("/", 1) + ["MEHMET-ZT-RK-4"])[:2]

SOURCE_MANIFESTS = [
    # Anthology
    "https://falsisdev.github.io/anthology/manifest.json",
    "https://raw.githubusercontent.com/falsisdev/anthology/main/manifest.json",
    # Manitux Nuvio Plugin
    "https://raw.githubusercontent.com/manitux-app/nuvio-plugins/refs/heads/main/manifest.json",
    # BigBullApp
    "https://repo.bigbullapp.com/nuvio/manifest.json",
    # Cvnflix Türkçe
    "https://raw.githubusercontent.com/onrcvndev/nuvio-plugin-tr/main/manifest.json",
    # Justelemir
    "https://raw.githubusercontent.com/justemir84/nuvio-dexter-plugin/main/manifest.json",
    # Moon Crown
    "https://raw.githubusercontent.com/mooncrown04/nuviotr/refs/heads/main/manifest.json",
    # Nuvio TR HD
    "https://burhanb3.github.io/nuvio-tr-hd/manifest.json",
    # Wekmed
    "https://raw.githubusercontent.com/Wekmed/nuvio/refs/heads/main/manifest.json",
    # Turkish Nuvio
    "https://raw.githubusercontent.com/fmustafayaman/turkish-nuvio/main/manifest.json",
    # V1R Eklentileri
    "https://raw.githubusercontent.com/v1rtech/v1rtvbox/master/Nuvio/addons/manifest.json",
]

TURKISH_ALPHABET = "0123456789aAbBcCçCdDeEfFgGğGhHıIiİjJkKlLmMnNoOöÖpPrRsSşStTuUüÜvVyYzZ"
TURKISH_RANK = {ch: idx for idx, ch in enumerate(TURKISH_ALPHABET)}


def parse_version(version_val) -> tuple:
    if version_val is None:
        return (0,)
    parts = re.findall(r"\d+", str(version_val))
    return tuple(int(p) for p in parts) if parts else (0,)


def tr_sort_key(provider: dict):
    raw_name = str(provider.get("name") or "").strip()
    cleaned = re.sub(r"^[^0-9A-Za-zÇĞİÖŞÜçğıöşü]+", "", raw_name) or raw_name
    ranks = [TURKISH_RANK.get(ch, len(TURKISH_ALPHABET) + ord(ch)) for ch in cleaned]
    return (ranks, cleaned, str(provider.get("id") or ""))


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; MehmetOzturk4Builder/5.0)",
            "Accept": "application/json,text/plain,*/*",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def extract_providers(manifest_obj) -> list:
    if isinstance(manifest_obj, list):
        return [item for item in manifest_obj if isinstance(item, dict)]
    if isinstance(manifest_obj, dict):
        for key in ("scrapers", "providers", "addons", "plugins", "sources"):
            val = manifest_obj.get(key)
            if isinstance(val, list):
                return [item for item in val if isinstance(item, dict)]
    return []


def name_has_blocked_word(provider: dict) -> bool:
    name = str(provider.get("name") or "").strip().lower()
    return ("anime" in name) or ("asya" in name)


def normalize_provider_entry(provider: dict) -> dict:
    item = dict(provider)
    item.pop("_source_manifest", None)
    item["name"] = str(item.get("name") or "").strip()
    item["version"] = str(item.get("version") or "1.0.0")
    item.setdefault("author", REPO_OWNER)
    item["enabled"] = True

    raw_fn = str(item.get("filename") or item.get("url") or "").strip()
    if raw_fn and not raw_fn.startswith("http"):
        raw_fn = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/{raw_fn.lstrip('/')}"
    if raw_fn:
        item["filename"] = raw_fn
        item["url"] = raw_fn
    return item


def main():
    unique_sources = list(dict.fromkeys(u.strip() for u in SOURCE_MANIFESTS if u.strip()))
    collected = []

    for url in unique_sources:
        try:
            data = fetch_json(url)
            items = extract_providers(data)
            print(f"[OK] {url} -> {len(items)} kayıt")
            for item in items:
                copy = dict(item)
                copy["_source_manifest"] = url
                collected.append(copy)
        except Exception as exc:
            print(f"[WARN] Kaynak atlandı ({url}): {exc}")

    # 1) İsimlerinde "anime" veya "asya" geçenleri ele
    filtered = [p for p in collected if not name_has_blocked_word(p)]

    # 2) Büyük/küçük harfe duyarlı aynı isimde tekilleştirme (en güncel sürüm)
    dedup_by_exact_name = {}
    for p in filtered:
        name = str(p.get("name") or "").strip()
        if not name:
            continue
        prev = dedup_by_exact_name.get(name)
        if prev is None or parse_version(p.get("version")) > parse_version(prev.get("version")):
            dedup_by_exact_name[name] = p

    cleaned_providers = [normalize_provider_entry(p) for p in dedup_by_exact_name.values()]

    # 3) Alfabetik sıralama
    cleaned_providers.sort(key=tr_sort_key)

    manifest = {
        "id": OUTPUT_ID,
        "name": OUTPUT_NAME,
        "version": "1.0.0",
        "author": REPO_OWNER,
        "description": "Büyük/küçük harf duyarlı tekilleştirilmiş (en güncel sürüm), isminde anime/asya geçenler elenmiş ve alfabetik sıralı sağlayıcı listesi.",
        "scrapers": cleaned_providers,
    }

    Path("manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[DONE] Toplam {len(cleaned_providers)} sağlayıcı yazıldı -> manifest.json")


if __name__ == "__main__":
    main()
