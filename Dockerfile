# Bản đồ Việt Nam đầy đủ trong một image: hiển thị, tìm kiếm, chỉ đường. Hướng dẫn: docs/tu-host.md
#   docker build -t ban-do https://github.com/linh-zcoder/vietnam-osm-toolkit.git
#   docker run -d --name ban-do --restart unless-stopped -p 8080:8080 ban-do
FROM ghcr.io/maplibre/martin:2.1.0@sha256:9c65d7f9cff64805d9cc0a1e7d36ce37e5ed525949d1c9a1ea19f8dcbc7d1493 AS martin
FROM ghcr.io/marselnenaj/tachyon:0.2.21@sha256:841e6bca2fc5ab3dc895acd534c398b1d0ea5e6f6455022365c70e2c7bb9d802 AS tachyon
FROM caddy:2.10@sha256:c3d7ee5d2b11f9dc54f947f68a734c84e9c9666c92c88a7f30b9cba5da182adb AS caddy
FROM ghcr.io/valhalla/valhalla:3.9.3@sha256:cf618ccafdead96829282acc81a70aa00947c2f28ddcf118f0194acf2fbc7e9d AS valhalla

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

FROM valhalla AS route
ARG SERVICES="tiles search route"
COPY --from=build /w/data/vietnam.osm.pbf /w/data/
COPY src/osmvn/stack/valhalla.sh /w/
RUN mkdir -p /w/route && case " $SERVICES " in \
    *" route "*) bash /w/valhalla.sh build /w/data/vietnam.osm.pbf /w/route/valhalla.tar /tmp/route ;; esac

FROM valhalla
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
HEALTHCHECK --start-period=30s CMD curl -fs -o /dev/null http://127.0.0.1:8080 && for s in $SERVICES; do \
    p=$s/health; [ $s = route ] && p=route/status; curl -fs -o /dev/null http://127.0.0.1:8080/$p || exit 1; done
CMD ["bash", "/w/start.sh"]
