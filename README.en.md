# Vietnam OSM Toolkit

[Tiếng Việt](README.md) · **English**

Self-hosted OpenStreetMap data for Vietnam, with islands, sea names and provinces corrected to Vietnam's official presentation: Hoàng Sa and Trường Sa belong to Vietnam. Island names follow the gazetteer issued by Vietnam's Ministry of Natural Resources and Environment ([Circular 33/2024/TT-BTNMT](https://mae.gov.vn/van-ban-phap-luat-514.htm)).

The original OSM data shows the Paracel (Hoàng Sa) and Spratly (Trường Sa) islands with Chinese names and "Sansha" boundaries. Anyone hosting a map for Vietnamese users has to find and fix those places by hand, then repeat the work after every update. `osmvn` automates this work. It rewrites the `.osm.pbf` file itself, so planetiler, tilemaker, osm2pgsql and other PBF tools can use the result.

## Install

Requires Python 3.10 or later. Minimum server for downloading and fixing the whole country: 1 CPU core, 1 GB RAM and 2 GB of free disk. Measured on a 414 MB file: about 240 MB of RAM and 5 minutes on one 2.3 GHz core. Building and serving tiles needs more.

```bash
pip install git+https://github.com/linh-zcoder/vietnam-osm-toolkit
```

## OSM data sources

- [Geofabrik Vietnam extract](https://download.geofabrik.de/asia/vietnam.html): about 340 MB, updated daily. `osmvn build` downloads this file.
- [Planet OSM](https://planet.openstreetmap.org/): the whole world, about 97 GB, updated weekly.
- [OSM on AWS](https://registry.opendata.aws/osm/): the official Planet mirror. No account needed.

## Quick start

```bash
osmvn build -o vietnam.osm.pbf                               # download from Geofabrik and fix
osmvn fix input.osm.pbf -o vietnam.osm.pbf --report out.csv  # fix a file you already have
osmvn check vietnam.osm.pbf                                  # exits with 1 if problems remain
```

```python
import osmvn

report = osmvn.fix("input.osm.pbf", "vietnam.osm.pbf")
print(report.counts, report.provinces_missing)
```

Command output and most documentation are in Vietnamese.

## What it changes

| Area | Treatment |
|---|---|
| Islands, reefs, shoals | Renamed from a [table of 197 features](docs/danh-sach-dao.md), 183 of them from the official gazetteer. Missing features get a label node |
| Chinese names offshore | Chinese characters, pinyin names and Vietnamese transliterations of Chinese names are removed |
| Nine-dash line | Lines, labels and relations carrying that name are removed |
| Boundaries | Unlawfully established administrative units such as "Sansha", and every boundary ring inside both archipelagos, are removed. Coastlines stay |
| Sea names | "South China Sea" becomes "Biển Đông" (`name:en=East Sea`) |
| Provinces | Normalised to the 34 provincial units, including the three cities established in 2026 |

Chinese names on the mainland are kept unless you pass `--zh all`.

## Limitations

- 14 features in the table, such as Second Thomas Shoal (Bãi Cỏ Mây), are not in the Hoàng Sa and Trường Sa sections of the gazetteer. Their names come from other sources and are marked as such.
- Using this library does not replace the review that Vietnamese law requires before a map is published.
- The Geofabrik extract has no data for Hoàng Sa and lacks most of Trường Sa. `osmvn build` adds a label for every missing island, but not coastlines, reefs or structures. For full shapes, cut your own extract from the planet file.
- The nine-dash line rule matches by name. An unnamed line outside a named relation is not detected.
- The output has no boundary for the Trường Sa special zone, because OSM only draws part of it.
- Tile builders may add Natural Earth layers at low zoom. `osmvn` cannot correct those.

## License

Code is [MIT](LICENSE). Map data is © OpenStreetMap contributors under the [ODbL](DATA_LICENSE.md).
