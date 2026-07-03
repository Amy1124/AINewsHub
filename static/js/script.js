const state = {
	articles: [],
	filteredArticles: [],
	selectedTag: "All",
	activeArticleId: null,
};

const elements = {
	loadingState: document.getElementById("loading-state"),
	errorState: document.getElementById("error-state"),
	emptyState: document.getElementById("empty-state"),
	articlesList: document.getElementById("articles-list"),
	resultsSummary: document.getElementById("results-summary"),
	tagFilters: document.getElementById("tag-filters"),
	metricArticles: document.getElementById("metric-articles"),
	metricSources: document.getElementById("metric-sources"),
	metricTags: document.getElementById("metric-tags"),
	modal: document.getElementById("article-modal"),
	modalContent: document.getElementById("modal-content"),
	modalClose: document.getElementById("modal-close"),
	menuToggle: document.getElementById("menu-toggle"),
	primaryNav: document.getElementById("primary-nav"),
};

function escapeHtml(value) {
	return String(value ?? "")
		.replaceAll("&", "&amp;")
		.replaceAll("<", "&lt;")
		.replaceAll(">", "&gt;")
		.replaceAll('"', "&quot;")
		.replaceAll("'", "&#39;");
}

function formatDate(value) {
	if (!value) {
		return "Unknown date";
	}

	const parsed = new Date(value);
	if (Number.isNaN(parsed.getTime())) {
		return value;
	}

	return parsed.toLocaleDateString("en-US", {
		year: "numeric",
		month: "short",
		day: "numeric",
	});
}

function sortArticles(articles) {
	return [...articles].sort((left, right) => {
		const leftTime = Date.parse(left.published_at || "") || 0;
		const rightTime = Date.parse(right.published_at || "") || 0;
		return rightTime - leftTime;
	});
}

function getAvailableTags(articles) {
	const counts = new Map();

	for (const article of articles) {
		for (const tag of article.tag_list || []) {
			counts.set(tag, (counts.get(tag) || 0) + 1);
		}
	}

	return [
		"All",
		...[...counts.entries()]
			.sort((left, right) => right[1] - left[1] || left[0].localeCompare(right[0]))
			.map(([tag]) => tag),
	];
}

function updateMetrics() {
	const sourceCount = new Set(state.articles.map((article) => article.source).filter(Boolean)).size;
	const tagCount = new Set(
		state.articles.flatMap((article) => article.tag_list || []).filter(Boolean)
	).size;

	elements.metricArticles.textContent = String(state.articles.length);
	elements.metricSources.textContent = String(sourceCount);
	elements.metricTags.textContent = String(tagCount);
}

function renderTagFilters() {
	const tags = getAvailableTags(state.articles);
	elements.tagFilters.innerHTML = tags
		.map(
			(tag) => `
				<button
					class="chip ${tag === state.selectedTag ? "is-active" : ""}"
					type="button"
					data-tag="${escapeHtml(tag)}"
				>
					${escapeHtml(tag)}
				</button>
			`
		)
		.join("");
}

function buildArticleMarkup(article) {
	const tags = (article.tag_list || []).slice(0, 4);
	const publishedDate = formatDate(article.published_at);
	const readingTime = article.time_to_read ? `${article.time_to_read} min read` : "Read time unavailable";

	return `
		<article class="article-card">
			<button class="article-hitarea" type="button" data-open-article="${escapeHtml(article.id)}">
				<div class="article-meta">
					<span class="meta-pill">${escapeHtml(article.source || "Unknown source")}</span>
					<span class="meta-pill">${escapeHtml(publishedDate)}</span>
					<span class="meta-pill">${escapeHtml(readingTime)}</span>
				</div>
				<h3 class="article-title">${escapeHtml(article.title)}</h3>
				<p class="article-summary">${escapeHtml(article.summary)}</p>
			</button>
			<div class="article-footer">
				<div class="tag-list">
					${tags.map((tag) => `<span class="tag-pill">#${escapeHtml(tag)}</span>`).join("")}
				</div>
				<a class="source-link link-arrow" href="${escapeHtml(article.url)}" target="_blank" rel="noreferrer">Original source</a>
			</div>
		</article>
	`;
}

function renderArticles() {
	const hasArticles = state.filteredArticles.length > 0;
	elements.articlesList.innerHTML = hasArticles
		? state.filteredArticles.map((article) => buildArticleMarkup(article)).join("")
		: "";

	elements.emptyState.classList.toggle("hidden", hasArticles);
}

function renderResultsSummary() {
	const articleWord = state.filteredArticles.length === 1 ? "article" : "articles";
	const filterText = state.selectedTag !== "All" ? `, tagged ${state.selectedTag}` : "";
	elements.resultsSummary.textContent = `Showing ${state.filteredArticles.length} ${articleWord}${filterText}.`;
}

function findArticleById(articleId) {
	return state.articles.find((article) => String(article.id) === String(articleId)) || null;
}

function renderModal(article) {
	if (!article) {
		elements.modalContent.innerHTML = "";
		return;
	}

	const tags = (article.tag_list || [])
		.map((tag) => `<span class="tag-pill">#${escapeHtml(tag)}</span>`)
		.join("");
	const publishedDate = formatDate(article.published_at);
	const readingTime = article.time_to_read ? `${article.time_to_read} min read` : "Read time unavailable";

	elements.modalContent.innerHTML = `
		<div class="modal-meta">
			<span class="meta-pill">${escapeHtml(article.source || "Unknown source")}</span>
			<span class="meta-pill">${escapeHtml(publishedDate)}</span>
			<span class="meta-pill">${escapeHtml(readingTime)}</span>
		</div>
		<h2 class="modal-title" id="modal-title">${escapeHtml(article.title)}</h2>
		<div class="modal-summary">
			<span class="summary-emphasis">AI summary:</span>
			<p>${escapeHtml(article.summary)}</p>
		</div>
		<div class="modal-section">
			<h3>Tags</h3>
			<div class="tag-list">${tags || '<span class="tag-pill">#news</span>'}</div>
		</div>
		<div class="modal-section">
			<h3>Original article</h3>
			<p class="article-note">
				The current API exposes the generated summary and metadata, while the full article remains on the publisher site.
			</p>
			<div class="modal-actions">
				<a class="modal-link link-arrow" href="${escapeHtml(article.url)}" target="_blank" rel="noreferrer">Open original article</a>
			</div>
		</div>
	`;
}

