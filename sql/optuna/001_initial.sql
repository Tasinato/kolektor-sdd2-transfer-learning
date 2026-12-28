-- Migration 001: optuna.db initial schema
-- Estudos, trials e hiperparâmetros para rastreabilidade independente do Optuna.

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    checksum_sha256 TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS study_registry (
    study_key INTEGER PRIMARY KEY AUTOINCREMENT,
    study_name TEXT NOT NULL UNIQUE,
    dataset_name TEXT NOT NULL,
    dataset_version TEXT NOT NULL,
    direction TEXT NOT NULL CHECK(direction IN ('maximize', 'minimize')),
    metric_name TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trial_snapshots (
    snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
    study_name TEXT NOT NULL,
    trial_number INTEGER NOT NULL,
    state TEXT NOT NULL,
    value REAL,
    params_json TEXT NOT NULL,
    seed INTEGER,
    recorded_at TEXT NOT NULL,
    UNIQUE(study_name, trial_number)
);
