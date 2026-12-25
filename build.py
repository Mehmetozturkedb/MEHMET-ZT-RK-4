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
    "https://repo.bigbullapp.com/nuvio/manifest.json",
    "https://raw.githubusercontent.com/falsisdev/anthology/main/manifest.json",
    "https://raw.githubusercontent.com/onrcvndev/nuvio-plugin-tr/main/manifest.json",
    "https://raw.githubusercontent.com/justemir84/nuvio-dexter-plugin/main/manifest.json",
    "https://raw.githubusercontent.com/mooncrown04/nuviotr/refs/heads/main/manifest.json",
    "https://burhanb3.github.io/nuvio-tr-hd/manifest.json",
    "https://raw.githubusercontent.com/Wekmed/nuvio/refs/heads/main/manifest.json",
    "https://raw.githubusercontent.com/fmustafayaman/turkish-nuvio/main/manifest.json",
    "https://raw.githubusercontent.com/manitux-app/nuvio-plugins/refs/heads/main/manifest.json",
    "https://raw.githubusercontent.com/ptmy53/nuvio-plugins/main/manifest.json",
    "https://izlelan.com/manifest.json",
]

EXCLUDED_IDS = {"trt1", "sinemacx", "sinemacx_2", "trt_provider"}
PRIORITY_ALLOW_KEYS = {"tabii", "ddizi"}

EXACT_NAME_OVERRIDES = {
    "ddizi": "Ddizi",
}

ANIME_KEYWORDS = [
    "anime",
    "manga",
    "tranime",
    "animecix",
    "animepahe",
    "animekai",
    "anisalt",
    "cizgi",
    "cizgimax",
    "cizgifilm",
    "animasyon",
    "hentai",
]

ASIA_KEYWORDS = [
    "asya",
    "asyadizi",
    "asian",
    "asia",
    "kore",
    "korea",
    "korean",
    "kdrama",
    "k drama",
    "japon",
    "japan",
    "japanese",
    "jdrama",
    "cdrama",
    "c drama",
    "dorama",
    "cin dizi",
    "tayland",
    "thai",
    "taiwan",
    "bollywood",
    "hindi",
    "hint",
]

DUB_KEYWORDS = [
    "dublaj",
    "tr dub",
    "trdub",
    "turkce dublaj",
    "yerli",
    "tabii",
    "trt",
    "ddizi",
    "canli tv",
    "canli spor",
    "ulusal ag",
]

SUB_ONLY_KEYWORDS = [
    "sadece altyazi",
    "yalnizca altyazi",
    "altyazi destekli",
    "ingilizce film",
    "ingilizce dizi",
    "english",
    "eng sub",
    "sub only",
]

FOREIGN_PREFIXES = ("hi", "fr", "de", "es", "pt", "ru", "ar", "ja", "ko", "zh")

TURKISH_ALPHABET = "0123456789aAbBcCçCdDeEfFgGğGhHıIiİjJkKlLmMnNoOöÖpPrRsSşStTuUüÜvVyYzZ"
TURKISH_RANK = {ch: idx for idx, ch in enumerate(TURKISH_ALPHABET)}


def tr_fold(text: str) -> str:
    text = (text or "").lower().strip()
    replacements = {
        "ç": "c",
        "ğ": "g",
        "ı": "i",
        "i̇": "i",
        "ö": "o",
        "ş": "s",
        "ü": "u",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_provider_key(name: str) -> str:
    folded = tr_fold(name)
    folded = re.sub(r"\b(v\d+(\.\d+)*|tr|turkce|hd|tv|film|dizi)\b", " ", folded)
    folded = re.sub(r"\s+", " ", folded).strip()
    return folded or tr_fold(name)


def tr_sort_key(provider: dict):
    raw_name = str(provider.get("name") or "").strip()
    cleaned = re.sub(r"^[^0-9A-Za-zÇĞİÖŞÜçğıöşü]+", "", raw_name) or raw_name
    ranks = [TURKISH_RANK.get(ch, len(TURKISH_ALPHABET) + ord(ch)) for ch in cleaned]
    return (ranks, cleaned.casefold(), str(provider.get("id") or "").casefold())


def parse_version(version_val) -> tuple:
    if version_val is None:
        return (0,)
    parts = re.findall(r"\d+", str(version_val))
    return tuple(int(p) for p in parts) if parts else (0,)


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; MehmetOzturk4Builder/1.0)",
            "Accept": "application/json,text/plain,*/*",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def has_foreign_prefix(text: str) -> bool:
    cleaned = text.strip().lower()
    for prefix in FOREIGN_PREFIXES:
        if re.match(rf"^{re.escape(prefix)}[\s_\-:/|(\[]", cleaned):
            return True
    return False


