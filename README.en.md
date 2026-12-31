# Vietnam OSM Toolkit

[Tiếng Việt](README.md) · **English**

Self-hosted OpenStreetMap data for Vietnam, with islands, sea names and provinces corrected to Vietnam's official presentation.

OSM maps the Paracel (Hoàng Sa) and Spratly (Trường Sa) islands by de facto control. Anyone hosting a map for Vietnamese users has to find and fix those places by hand, then repeat the work after every update. `osmvn` automates this work. It rewrites the `.osm.pbf` file itself, so planetiler, tilemaker, osm2pgsql and other PBF tools can use the result.

## Install

Requires Python 3.10 or later.

```bash
pip install git+https://github.com/linh-zcoder/vietnam-osm-toolkit
```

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
| Islands, reefs, shoals | Renamed from a [table of 117 features](docs/danh-sach-dao.md). Missing features get a label node |
| Chinese names offshore | Chinese characters, pinyin names and Vietnamese transliterations of Chinese names are removed |
| Nine-dash line | Lines, labels and relations carrying that name are removed |
| Boundaries | Administrative units set up by other states, and every boundary ring inside both archipelagos, are removed. Coastlines stay |
| Sea names | "South China Sea" becomes "Biển Đông" (`name:en=East Sea`) |
| Provinces | Normalised to the 34 provincial units, including the three cities established in 2026 |

Chinese names on the mainland are kept unless you pass `--zh all`.

## Limitations

- The name table has not been checked against the Vietnamese government's official gazetteer.
- The nine-dash line rule matches by name. It has only been tested on synthetic data, because the real extract contained no line with that name.
- The output has no boundary for the Trường Sa special zone, because OSM only draws rings around features that Vietnam currently holds.
- Tile builders may add Natural Earth layers at low zoom. `osmvn` cannot correct those.

## Position

This library presents Vietnam's official position. Sovereignty over these features is disputed by several parties. If you need a neutral or a different national view, use the original OSM data.

## License

Code is [MIT](LICENSE). Map data is © OpenStreetMap contributors under the [ODbL](DATA_LICENSE.md).
