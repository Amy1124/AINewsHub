import math
import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()

DEFAULT_WORDS_PER_MINUTE = 220
DEFAULT_MAX_INPUT_CHARS = 12000
DEFAULT_LLM_PROVIDER = "azure_openai"
DEFAULT_AZURE_OPENAI_API_VERSION = "2024-10-21"


@dataclass
class SummaryResult:
	summary: str
	time_to_read: int


def calculate_time_to_read(text, words_per_minute=DEFAULT_WORDS_PER_MINUTE):
	"""Estimate reading time from the article text."""
	if not text:
		return 1

	word_count = len(text.split())
	if word_count == 0:
		return 1

	return max(1, math.ceil(word_count / words_per_minute))


def get_source_text(article, max_input_chars=DEFAULT_MAX_INPUT_CHARS):
	"""Choose the best available article text for summarization."""
	source_text = article.get("raw_content") or article.get("raw_summary") or article.get("title")
	if not source_text:
		return ""

	source_text = source_text.strip()
	if len(source_text) <= max_input_chars:
		return source_text

	return source_text[:max_input_chars]


def summarize_article(article, provider=None):
	"""Generate a summary and reading-time estimate for one article."""
	source_text = get_source_text(article)
	if not source_text:
		raise ValueError("No article text is available for summarization.")

	title = (article.get("title") or "").strip()
	selected_provider = (provider or os.getenv("LLM_PROVIDER", DEFAULT_LLM_PROVIDER)).lower()

	if selected_provider == "azure_openai":
		summary = _summarize_with_azure_openai(title, source_text)
	else:
		raise ValueError("Only azure_openai is supported in the current summarizer implementation.")

	return SummaryResult(
		summary=summary,
		time_to_read=calculate_time_to_read(source_text),
	)


def _build_messages(title, source_text):
	system_prompt = (
		"You summarize AI news articles for a news website. "
		"Write a concise, neutral summary in 2 to 4 sentences. "
		"Do not use bullet points. Do not mention that you are an AI. "
		"Focus on the main news, why it matters, and the most concrete details."
	)

	user_prompt = (
		f"Title: {title}\n\n"
		"Article text:\n"
		f"{source_text}\n\n"
		"Return only the summary text."
	)

	return system_prompt, user_prompt
def _summarize_with_azure_openai(title, source_text):
	from openai import AzureOpenAI

	api_key = os.getenv("AZURE_OPENAI_API_KEY")
	endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
	deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
	api_version = os.getenv("AZURE_OPENAI_API_VERSION", DEFAULT_AZURE_OPENAI_API_VERSION)

	if not api_key:
		raise RuntimeError("AZURE_OPENAI_API_KEY is not set.")
	if not endpoint:
		raise RuntimeError("AZURE_OPENAI_ENDPOINT is not set.")
	if not deployment:
		raise RuntimeError("AZURE_OPENAI_DEPLOYMENT is not set.")

	system_prompt, user_prompt = _build_messages(title, source_text)

	client = AzureOpenAI(
		api_key=api_key,
		azure_endpoint=endpoint,
		api_version=api_version,
	)
	response = client.responses.create(
		model=deployment,
		input=[
			{
				"role": "system",
				"content": [{"type": "input_text", "text": system_prompt}],
			},
			{
				"role": "user",
				"content": [{"type": "input_text", "text": user_prompt}],
			},
		],
	)

	summary = (response.output_text or "").strip()
	if not summary:
		raise RuntimeError("Azure OpenAI returned an empty summary.")

	return summary
