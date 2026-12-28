-- Migration 001: mlflow.db initial schema
-- Experimentos, parâmetros e métricas complementares ao tracking store do MLflow.

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    checksum_sha256 TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS experiment_registry (
    experiment_key INTEGER PRIMARY KEY AUTOINCREMENT,
    experiment_name TEXT NOT NULL UNIQUE,
    description TEXT,
    artifact_location TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS run_metadata (
    run_key INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL UNIQUE,
    experiment_name TEXT NOT NULL,
    dataset_name TEXT NOT NULL,
    dataset_version TEXT NOT NULL,
    scenario TEXT NOT NULL,
    augmentation_mode TEXT NOT NULL DEFAULT 'online',
    params_json TEXT,
    metrics_json TEXT,
    git_commit TEXT,
    status TEXT NOT NULL DEFAULT 'running',
    started_at TEXT NOT NULL,
    finished_at TEXT
);
