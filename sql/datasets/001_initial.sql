-- Migration 001: datasets.db initial schema
-- Catálogo, metadados, classes, versões, splits, artefatos derivados e proveniência.
-- Imagens permanecem em disco; o banco armazena apenas caminhos relativos e metadados.

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    checksum_sha256 TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS datasets (
    dataset_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    version TEXT NOT NULL,
    source_url TEXT,
    license TEXT,
    description TEXT,
    relative_root TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'registered',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS classes (
    class_id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    label_index INTEGER NOT NULL,
    description TEXT,
    UNIQUE(dataset_id, name),
    UNIQUE(dataset_id, label_index),
    FOREIGN KEY (dataset_id) REFERENCES datasets(dataset_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dataset_files (
    file_id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id INTEGER NOT NULL,
    relative_path TEXT NOT NULL,
    mask_relative_path TEXT,
    class_name TEXT NOT NULL,
    split_origin TEXT NOT NULL, -- 'train' | 'test' | 'unassigned'
    sha256 TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    width INTEGER,
    height INTEGER,
    is_duplicate INTEGER NOT NULL DEFAULT 0,
    is_excluded INTEGER NOT NULL DEFAULT 0,
    exclusion_reason TEXT,
    registered_at TEXT NOT NULL,
    UNIQUE(dataset_id, relative_path),
    FOREIGN KEY (dataset_id) REFERENCES datasets(dataset_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS splits (
    split_id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id INTEGER NOT NULL,
    split_name TEXT NOT NULL, -- 'train' | 'val' | 'test' | 'cv_fold_k'
    fold_index INTEGER,
    seed INTEGER NOT NULL,
    file_id INTEGER NOT NULL,
    role TEXT NOT NULL, -- 'train' | 'val' | 'test'
    created_at TEXT NOT NULL,
    UNIQUE(dataset_id, split_name, fold_index, file_id),
    FOREIGN KEY (dataset_id) REFERENCES datasets(dataset_id) ON DELETE CASCADE,
    FOREIGN KEY (file_id) REFERENCES dataset_files(file_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS augmented_artifacts (
    augmented_id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_file_id INTEGER NOT NULL,
    derived_identifier TEXT NOT NULL UNIQUE,
    class_name TEXT NOT NULL,
    transformation TEXT NOT NULL,
    parameters_json TEXT NOT NULL,
    seed INTEGER NOT NULL,
    fold_index INTEGER,
    dataset_version TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (original_file_id) REFERENCES dataset_files(file_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS provenance_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id INTEGER,
    step_name TEXT NOT NULL,
    status TEXT NOT NULL, -- 'ok' | 'skipped' | 'failed'
    details_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (dataset_id) REFERENCES datasets(dataset_id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_files_sha256 ON dataset_files(sha256);
CREATE INDEX IF NOT EXISTS idx_splits_role ON splits(dataset_id, split_name, role);
CREATE INDEX IF NOT EXISTS idx_aug_orig ON augmented_artifacts(original_file_id);
