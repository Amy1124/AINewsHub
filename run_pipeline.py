import argparse
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

from core.database import (
	create_connection,
	get_article_by_url,
	get_job_state,
	initialize_database,
	insert_article_if_new,
	update_article_enrichment,
	upsert_job_state,
)
from core.scraper import scrape_all_sources
from core.summarizer import summarize_article


JOB_NAME = "daily_fetch"


def parse_published_at(value):
	if not value:
		return None

	try:
		return parsedate_to_datetime(value)
	except (TypeError, ValueError, IndexError):
		return None


def filter_recent_articles(articles):
	"""Keep only articles published today or yesterday in local time."""
	now = datetime.now().astimezone()
	allowed_dates = {now.date(), (now - timedelta(days=1)).date()}

	filtered_articles = []
	skipped_count = 0

	for article in articles:
		published_at = parse_published_at(article.get("published_at"))
		if published_at is None:
			skipped_count += 1
			continue

		if published_at.astimezone(now.tzinfo).date() in allowed_dates:
			filtered_articles.append(article)

	return filtered_articles, skipped_count


def run_pipeline():
	"""Run the one-shot fetch/filter/store pipeline."""
	initialize_database()

	print("Running one-shot pipeline...")
	scraped_articles = scrape_all_sources()
	filtered_articles, skipped_invalid_dates = filter_recent_articles(scraped_articles)

	conn = create_connection()
	if conn is None:
		raise RuntimeError("Could not connect to the database.")

	inserted_count = 0
	duplicate_count = 0
	summarized_count = 0
	skipped_ready_count = 0
	summary_failed_count = 0

	try:
		for article in filtered_articles:
			article.setdefault("summary", None)
			article.setdefault("raw_summary", None)
			article.setdefault("raw_content", None)
			article.setdefault("time_to_read", None)

			if insert_article_if_new(conn, article):
				inserted_count += 1
			else:
				duplicate_count += 1

			stored_article = get_article_by_url(conn, article.get("url"))
			if stored_article is None:
				continue

			if stored_article.get("summary") and stored_article.get("time_to_read") is not None:
				skipped_ready_count += 1
				continue

			try:
				result = summarize_article(stored_article)
				update_article_enrichment(
					conn,
					stored_article["url"],
					result.summary,
					result.time_to_read,
				)
				summarized_count += 1
			except Exception as error:
				summary_failed_count += 1
				print(f"Failed to summarize article: {stored_article['title']}")
				print(f"Reason: {error}")

		completed_at = datetime.now().astimezone().isoformat()
		upsert_job_state(conn, JOB_NAME, completed_at)
	finally:
		conn.close()

	print(f"Fetched articles: {len(scraped_articles)}")
	print(f"Skipped due to missing/unparseable published_at: {skipped_invalid_dates}")
	print(f"Articles in 2-day window: {len(filtered_articles)}")
	print(f"Inserted new articles: {inserted_count}")
	print(f"Skipped duplicates: {duplicate_count}")
	print(f"Already summarized: {skipped_ready_count}")
	print(f"Summarized this run: {summarized_count}")
	print(f"Summary failures: {summary_failed_count}")
	print("Pipeline completed successfully.")


def print_status():
	"""Print a quick health check for the ingestion pipeline."""
	initialize_database()
	conn = create_connection()
	if conn is None:
		raise RuntimeError("Could not connect to the database.")

	try:
		last_success = get_job_state(conn, JOB_NAME)
		cursor = conn.cursor()

		total_articles = cursor.execute("SELECT COUNT(1) FROM articles").fetchone()[0]
		latest_rows = cursor.execute(
			"SELECT title, published_at FROM articles ORDER BY id DESC LIMIT 5"
		).fetchall()
		recent_rows = cursor.execute("SELECT published_at FROM articles").fetchall()
	finally:
		conn.close()

	cutoff = datetime.now().astimezone() - timedelta(days=2)
	recent_count = 0
	for (published_at,) in recent_rows:
		parsed_value = parse_published_at(published_at)
		if parsed_value is not None and parsed_value >= cutoff:
			recent_count += 1

	print("=== Pipeline Status ===")
	if last_success:
		print(f"Last successful run [{JOB_NAME}]: {last_success}")
	else:
		print(f"No successful run recorded yet for {JOB_NAME}")
	print(f"Total articles: {total_articles}")
	print(f"Articles from last 2 days: {recent_count}")

	print("\nLatest 5 articles:")
	if not latest_rows:
		print("  (none)")
		return

	for index, (title, published_at) in enumerate(latest_rows, start=1):
		print(f"  {index}. {title} | {published_at}")


def build_parser():
	parser = argparse.ArgumentParser(description="Run or inspect the news pipeline.")
	parser.add_argument(
		"--status",
		action="store_true",
		help="Print pipeline status instead of running the pipeline.",
	)
	return parser


def main():
	args = build_parser().parse_args()
	if args.status:
		print_status()
		return

	run_pipeline()


if __name__ == "__main__":
	main()