function openModal(articleId, updateHash = true) {
	const article = findArticleById(articleId);
	if (!article) {
		closeModal(false);
		return;
	}

	state.activeArticleId = String(article.id);
	renderModal(article);
	elements.modal.classList.remove("hidden");
	elements.modal.setAttribute("aria-hidden", "false");
	document.body.classList.add("modal-open");

	if (updateHash) {
		window.location.hash = `article-${article.id}`;
	}
}

function closeModal(updateHash = true) {
	state.activeArticleId = null;
	elements.modal.classList.add("hidden");
	elements.modal.setAttribute("aria-hidden", "true");
	document.body.classList.remove("modal-open");

	if (updateHash && window.location.hash.startsWith("#article-")) {
		history.replaceState(null, "", window.location.pathname + window.location.search);
	}
}

function syncModalWithHash() {
	if (!window.location.hash.startsWith("#article-")) {
		closeModal(false);
		return;
	}

	const articleId = window.location.hash.replace("#article-", "");
	if (!articleId) {
		closeModal(false);
		return;
	}

	openModal(articleId, false);
}

function applyFilters() {
	state.filteredArticles = state.articles.filter((article) => {
		return state.selectedTag === "All" || (article.tag_list || []).includes(state.selectedTag);
	});

	renderResultsSummary();
	renderArticles();
	syncModalWithHash();
}

function showError(message) {
	elements.errorState.textContent = message;
	elements.errorState.classList.remove("hidden");
	elements.loadingState.classList.add("hidden");
}

async function loadArticles() {
	try {
		const response = await fetch("/api/news");

		if (!response.ok) {
			throw new Error(`Request failed with status ${response.status}`);
		}

		const payload = await response.json();
		state.articles = sortArticles(payload.articles || []);
		state.filteredArticles = state.articles;

		updateMetrics();
		renderTagFilters();
		applyFilters();

		elements.loadingState.classList.add("hidden");
		elements.errorState.classList.add("hidden");
	} catch (error) {
		showError(`Could not load articles from /api/news. ${error.message}`);
	}
}

function setupEventListeners() {
	elements.tagFilters.addEventListener("click", (event) => {
		const button = event.target.closest("[data-tag]");
		if (!button) {
			return;
		}

		state.selectedTag = button.getAttribute("data-tag") || "All";
		renderTagFilters();
		applyFilters();
	});

	elements.articlesList.addEventListener("click", (event) => {
		const trigger = event.target.closest("[data-open-article]");
		if (!trigger) {
			return;
		}

		openModal(trigger.getAttribute("data-open-article"));
	});

	elements.modalClose.addEventListener("click", () => closeModal());
	elements.modal.addEventListener("click", (event) => {
		if (event.target.hasAttribute("data-close-modal")) {
			closeModal();
		}
	});

	window.addEventListener("hashchange", syncModalWithHash);
	window.addEventListener("keydown", (event) => {
		if (event.key === "Escape" && !elements.modal.classList.contains("hidden")) {
			closeModal();
		}
	});

	elements.menuToggle.addEventListener("click", () => {
		const expanded = elements.menuToggle.getAttribute("aria-expanded") === "true";
		elements.menuToggle.setAttribute("aria-expanded", String(!expanded));
		elements.primaryNav.classList.toggle("is-open", !expanded);
	});

	elements.primaryNav.addEventListener("click", (event) => {
		if (event.target.tagName === "A") {
			elements.menuToggle.setAttribute("aria-expanded", "false");
			elements.primaryNav.classList.remove("is-open");
		}
	});
}

setupEventListeners();
loadArticles();
