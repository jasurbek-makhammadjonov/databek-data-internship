CREATE TABLE IF NOT EXISTS dim_locations (
    location_key SERIAL PRIMARY KEY,
    country      TEXT NOT NULL,
    city         TEXT NOT NULL,
    is_remote    BOOLEAN NOT NULL,
    UNIQUE (country, city, is_remote)
);

CREATE TABLE IF NOT EXISTS dim_occupations (
    occupation_key  SERIAL PRIMARY KEY,
    occupation_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS dim_skills (
    skill_key  SERIAL PRIMARY KEY,
    skill_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS fact_jobs (
    job_id            INTEGER PRIMARY KEY,
    location_key      INTEGER NOT NULL REFERENCES dim_locations,
    occupation_key    INTEGER NOT NULL REFERENCES dim_occupations,
    job_name          TEXT,
    company_name      TEXT,
    job_type          TEXT,
    salary_raw        TEXT,
    original_currency CHAR(3),
    salary_uzs        NUMERIC(14, 2) NOT NULL,
    salary_source     TEXT NOT NULL
        CHECK (salary_source IN ('original', 'occupation_avg', 'overall_avg')),
    created_at        DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS bridge_job_skills (
    job_id    INTEGER NOT NULL REFERENCES fact_jobs ON DELETE CASCADE,
    skill_key INTEGER NOT NULL REFERENCES dim_skills,
    PRIMARY KEY (job_id, skill_key)
);
