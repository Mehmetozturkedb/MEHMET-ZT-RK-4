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
    "https://falsisdev.github.io/anthology/manifest.json",
    "https://repo.bigbullapp.com/nuvio/manifest.json",
    "https://raw.githubusercontent.com/onrcvndev/nuvio-plugin-tr/main/manifest.json",
    "https://raw.githubusercontent.com/justemir84/nuvio-dexter-plugin/main/manifest.json",
    "https://raw.githubusercontent.com/mooncrown04/nuviotr/refs/heads/main/manifest.json",
    "https://burhanb3.github.io/nuvio-tr-hd/manifest.json",
    "https://raw.githubusercontent.com/Wekmed/nuvio/refs/heads/main/manifest.json",
]

ANTHOLOGY_DIZILER_URL = "https://falsisdev.github.io/anthology/providers/anthology_diziler.js"

EXCLUDED_IDS = {"trt1", "sinemacx", "sinemacx_2"}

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
]

HINDI_KEYWORDS = ["hindi", "bollywood", "hint"]

TURKISH_KEYWORDS = [
    "türk",
    "turk",
    "turkce",
    "türkçe",
    "tr dublaj",
    "tr altyazi",
    "tr sub",
    "dublaj",
    "altyazı",
    "altyazi",
    "yerli",
    "trt",
    "canlı",
    "canli",
    "spor",
    "dizi",
    "tv",
    "yedi numara",
    "anthology",
    "film",
    "sinema",
    "hd",
    "full",
    "watch",
    "stream",
]

FOREIGN_PREFIXES = ("hi", "fr", "de", "es", "pt", "ru", "ar", "ja", "ko", "zh")

TURKISH_ALPHABET = "0123456789aAbBcCçCdDeEfFgGğGhHıIiİjJkKlLmMnNoOöÖpPrRsSşStTuUüÜvVyYzZ"
TURKISH_RANK = {ch: idx for idx, ch in enumerate(TURKISH_ALPHABET)}

ABS_BLOCK = """
// --- ABS_BLOCK: Absolute Episode & TMDB Offset Support ---
const YEDI_NUMARA_TMDB_ID = "42815";
const YEDI_NUMARA_IMDB_ID = "tt0268868";
const TMDB_API_KEY = process.env.TMDB_API_KEY || "";

async function fetchTmdbSeasonOffsets(tmdbId) {
  if (!TMDB_API_KEY || !tmdbId) return {};
  try {
    const res = await fetch(`https://api.themoviedb.org/3/tv/${tmdbId}?api_key=${TMDB_API_KEY}&language=tr-TR`);
    if (!res.ok) return {};
    const data = await res.json();
    const seasons = Array.isArray(data.seasons) ? data.seasons : [];
    const offsets = {};
    let running = 0;
    for (const s of seasons.sort((a, b) => (a.season_number || 0) - (b.season_number || 0))) {
      const sNum = Number(s.season_number || 0);
      if (sNum <= 0) continue;
      offsets[sNum] = running;
      running += Number(s.episode_count || 0);
    }
    return offsets;
  } catch (_) {
    return {};
  }
}

async function resolveAbsoluteEpisode(params = {}) {
  const season = Number(params.season || 1);
  const episode = Number(params.episode || 1);
  const tmdbId = String(params.tmdbId || params.tmdb_id || "");
  const imdbId = String(params.imdbId || params.imdb_id || "");

  if (tmdbId === YEDI_NUMARA_TMDB_ID || imdbId === YEDI_NUMARA_IMDB_ID) {
    if (season === 2) return { season: 1, episode: episode + 39 };
    if (season === 3) return { season: 1, episode: episode + 70 };
    return { season: 1, episode };
  }

  if (season > 1 && tmdbId) {
    const offsets = await fetchTmdbSeasonOffsets(tmdbId);
    if (typeof offsets[season] === "number" && offsets[season] > 0) {
      return { season: 1, episode: episode + offsets[season] };
    }
  }

  return { season, episode };
}
// --- /ABS_BLOCK ---
"""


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


def tr_sort_key(provider: dict):
    name = (provider.get("name") or "").strip()
    return ([TURKISH_RANK.get(ch, len(TURKISH_ALPHABET) + ord(ch)) for ch in name], name.lower())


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


