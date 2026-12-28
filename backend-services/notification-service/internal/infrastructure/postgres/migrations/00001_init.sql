-- +goose Up
CREATE TABLE user_notification_settings (
    user_id UUID PRIMARY KEY,
    email_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    telegram_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    telegram_chat_id BIGINT,
    categories JSONB NOT NULL DEFAULT '{"auth": true}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE sent_notifications (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    type TEXT NOT NULL,
    category TEXT NOT NULL,
    channel TEXT NOT NULL DEFAULT '',
    recipient TEXT NOT NULL DEFAULT '',
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL,
    error TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_sent_notifications_user_created
    ON sent_notifications (user_id, created_at DESC);

CREATE TABLE inbox_messages (
    message_id TEXT NOT NULL,
    consumer TEXT NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (message_id, consumer)
);

CREATE TABLE telegram_link_codes (
    code TEXT PRIMARY KEY,
    user_id UUID NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ
);

CREATE INDEX idx_telegram_link_codes_user ON telegram_link_codes (user_id);

-- +goose Down
DROP TABLE telegram_link_codes;
DROP TABLE inbox_messages;
DROP INDEX idx_sent_notifications_user_created;
DROP TABLE sent_notifications;
DROP TABLE user_notification_settings;
