from flask import Flask, jsonify, render_template, request

from core.database import create_connection, get_ready_articles, initialize_database


app = Flask(__name__)


def _fetch_ready_articles(source=None, tag=None):
	conn = create_connection()
	if conn is None:
		raise RuntimeError("Could not connect to the database.")

	try:
		return get_ready_articles(conn, source=source, tag=tag)
	finally:
		conn.close()


@app.route("/")
def index():
	return render_template("index.html")


@app.route("/api/health")
def health():
	return jsonify({"status": "ok"})


@app.route("/api/news")
def get_news():
	source = request.args.get("source")
	tag = request.args.get("tag")
	articles = _fetch_ready_articles(source=source, tag=tag)
	return jsonify({"articles": articles, "count": len(articles)})


def main():
	initialize_database()
	app.run(debug=True)


if __name__ == "__main__":
	main()
