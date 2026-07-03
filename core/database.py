import sqlite3
from pathlib import Path
from sqlite3 import Error


DATABASE_FILE = Path(__file__).resolve().parent.parent / "news.db"


def _ensure_column(conn, table_name, column_name, column_definition):
    """Add a missing column to an existing SQLite table."""
    cursor = conn.cursor()
    existing_columns = {
        row[1] for row in cursor.execute(f"PRAGMA table_info({table_name})").fetchall()
    }

    if column_name in existing_columns:
        return

    cursor.execute(
        f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}"
    )


def create_connection():
    """Create a database connection to the SQLite database."""
    conn = None
    try:
        conn = sqlite3.connect(DATABASE_FILE)
        return conn
    except Error as error:
        print(error)
    return conn


def create_tables(conn):
    """Create the application tables if they do not already exist."""
    sql_create_articles_table = """
    CREATE TABLE IF NOT EXISTS articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        url TEXT NOT NULL UNIQUE,
        source TEXT NOT NULL,
        summary TEXT,
        raw_summary TEXT,
        raw_content TEXT,
        published_at TEXT,
        tags TEXT,
        time_to_read INTEGER
    );
    """

    sql_create_job_state_table = """
    CREATE TABLE IF NOT EXISTS job_state (
        job_name TEXT PRIMARY KEY,
        last_success_at TEXT NOT NULL
    );
    """

    try:
        cursor = conn.cursor()
        cursor.execute(sql_create_articles_table)
        cursor.execute(sql_create_job_state_table)
        _ensure_column(conn, "articles", "raw_summary", "TEXT")
        _ensure_column(conn, "articles", "raw_content", "TEXT")
        conn.commit()
    except Error as error:
        print(error)


def initialize_database():
    """Ensure the database and required tables exist."""
    conn = create_connection()
    if conn is None:
        raise RuntimeError("Could not connect to the database.")

    try:
        create_tables(conn)
    finally:
        conn.close()


def insert_article_if_new(conn, article):
    """Insert an article once and backfill raw fields for existing URLs."""
    sql = """
    INSERT OR IGNORE INTO articles (
        title,
        url,
        source,
        summary,
        raw_summary,
        raw_content,
        published_at,
        tags,
        time_to_read
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    cursor = conn.cursor()
    cursor.execute(
        sql,
        (
            article.get("title"),
            article.get("url"),
            article.get("source"),
            article.get("summary"),
            article.get("raw_summary"),
            article.get("raw_content"),
            article.get("published_at"),
            article.get("tags"),
            article.get("time_to_read"),
        ),
    )

    inserted_new_row = cursor.rowcount == 1

    if not inserted_new_row:
        cursor.execute(
            """
            UPDATE articles
            SET
                title = ?,
                source = ?,
                published_at = ?,
                tags = ?,
                raw_summary = ?,
                raw_content = ?
            WHERE url = ?
            """,
            (
                article.get("title"),
                article.get("source"),
                article.get("published_at"),
                article.get("tags"),
                article.get("raw_summary"),
                article.get("raw_content"),
                article.get("url"),
            ),
        )

    conn.commit()
    return inserted_new_row


def get_article_by_url(conn, url):
    """Fetch one article row by URL as a plain dictionary."""
    cursor = conn.cursor()
    row = cursor.execute(
        """
        SELECT
            id,
            title,
            url,
            source,
            summary,
            raw_summary,
            raw_content,
            published_at,
            tags,
            time_to_read
        FROM articles
        WHERE url = ?
        """,
        (url,),
    ).fetchone()

    if row is None:
        return None

    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def update_article_enrichment(conn, url, summary, time_to_read):
    """Update the summary and reading-time fields for an existing article."""
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE articles
        SET
            summary = ?,
            time_to_read = ?
        WHERE url = ?
        """,
        (summary, time_to_read, url),
    )
    conn.commit()


def get_ready_articles(conn, source=None, tag=None):
    """Return articles that are ready to be shown in the website/API."""
    cursor = conn.cursor()
    rows = cursor.execute(
        """
        SELECT
            id,
            title,
            url,
            source,
            summary,
            published_at,
            tags,
            time_to_read
        FROM articles
        WHERE summary IS NOT NULL
          AND summary != ''
          AND time_to_read IS NOT NULL
        ORDER BY id DESC
        """
    ).fetchall()

    columns = [column[0] for column in cursor.description]
    articles = []

    for row in rows:
        article = dict(zip(columns, row))
        tag_values = [value.strip() for value in (article.get("tags") or "").split(",") if value.strip()]
        article["tag_list"] = tag_values

        if source and article.get("source") != source:
            continue

        if tag and tag not in tag_values:
            continue

        articles.append(article)

    return articles


def upsert_job_state(conn, job_name, last_success_at):
    """Create or update the last successful run time for a named job."""
    sql = """
    INSERT INTO job_state (job_name, last_success_at)
    VALUES (?, ?)
    ON CONFLICT(job_name) DO UPDATE SET
        last_success_at = excluded.last_success_at
    """

    cursor = conn.cursor()
    cursor.execute(sql, (job_name, last_success_at))
    conn.commit()


def get_job_state(conn, job_name):
    """Return the last successful run value for a named job."""
    cursor = conn.cursor()
    row = cursor.execute(
        "SELECT last_success_at FROM job_state WHERE job_name = ?",
        (job_name,),
    ).fetchone()
    if row is None:
        return None
    return row[0]


def main():
    """Initialize the database and create the required tables."""
    initialize_database()
    print("Database tables created successfully.")


if __name__ == '__main__':
    main()
