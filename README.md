# AI News Hub

AI News Hub collects news, summarizes articles, and serves summaries via a simple web interface.

## Features

- Scrapes news from configured sources
- Summarizes article content automatically
- Serves results through a Flask-based web app

## Requirements

- Python 3.8+
- `pip`

## Install

```bash
python -m pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Then open the URL shown in the terminal, typically `http://127.0.0.1:5000`.

## Project structure

- `app.py` — Flask application entry point
- `requirements.txt` — Python dependencies
- `run_pipeline.py` — Pipeline orchestration script
- `core/` — application logic modules
  - `database.py` — database interactions
  - `scraper.py` — news scraping logic
  - `summarizer.py` — text summarization logic
- `templates/` — HTML templates
- `static/` — CSS, JavaScript, and icons

## Contributing

Contributions are welcome. Please open issues or pull requests and describe your changes clearly.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
