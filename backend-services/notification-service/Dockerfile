FROM golang:1.27-alpine AS builder

WORKDIR /src

COPY backend-services/notification-service/go.mod backend-services/notification-service/go.sum ./
RUN go mod download

COPY backend-services/notification-service/cmd ./cmd
COPY backend-services/notification-service/internal ./internal
RUN CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w" -o /out/notification ./cmd/notification

FROM alpine:3.22

RUN adduser -D -u 10001 app && apk add --no-cache ca-certificates tzdata

COPY --from=builder /out/notification /usr/local/bin/notification

USER app
WORKDIR /app
ENTRYPOINT ["/usr/local/bin/notification"]
