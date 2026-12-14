FROM golang:1.27.3 AS build

WORKDIR /src

COPY go.mod ./
COPY main.go ./

RUN CGO_ENABLED=0 GOOS=linux go build -o /out/main main.go

FROM alpine:3.20

RUN addgroup -S app && adduser -S -G app app

COPY --from=build /out/main /usr/local/bin/main

USER app

EXPOSE 4444

HEALTHCHECK --interval=10s --timeout=2s --start-period=5s \
  CMD wget -qO- http://localhost:4444/ || exit 1

ENTRYPOINT ["/usr/local/bin/main"]
