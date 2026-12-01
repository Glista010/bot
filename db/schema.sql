CREATE TABLE IF NOT EXISTS users (
    tg_id INTEGER PRIMARY KEY,
    user_role INTEGER NOT NULL DEFAULT 0,
    username TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    author_id INTEGER,
    author_comment TEXT,
    difficulty INTEGER NOT NULL CHECK (difficulty BETWEEN 1 AND 5),
    est_hours INTEGER NOT NULL CHECK (est_hours > 0),
    topic_description TEXT NOT NULL,
    topic_status INTEGER NOT NULL CHECK (topic_status IN (0, 1, 2)) DEFAULT 0,
    moderator_comment TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,  
    FOREIGN KEY (author_id) REFERENCES users(tg_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS areas (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS directions (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY,
    topic_id INTEGER NOT NULL,
    task_text TEXT NOT NULL,
    is_required INTEGER NOT NULL CHECK (is_required IN (0, 1)),
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS roadmap_steps (
    id INTEGER PRIMARY KEY,
    topic_id INTEGER NOT NULL,
    step_number INTEGER NOT NULL,
    step_text TEXT NOT NULL,
    is_required INTEGER NOT NULL CHECK (is_required IN (0, 1)),
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    CONSTRAINT unique_topic_step UNIQUE (topic_id, step_number)
);

CREATE TABLE IF NOT EXISTS topic_areas (
    topic_id INTEGER NOT NULL,
    area_id INTEGER NOT NULL,
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    FOREIGN KEY (area_id) REFERENCES areas(id) ON DELETE CASCADE,
    PRIMARY KEY (topic_id, area_id)
);

CREATE TABLE IF NOT EXISTS topic_directions (
    topic_id INTEGER NOT NULL,
    direction_id INTEGER NOT NULL,
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    FOREIGN KEY (direction_id) REFERENCES directions(id) ON DELETE CASCADE,
    PRIMARY KEY (topic_id, direction_id)
);

CREATE TABLE IF NOT EXISTS topic_skills (
    topic_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE,
    PRIMARY KEY (topic_id, skill_id)
);

CREATE TABLE IF NOT EXISTS ratings (
    topic_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    interest INTEGER NOT NULL CHECK (interest BETWEEN 1 AND 5),
    originality INTEGER NOT NULL CHECK (originality BETWEEN 1 AND 5),
    perceived_difficulty INTEGER NOT NULL CHECK (perceived_difficulty BETWEEN 1 AND 5),
    portfolio_value INTEGER NOT NULL CHECK (portfolio_value BETWEEN 1 AND 5),
    time_result INTEGER NOT NULL CHECK (time_result BETWEEN 1 AND 5),
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(tg_id) ON DELETE CASCADE,
    PRIMARY KEY (topic_id, user_id)
);

CREATE TABLE IF NOT EXISTS favorites (
    topic_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(tg_id) ON DELETE CASCADE,
    PRIMARY KEY (topic_id, user_id)
);

CREATE TABLE IF NOT EXISTS topic_progress (
    topic_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    progress_status INTEGER NOT NULL CHECK (progress_status IN (1, 2)),
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(tg_id) ON DELETE CASCADE,
    PRIMARY KEY (topic_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_topics_author ON topics(author_id);
CREATE INDEX IF NOT EXISTS idx_tasks_topic ON tasks(topic_id);

CREATE INDEX IF NOT EXISTS idx_topic_areas_area ON topic_areas(area_id);
CREATE INDEX IF NOT EXISTS idx_topic_directions_direction ON topic_directions(direction_id);
CREATE INDEX IF NOT EXISTS idx_topic_skills_skill ON topic_skills(skill_id);

CREATE INDEX IF NOT EXISTS idx_favorites_user ON favorites(user_id);
CREATE INDEX IF NOT EXISTS idx_progress_user ON topic_progress(user_id);
CREATE INDEX IF NOT EXISTS idx_ratings_user ON ratings(user_id);