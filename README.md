# tv-playlist
Russian-channel M3U playlist for SS IPTV (`ru.m3u8`), refreshed automatically.

* Authoritative refresher: a Mac in Turkey (`refresh.py`, not in this repo) tests every stream from Turkey
  (live segments, geo-block stub detection, decoded video frame) and pushes the result when it is on.
* GitHub Actions (`refresh.yml`, every 3 h): geo-neutral upkeep only (token refresh, replacing provably dead streams).
* URL: https://raw.githubusercontent.com/Boroveev/tv-playlist/main/ru.m3u8
