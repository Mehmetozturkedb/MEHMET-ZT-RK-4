const TRT_CHANNEL_HANDLE = "@YedinumaradizisiTRT";
const YEDI_NUMARA_TMDB_ID = "42815";
const YEDI_NUMARA_IMDB_ID = "tt0268868";
const MIN_DURATION_SECONDS = 900;

function normalizeTr(str) {
  return String(str || "")
    .toLowerCase()
    .replace(/ı/g, "i")
    .replace(/İ/g, "i")
    .replace(/ğ/g, "g")
    .replace(/ü/g, "u")
    .replace(/ş/g, "s")
    .replace(/ö/g, "o")
    .replace(/ç/g, "c")
    .replace(/\s+/g, " ")
    .trim();
}

function parseIsoDurationToSeconds(iso) {
  if (!iso || typeof iso !== "string") return 0;
  const match = iso.match(/PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?/i);
  if (!match) return 0;
  const h = parseInt(match[1] || "0", 10);
  const m = parseInt(match[2] || "0", 10);
  const s = parseInt(match[3] || "0", 10);
  return h * 3600 + m * 60 + s;
}

async function fetchTmdbTotalOffset(tmdbId, season, apiKey) {
  if (!apiKey || !tmdbId || season <= 1) return 0;
  try {
    const url = `https://api.themoviedb.org/3/tv/${encodeURIComponent(tmdbId)}?api_key=${encodeURIComponent(apiKey)}&language=tr-TR`;
    const res = await fetch(url);
    if (!res.ok) return 0;
    const data = await res.json();
    const seasons = Array.isArray(data.seasons) ? data.seasons : [];
    let offset = 0;
    for (const s of seasons) {
      const sNum = Number(s.season_number || 0);
      if (sNum > 0 && sNum < season) {
        offset += Number(s.episode_count || 0);
      }
    }
    return offset;
  } catch (_) {
    return 0;
  }
}

async function computeAbsoluteEpisode(params = {}) {
  const season = Number(params.season || 1);
  const episode = Number(params.episode || 1);
  const tmdbId = String(params.tmdbId || params.tmdb_id || "");
  const imdbId = String(params.imdbId || params.imdb_id || "");
  const apiKey = params.tmdbApiKey || (typeof process !== "undefined" && process.env ? process.env.TMDB_API_KEY : "");

  if (tmdbId === YEDI_NUMARA_TMDB_ID || imdbId === YEDI_NUMARA_IMDB_ID) {
    if (season === 2) return { season: 1, episode: episode + 39 };
    if (season === 3) return { season: 1, episode: episode + 70 };
    return { season: 1, episode };
  }

  const singleSeasonOnly = Boolean(params.singleSeasonSource);
  if (singleSeasonOnly && season > 1) {
    const offset = await fetchTmdbTotalOffset(tmdbId, season, apiKey);
    return { season: 1, episode: episode + offset };
  }

  return { season: 1, episode };
}

function buildSearchQueries(title, episodeNum) {
  return [
    `${title} ${episodeNum}. Bölüm`,
    `${title} ${episodeNum}.Bölüm`,
    `${title} ${episodeNum} Bölüm`,
    `${title} Bölüm ${episodeNum}`,
    `${title} ${episodeNum}`,
  ];
}

function titleMatchesShowAndEpisode(videoTitle, showTitle, episodeNum) {
  const normTitle = normalizeTr(videoTitle);
  const normShow = normalizeTr(showTitle || "yedi numara");
  if (!normTitle.includes(normShow)) return false;

  const epStr = String(episodeNum);
  const patterns = [
    new RegExp(`(^|\\D)${epStr}\\s*\\.\\s*bolum(\\D|$)`),
    new RegExp(`(^|\\D)bolum\\s*${epStr}(\\D|$)`),
    new RegExp(`(^|\\D)${epStr}\\s*bolum(\\D|$)`),
    new RegExp(`(^|\\D)${epStr}(\\D|$)`),
  ];
  return patterns.some((rx) => rx.test(normTitle));
}

async function searchYouTubeChannel(query, apiKey) {
  const results = [];
  if (apiKey) {
    const chUrl = `https://www.googleapis.com/youtube/v3/channels?part=contentDetails&forHandle=${encodeURIComponent(TRT_CHANNEL_HANDLE.replace(/^@/, ""))}&key=${encodeURIComponent(apiKey)}`;
    const chRes = await fetch(chUrl);
    if (!chRes.ok) return results;
    const chData = await chRes.json();
    const channelId = chData.items && chData.items[0] && chData.items[0].id;
    if (!channelId) return results;

    const searchUrl =
      `https://www.googleapis.com/youtube/v3/search?part=snippet&type=video` +
      `&channelId=${encodeURIComponent(channelId)}` +
      `&q=${encodeURIComponent(query)}&maxResults=10&key=${encodeURIComponent(apiKey)}`;
    const searchRes = await fetch(searchUrl);
    if (!searchRes.ok) return results;
    const searchData = await searchRes.json();
    const items = Array.isArray(searchData.items) ? searchData.items : [];
    const ids = items.map((i) => i.id && i.id.videoId).filter(Boolean);
    if (!ids.length) return results;

    const vidsUrl = `https://www.googleapis.com/youtube/v3/videos?part=snippet,contentDetails&id=${ids.join(",")}&key=${encodeURIComponent(apiKey)}`;
    const vidsRes = await fetch(vidsUrl);
    if (!vidsRes.ok) return results;
    const vidsData = await vidsRes.json();

    for (const v of vidsData.items || []) {
      const durationSec = parseIsoDurationToSeconds(v.contentDetails && v.contentDetails.duration);
      results.push({
        id: v.id,
        title: (v.snippet && v.snippet.title) || "",
        durationSec,
        url: `https://www.youtube.com/watch?v=${v.id}`,
      });
    }
  }
  return results;
}

async function getStreams(params = {}) {
  const tmdbId = String(params.tmdbId || params.tmdb_id || "");
  const imdbId = String(params.imdbId || params.imdb_id || "");
  const isYediNumara = tmdbId === YEDI_NUMARA_TMDB_ID || imdbId === YEDI_NUMARA_IMDB_ID;
  const showTitle = params.title || (isYediNumara ? "Yedi Numara" : "");
  if (!showTitle) return [];

  const resolved = await computeAbsoluteEpisode(params);
  const episodeNum = resolved.episode;
  const apiKey = params.youtubeApiKey || (typeof process !== "undefined" && process.env ? process.env.YOUTUBE_API_KEY : "");

  const queries = buildSearchQueries(showTitle, episodeNum);
  const seenIds = new Set();
  const streams = [];

  for (const q of queries) {
    const candidates = await searchYouTubeChannel(q, apiKey);
    for (const item of candidates) {
      if (!item.id || seenIds.has(item.id)) continue;
      if (item.durationSec < MIN_DURATION_SECONDS) continue;
      if (!titleMatchesShowAndEpisode(item.title, showTitle, episodeNum)) continue;

      seenIds.add(item.id);
      streams.push({
        name: "TRT Resmi YouTube",
        title: `${item.title} (S01E${String(episodeNum).padStart(2, "0")})`,
        url: item.url,
        quality: "HD",
        behaviorHints: { notWebReady: true },
      });
    }
    if (streams.length > 0) break;
  }

  return streams;
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { getStreams, computeAbsoluteEpisode, buildSearchQueries };
}
