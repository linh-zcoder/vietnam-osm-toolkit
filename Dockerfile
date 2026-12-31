# Bản đồ Việt Nam đầy đủ trong một image: hiển thị, tìm kiếm, chỉ đường. Hướng dẫn: docs/tu-host.md
#   docker build -t ban-do https://github.com/linh-zcoder/vietnam-osm-toolkit.git
#   docker run -d --name ban-do --restart unless-stopped -p 8080:8080 ban-do
FROM ghcr.io/maplibre/martin:2.1.0 AS martin
FROM ghcr.io/marselnenaj/tachyon:0.2.21 AS tachyon
FROM caddy:2.10 AS caddy

# Mỗi RUN là một lớp cache. Các bước nối tiếp nhau để không cùng lúc chiếm RAM.
# Martin cần glibc của Debian 13. Bản slim thiếu libexpat mà osmium cần.
FROM python:3.13-trixie AS build
COPY --from=martin /usr/local/bin/martin /usr/local/bin/
COPY --from=tachyon /tachyon /usr/local/bin/
ENV PYTHONUNBUFFERED=1
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY src src
RUN pip install --no-cache-dir .
# Có sẵn file vietnam-osmvn.osm.pbf cạnh Dockerfile thì dùng luôn, không tải từ Geofabrik.
# Bỏ bớt service: --build-arg SERVICES="tiles search"
ARG SERVICES="tiles search route"
COPY docker/build.py vietnam-osmvn.osm.pbf* ./
RUN python build.py data
RUN python build.py water
RUN python build.py tiles
RUN python build.py search
RUN python build.py web

FROM ghcr.io/valhalla/valhalla:3.9.3 AS route
ARG SERVICES="tiles search route"
COPY --from=build /w/data/vietnam.osm.pbf /w/data/
COPY src/osmvn/stack/valhalla.sh /w/
RUN mkdir -p /w/route && case " $SERVICES " in \
    *" route "*) bash /w/valhalla.sh build /w/data/vietnam.osm.pbf /w/route/valhalla.tar /tmp/route ;; esac

FROM ghcr.io/valhalla/valhalla:3.9.3
COPY --from=martin /usr/local/bin/martin /usr/local/bin/
COPY --from=tachyon /tachyon /usr/local/bin/
COPY --from=caddy /usr/bin/caddy /usr/local/bin/
COPY --from=route /w/route /w/route
COPY --from=build /w/tiles /w/tiles
COPY --from=build /w/search /w/search
COPY --from=build /w/fonts /w/fonts
COPY --from=build /w/web /w/web
COPY src/osmvn/stack/Caddyfile src/osmvn/stack/valhalla.sh docker/start.sh /w/
USER 65532:65532
ARG SERVICES="tiles search route"
ENV SERVICES=$SERVICES XDG_DATA_HOME=/tmp
EXPOSE 8080
CMD ["bash", "/w/start.sh"]
