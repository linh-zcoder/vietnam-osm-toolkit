# Vietnam OSM Toolkit

[Tiếng Việt](README.md) · **English**

Self-hosted OpenStreetMap for Vietnam, with islands, sea names and all 34 provinces corrected to Vietnam's official presentation.

The original OSM data shows the Paracel (Hoàng Sa) and Spratly (Trường Sa) islands with Chinese names and "Sansha" boundaries, and it contains the nine-dash line. `osmvn` fixes this automatically. It follows Vietnam's official position: Hoàng Sa and Trường Sa belong to Vietnam. Island names follow the state gazetteer issued with [Circular 33/2024/TT-BTNMT](https://mae.gov.vn/van-ban-phap-luat-514.htm).

| Hoàng Sa (Paracel) | Trường Sa (Spratly) |
|---|---|
| ![Hoàng Sa: original OSM is wrong, corrected version is right](docs/images/hoang-sa.png) | ![Trường Sa: original OSM is wrong, corrected version is right](docs/images/truong-sa.png) |

<sub>Red frame (SAI): the original data, **wrong**. Green frame (ĐÚNG): after correction, **right**. Data of 21 December 2026, cut from the planet file. © OpenStreetMap contributors, ODbL.</sub>

## Choose what you need

| You need | Use | You get |
|---|---|---|
| Correct data for an existing map stack | `osmvn build` or `osmvn fix` | A corrected `.osm.pbf` file for planetiler, tilemaker, osm2pgsql and other tools |
| A working map on your own server | `osmvn map up` | Map page, search and routing, with no API key |

## Requirements

For the whole country:

| | Correct data only | Full map |
|---|---|---|
| Software | Python 3.10+ | [Docker](https://docs.docker.com/get-docker/) with Docker Compose. Python 3.10+ if you use the `osmvn` command |
| CPU | 1 core | x86-64 with AVX2, 4 cores recommended. Routing does not run on ARM yet, including Apple silicon |
| RAM | 1 GB | 8 GB, 16 GB recommended. Without routing: 6 GB to build, under 100 MB to run |
| Free disk | 2 GB | 10 GB for `osmvn map up`, 20 GB for `docker build` |
| Time, including download | 5 to 8 minutes | About 11 minutes on 4 cores, 16 GB RAM and a fast connection |

## Install

```bash
python3 -m venv osmvn-env
source osmvn-env/bin/activate      # Windows: osmvn-env\Scripts\activate
pip install git+https://github.com/linh-zcoder/vietnam-osm-toolkit
osmvn --version
```

## Correct the data

```bash
osmvn build -o vietnam.osm.pbf    # download from Geofabrik and fix
osmvn check vietnam.osm.pbf       # prints "Đạt" (pass), or exits with 1

# Fix a file you already have, and log every change
osmvn fix vietnam-latest.osm.pbf -o vietnam-fixed.osm.pbf --report changes.csv
```

```python
import osmvn

report = osmvn.fix("vietnam-latest.osm.pbf", "vietnam-py.osm.pbf")
print(report.counts, report.provinces_missing)
```

## Run the full map

| Whole country | Search and routing |
|---|---|
| ![Map of Vietnam with both archipelagos labelled](docs/images/ban-do-ca-nuoc.png) | ![Routing in Ho Chi Minh City](docs/images/chi-duong.png) |

```bash
osmvn map up                 # build everything, then open http://localhost:8080
osmvn map up tiles search    # or only the services you need
osmvn map status
osmvn map update    # fetch new data and rebuild
osmvn map down
```

Services: `tiles` (Martin), `search` (Tachyon) and `route` (Itinera), all behind port 8080. By default only your own machine can open the map.

Without Python, use the Dockerfile:

```bash
docker build -t ban-do https://github.com/linh-zcoder/vietnam-osm-toolkit.git
docker run -d --name ban-do --restart unless-stopped -p 127.0.0.1:8080:8080 ban-do
```

See the [hosting guide](docs/tu-host.md) (in Vietnamese) for domains, APIs and troubleshooting.

Command output and the other documents are in Vietnamese.

## What it changes

| Area | Treatment |
|---|---|
| Islands, reefs, shoals | Renamed from a [table of 197 features](docs/danh-sach-dao.md), 183 of them from the state gazetteer. Missing features get a label |
| Chinese names offshore | Chinese characters, pinyin names and Vietnamese transliterations of Chinese names are removed |
| Nine-dash line | Lines, labels and relations carrying that name are removed |
| Boundaries | Unlawfully established units such as "Sansha", and every boundary ring inside both archipelagos, are removed. Coastlines stay |
| Sea names | "South China Sea" becomes "Biển Đông" (`name:en=East Sea`) |
| Provinces | Normalised to the 34 provincial units, including the three cities established in 2026. Leftover boundaries and labels of former provinces are removed |

Chinese names on the mainland are kept unless you pass `--zh all`.

## OSM data sources

- [Geofabrik Vietnam extract](https://download.geofabrik.de/asia/vietnam.html): about 340 MB, updated daily. This is the default download.
- [Planet OSM](https://planet.openstreetmap.org/): the whole world, about 97 GB, updated weekly.
- [OSM on AWS](https://registry.opendata.aws/osm/): the official Planet mirror. No account needed.

The Geofabrik extract **has no data for Hoàng Sa and lacks most of Trường Sa**. `osmvn` labels every missing island, but cannot add reefs or structures. For full shapes, [cut your own extract](docs/huong-dan.md#cắt-việt-nam-từ-file-toàn-cầu) from the planet file.

## Limitations

- Using this library does not replace the review that Vietnamese law requires before a map is published.
- 14 features in the table, such as Second Thomas Shoal (Bãi Cỏ Mây), are not in the Hoàng Sa and Trường Sa sections of the gazetteer. Their names come from other sources and are marked as such.
- A few reefs outside the table keep their OSM names, such as Brown Reef.
- The nine-dash line rule matches by name. An unnamed line outside a named relation is not detected.
- The output has no boundary for the Trường Sa special zone, because OSM only draws part of it.
- If you build your own tiles, the tool may add Natural Earth layers at low zoom. `osmvn` cannot correct those.
- The self-hosted map has only been tested on Linux x86-64. It does not fully run on ARM, because the routing image is x86-64 only. Routing has no motorbike profile yet.

## License

Code is [MIT](LICENSE). Map data is © OpenStreetMap contributors under the [ODbL](DATA_LICENSE.md). The services started by `osmvn map` have their own licenses. Itinera uses AGPL-3.0.
