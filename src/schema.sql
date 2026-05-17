-- PostgreSQL schema for bank_reviews database
-- Run: psql -U postgres -f src/schema.sql

CREATE DATABASE bank_reviews;

\c bank_reviews;

CREATE TABLE IF NOT EXISTS banks (
    bank_id   SERIAL PRIMARY KEY,
    bank_name VARCHAR(100) NOT NULL UNIQUE,
    app_name  VARCHAR(150) NOT NULL
);

CREATE TABLE IF NOT EXISTS reviews (
    review_id        SERIAL PRIMARY KEY,
    bank_id          INTEGER NOT NULL REFERENCES banks(bank_id) ON DELETE CASCADE,
    review_text      TEXT NOT NULL,
    rating           SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    review_date      DATE NOT NULL,
    sentiment_label  VARCHAR(20),
    sentiment_score  DOUBLE PRECISION,
    identified_theme VARCHAR(100),
    source           VARCHAR(50) DEFAULT 'Google Play',
    UNIQUE (bank_id, review_text, review_date)
);

CREATE INDEX IF NOT EXISTS idx_reviews_bank_id ON reviews(bank_id);
CREATE INDEX IF NOT EXISTS idx_reviews_date ON reviews(review_date);
CREATE INDEX IF NOT EXISTS idx_reviews_sentiment ON reviews(sentiment_label);

-- Seed bank metadata
INSERT INTO banks (bank_name, app_name) VALUES
    ('Commercial Bank of Ethiopia', 'Commercial Bank of Ethiopia Mobile'),
    ('Bank of Abyssinia', 'Bank of Abyssinia Mobile Banking'),
    ('Dashen Bank', 'Dashen Bank Super App')
ON CONFLICT (bank_name) DO NOTHING;
