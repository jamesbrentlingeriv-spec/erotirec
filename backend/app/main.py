import asyncio
import json
import os
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.parse import quote_plus, urlencode
from urllib.request import Request, urlopen

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Afterglow book discovery API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

TIMEOUT_SECONDS = 12
MAX_RESULTS_PER_SOURCE = 20
executor = ThreadPoolExecutor(max_workers=4)


class SearchRequest(BaseModel):
    keywords: str = Field(default="", max_length=300)
    genres: list[str] = Field(default_factory=list, max_length=10)
    tags: list[str] = Field(default_factory=list, max_length=20)
    authors: list[str] = Field(default_factory=list, max_length=10)


def _http_json(url: str, *, method: str = "GET", body: dict | None = None,
               headers: dict | None = None) -> dict:
    request_headers = {"User-Agent": "AfterglowBookDiscovery/1.0"}
    if headers:
        request_headers.update(headers)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    if data is not None:
        request_headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=request_headers, method=method)
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Request to {url.split('/')[2]} failed: {exc}") from exc


def _search_open_library(query: str) -> list[dict]:
    url = "https://openlibrary.org/search.json?" + urlencode({
        "q": query,
        "limit": MAX_RESULTS_PER_SOURCE,
        "fields": "key,title,author_name,first_publish_year,edition_key,isbn",
    })
    data = _http_json(url)
    books = []
    for item in data.get("docs") or []:
        if not isinstance(item, dict):
            continue
        key = item.get("key") or ""
        edition_keys = item.get("edition_key") or []
        books.append({
            "title": str(item.get("title") or "Untitled"),
            "authors": [str(author) for author in (item.get("author_name") or []) if author],
            "description": "",
            "published_year": str(item.get("first_publish_year") or ""),
            "source": "Open Library",
            "catalog_url": f"https://openlibrary.org{key}" if key else "",
            "pdf_url": None,
            "ocean_pdf_url": None,
            "auralibry_audiobook_url": None,
            "cover_url": (
                f"https://covers.openlibrary.org/b/olid/{edition_keys[0]}-M.jpg"
                if edition_keys else ""
            ),
        })
    return books


def _marketplace_links(title: str, authors: list[str]) -> dict[str, str]:
    query = " ".join([title, *authors[:1]]).strip()
    encoded = quote_plus(query)
    return {
        "Amazon": f"https://www.amazon.com/s?k={encoded}&i=stripbooks",
        "Barnes & Noble": f"https://www.barnesandnoble.com/s/{encoded}",
        "Bookshop.org": f"https://bookshop.org/search?keywords={encoded}",
        "Google Play Books": f"https://play.google.com/store/search?q={encoded}&c=books",
        "Kobo": f"https://www.kobo.com/search?query={encoded}",
        "Apple Books": f"https://books.apple.com/us/search?term={encoded}",
        "ThriftBooks": f"https://www.thriftbooks.com/browse/?b.search={encoded}",
        "AbeBooks": f"https://www.abebooks.com/servlet/SearchResults?kn={encoded}",
    }


def _make_prompt(request: SearchRequest, candidates: list[dict]) -> str:
    preferences = {
        "keywords": request.keywords,
        "genres": request.genres,
        "tags": request.tags,
        "authors": request.authors,
    }
    return (
        "Recommend and rank up to 10 books from the supplied catalog candidates "
        "for an adult reader interested in erotica/erotic romance. Match the "
        "reader's preferences. Only use candidate_index values that exist; do "
        "not invent books, authors, catalog links, or PDF links. Be respectful "
        "and non-graphic. Return JSON only in this shape: "
        '{"recommendations":[{"candidate_index":0,"reason":"short explanation"}]}.'
        "\nReader preferences:\n" + json.dumps(preferences, ensure_ascii=False)
        + "\nCatalog candidates:\n"
        + json.dumps(candidates, ensure_ascii=False)
    )


def _rank_with_openrouter(request: SearchRequest, candidates: list[dict]) -> list[dict]:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="The recommendation service is not configured (missing OPENROUTER_API_KEY).",
        )
    model = os.getenv("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
    try:
        response = _http_json(
            "https://openrouter.ai/api/v1/chat/completions",
            method="POST",
            headers={"Authorization": f"Bearer {api_key}"},
            body={
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a careful book recommendation assistant.",
                    },
                    {"role": "user", "content": _make_prompt(request, candidates)},
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.3,
            },
        )
        content = response["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise TypeError("Model response content is not a string.")
        cleaned = content.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        ranked = json.loads(cleaned)
        if not isinstance(ranked, dict):
            raise TypeError("Model response JSON is not an object.")
        recommendations = ranked["recommendations"]
        if not isinstance(recommendations, list):
            raise TypeError("Model recommendations field is not a list.")
    except (RuntimeError, KeyError, IndexError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"OpenRouter could not return valid recommendations: {exc}",
        ) from exc

    results = []
    seen = set()
    for recommendation in recommendations:
        if not isinstance(recommendation, dict):
            continue
        index = recommendation.get("candidate_index")
        reason = recommendation.get("reason")
        if (
            isinstance(index, int)
            and not isinstance(index, bool)
            and 0 <= index < len(candidates)
            and index not in seen
            and isinstance(reason, str)
        ):
            seen.add(index)
            result = dict(candidates[index])
            result["reason"] = reason
            result["ocean_pdf_url"] = candidates[index].get("ocean_pdf_url")
            result["auralibry_audiobook_url"] = candidates[index].get(
                "auralibry_audiobook_url"
            )
            result["marketplace_links"] = _marketplace_links(
                result["title"], result["authors"]
            )
            results.append(result)
    if not results:
        raise HTTPException(
            status_code=502,
            detail="OpenRouter returned no valid recommendations for the catalog results.",
        )
    return results[:10]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/recommend")
async def recommend(request: SearchRequest) -> dict:
    query_parts = [
        request.keywords,
        *request.genres,
        *request.tags,
        *request.authors,
    ]
    query = " ".join(part.strip() for part in query_parts if part.strip()).strip()
    if not query:
        raise HTTPException(
            status_code=422,
            detail="Enter at least one keyword, genre, tag, or author.",
        )

    loop = asyncio.get_running_loop()
    library_task = loop.run_in_executor(executor, _search_open_library, query)
    sources = await asyncio.gather(library_task, return_exceptions=True)
    candidates = []
    source_errors = []
    for source_name, result in zip(("Open Library",), sources):
        if isinstance(result, Exception):
            source_errors.append(f"{source_name}: {result}")
        else:
            candidates.extend(result)
    if not candidates:
        detail = "No catalog results were found."
        if source_errors:
            detail += " " + " ".join(source_errors)
        raise HTTPException(status_code=502, detail=detail)

    # Keep prompt size bounded and remove duplicate title/author entries.
    unique = {}
    for book in candidates:
        key = (
            str(book.get("title") or "").casefold(),
            tuple(str(a).casefold() for a in (book.get("authors") or [])),
        )
        unique.setdefault(key, book)
    candidates = list(unique.values())[:30]
    recommendations = await loop.run_in_executor(
        executor, _rank_with_openrouter, request, candidates
    )
    return {
        "recommendations": recommendations,
        "sources_searched": ["Open Library"],
        "source_warnings": source_errors,
    }