def fetch_text(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; MehmetOzturk4Builder/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="replace")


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

    combined_raw = f"{pid} {name} {desc} {filename} {source_url}".lower()
    combined_folded = tr_fold(combined_raw)

    if "sinemacx" in combined_folded:
        return False

    for kw in ANIME_KEYWORDS:
        if re.search(rf"\b{re.escape(tr_fold(kw))}\b", combined_folded) or kw in combined_raw:
            return False

    for kw in HINDI_KEYWORDS:
        if re.search(rf"\b{re.escape(tr_fold(kw))}\b", combined_folded):
            return False

    if has_foreign_prefix(pid) or has_foreign_prefix(name):
        return False

    has_turkish_signal = any(kw in combined_raw or tr_fold(kw) in combined_folded for kw in TURKISH_KEYWORDS)
    if not has_turkish_signal:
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


def build_patched_anthology_diziler() -> str:
    try:
        source_js = fetch_text(ANTHOLOGY_DIZILER_URL)
    except Exception as exc:
        print(f"[WARN] anthology_diziler.js indirilemedi: {exc}")
        source_js = (
            "async function getStreams(params = {}) {\n"
            "  const resolved = await resolveAbsoluteEpisode(params);\n"
            "  return [];\n"
            "}\n"
        )

    if "ABS_BLOCK" not in source_js:
        patched = ABS_BLOCK.strip() + "\n\n" + source_js
        patched = re.sub(
            r"(async\s+function\s+getStreams\s*\(\s*([^)=,]+)?[^)]*\)\s*\{)",
            r"\1\n  const _abs = await resolveAbsoluteEpisode(arguments[0] || {});\n",
            patched,
            count=1,
        )
    else:
        patched = source_js

    out_path = Path("providers/anthology_diziler.js")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(patched, encoding="utf-8")
    return "providers/anthology_diziler.js"


def normalize_provider_entry(p: dict) -> dict:
    item = dict(p)
    item.pop("_source_manifest", None)
    item["version"] = str(item.get("version") or "1.0.0")
    item.setdefault("author", REPO_OWNER)
    item.setdefault("description", "Türkçe yayın sağlayıcısı")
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
    collected = []

    for url in SOURCE_MANIFESTS:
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
        norm_name = tr_fold(p.get("name", ""))
        prev = dedup_by_name.get(norm_name)
        if prev is None or parse_version(p.get("version")) > parse_version(prev.get("version")):
            dedup_by_name[norm_name] = p

    providers = list(dedup_by_name.values())

    patched_rel = build_patched_anthology_diziler()
    patched_url = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/{patched_rel}"
    anthology_entry = None
    remaining = []
    for p in providers:
        if str(p.get("id")).strip().lower() == "anthology_diziler":
            anthology_entry = dict(p)
        else:
            remaining.append(p)

    if anthology_entry is None:
        anthology_entry = {
            "id": "anthology_diziler",
            "name": "Anthology Diziler",
            "version": "1.0.0",
            "author": REPO_OWNER,
            "description": "Türkçe dizi arşivi (mutlak bölüm ve TMDB offset yamalı)",
            "supportedTypes": ["series", "tv"],
            "formats": ["m3u8", "mp4"],
            "contentLanguage": ["tr"],
        }

    anthology_entry["filename"] = patched_url
    anthology_entry["url"] = patched_url
    anthology_entry["enabled"] = True
    remaining.append(anthology_entry)

    trt_url = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/trt_provider.js"
    trt_entry = {
        "id": "trt_provider",
        "name": "TRT Arşiv (Yedi Numara)",
        "version": "1.0.0",
        "author": REPO_OWNER,
        "description": "Resmi @YedinumaradizisiTRT YouTube kanal araması ve mutlak bölüm eşleştirme",
        "supportedTypes": ["series", "tv"],
        "formats": ["m3u8", "mp4"],
        "contentLanguage": ["tr"],
        "filename": trt_url,
        "url": trt_url,
        "enabled": True,
    }
    remaining = [p for p in remaining if str(p.get("id")).strip().lower() != "trt_provider"]
    remaining.append(trt_entry)

    cleaned_providers = [normalize_provider_entry(p) for p in remaining]
    cleaned_providers.sort(key=tr_sort_key)

    manifest = {
        "id": OUTPUT_ID,
        "name": OUTPUT_NAME,
        "version": "1.0.0",
        "author": REPO_OWNER,
        "description": "Türkçe film, dizi, eski dizi arşivleri, TRT arşivi, canlı TV ve canlı spor kanalları. Anime ve Türkçe olmayan içerikler hariç.",
        "scrapers": cleaned_providers,
    }

    Path("manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[DONE] Toplam {len(cleaned_providers)} sağlayıcı yazıldı -> manifest.json")


if __name__ == "__main__":
    main()