def is_allowed_provider(provider: dict, source_url: str = "") -> bool:
    pid = str(provider.get("id") or "").strip().lower()
    name = str(provider.get("name") or "").strip()
    desc = str(provider.get("description") or "")
    filename = str(provider.get("filename") or provider.get("url") or "")

    if not pid or not name:
        return False

    if pid in EXCLUDED_IDS:
        return False

    combined_raw = f"{pid} {name} {desc}".lower()
    combined_folded = tr_fold(combined_raw)
    full_folded = tr_fold(f"{combined_raw} {filename} {source_url}")

    if any(k == pid or re.search(rf"\b{re.escape(k)}\b", combined_folded) for k in PRIORITY_ALLOW_KEYS):
        return True

    if "sinemacx" in full_folded:
        return False

    for kw in ANIME_KEYWORDS:
        if re.search(rf"\b{re.escape(tr_fold(kw))}\b", combined_folded) or kw in combined_raw:
            return False

    for kw in ASIA_KEYWORDS:
        if re.search(rf"\b{re.escape(tr_fold(kw))}\b", combined_folded) or kw in combined_raw:
            return False

    if has_foreign_prefix(pid) or has_foreign_prefix(name):
        return False

    has_dub_signal = any(tr_fold(kw) in combined_folded for kw in DUB_KEYWORDS)
    is_sub_only = any(tr_fold(kw) in combined_folded for kw in SUB_ONLY_KEYWORDS)

    if is_sub_only and not has_dub_signal:
        return False

    if not has_dub_signal:
        return False

    return True


def extract_providers(manifest_obj) -> list:
    if isinstance(manifest_obj, list):
        return [item for item in manifest_obj if isinstance(item, dict)]
    if isinstance(manifest_obj, dict):
        for key in ("scrapers", "providers", "addons", "plugins", "sources"):
            val = manifest_obj.get(key)
            if isinstance(val, list):
                return [item for item in val if isinstance(item, dict)]
    return []


def normalize_provider_entry(p: dict) -> dict:
    item = dict(p)
    item.pop("_source_manifest", None)
    pid_lower = str(item.get("id") or "").strip().lower()
    name_lower = str(item.get("name") or "").strip().lower()

    if pid_lower in EXACT_NAME_OVERRIDES:
        item["name"] = EXACT_NAME_OVERRIDES[pid_lower]
    elif name_lower in EXACT_NAME_OVERRIDES:
        item["name"] = EXACT_NAME_OVERRIDES[name_lower]

    item["version"] = str(item.get("version") or "1.0.0")
    item.setdefault("author", REPO_OWNER)
    item.setdefault("description", "Türkçe dublaj film/dizi sağlayıcısı")
    item["enabled"] = True
    item.setdefault("supportedTypes", ["movie", "series", "tv"])
    item.setdefault("formats", ["m3u8", "mp4"])
    item.setdefault("contentLanguage", ["tr"])

    raw_fn = str(item.get("filename") or item.get("url") or "").strip()
    if raw_fn and not raw_fn.startswith("http"):
        raw_fn = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/{raw_fn.lstrip('/')}"
    if raw_fn:
        item["filename"] = raw_fn
        item["url"] = raw_fn
    return item


def main():
    unique_sources = []
    seen_urls = set()
    for url in SOURCE_MANIFESTS:
        cleaned = url.strip()
        if cleaned and cleaned not in seen_urls:
            seen_urls.add(cleaned)
            unique_sources.append(cleaned)

    collected = []
    for url in unique_sources:
        try:
            data = fetch_json(url)
            items = extract_providers(data)
            print(f"[OK] {url} -> {len(items)} kayıt")
            for item in items:
                item_copy = dict(item)
                item_copy["_source_manifest"] = url
                collected.append(item_copy)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, Exception) as exc:
            print(f"[WARN] Kaynak atlandı ({url}): {exc}")

    filtered = [p for p in collected if is_allowed_provider(p, p.get("_source_manifest", ""))]

    dedup_by_id = {}
    for p in filtered:
        pid = str(p.get("id")).strip().lower()
        prev = dedup_by_id.get(pid)
        if prev is None or parse_version(p.get("version")) > parse_version(prev.get("version")):
            dedup_by_id[pid] = p

    dedup_by_name = {}
    for p in dedup_by_id.values():
        norm_name = normalize_provider_key(p.get("name", ""))
        prev = dedup_by_name.get(norm_name)
        if prev is None or parse_version(p.get("version")) > parse_version(prev.get("version")):
            dedup_by_name[norm_name] = p

    cleaned_providers = [normalize_provider_entry(p) for p in dedup_by_name.values()]
    cleaned_providers.sort(key=tr_sort_key)

    priority_found = [
        p["name"]
        for p in cleaned_providers
        if any(
            k in tr_fold(f"{p.get('id', '')} {p.get('name', '')} {p.get('description', '')}")
            for k in PRIORITY_ALLOW_KEYS
        )
    ]
    print(f"[INFO] Öncelikli eşleşen sağlayıcılar: {priority_found if priority_found else 'Yok'}")

    manifest = {
        "id": OUTPUT_ID,
        "name": OUTPUT_NAME,
        "version": "1.0.0",
        "author": REPO_OWNER,
        "description": "Türkçe dublaj film, dizi, canlı TV ve spor sağlayıcıları. Anime, Asya ve sadece altyazılı/İngilizce içerikler hariç; Ddizi dahil, alfabetik ve tekilleştirilmiş.",
        "scrapers": cleaned_providers,
    }

    Path("manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[DONE] Toplam {len(cleaned_providers)} benzersiz sağlayıcı alfabetik sırayla yazıldı -> manifest.json")


if __name__ == "__main__":
    main()
