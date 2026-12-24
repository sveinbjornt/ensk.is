"""
Ensk.is
Web routes
"""

import logging
import random
import re
from datetime import datetime

import aiofiles
import aiofiles.os
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse, Response

from dict import CAT_TO_NAME, unpack_definition
from settings import PROJECT
from util import (
    icelandic_human_size,
    perc,
    sing_or_plur,
)

from .core import (
    CAT2ENTRIES,
    DEFAULT_SEARCH_LIMIT,
    KNOWN_MISSING_WORDS,
    SEARCH_CACHE_BYTES,
    SMALL_CACHE_BYTES,
    TemplateResponse,
    additional_entries,
    all_words,
    all_words_set,
    cache_response,
    cached_results,
    clamp_search_limit,
    fuzzy_suggestions,
    capitalized_entries,
    duplicate_entries,
    format_item_html,
    metadata,
    multiword_entries,
    nonascii_entries,
    num_additional_entries,
    num_capitalized_entries,
    num_duplicate_entries,
    num_entries,
    num_multiword_entries,
    num_no_page_entries,
    num_no_uk_ipa_entries,
    num_no_us_ipa_entries,
    num_nonascii_entries,
    num_original_entries,
    original_entries,
)

# Create router
router = APIRouter()


@router.get("/", include_in_schema=False)
@router.head("/", include_in_schema=False)
@cache_response
async def index(request: Request) -> Response:
    """Index page"""
    return TemplateResponse(
        request,
        "index.html",
        {
            "request": request,
            "title": f"{PROJECT.NAME} - {PROJECT.DESCRIPTION}",
        },
    )


MISSING_WORD_MAXLEN = 100
MISSING_WORDS_FILE = "missing_words.txt"
MISSING_WORDS_MAX_SIZE = 1_048_576  # 1 MB limit


async def _save_missing_word(word: str) -> None:
    """Save word to missing words list."""
    try:
        size = await aiofiles.os.path.getsize(MISSING_WORDS_FILE)
        if size > MISSING_WORDS_MAX_SIZE:  # 1 MB limit
            return
    except FileNotFoundError:
        pass  # File doesn't exist yet, that's OK

    try:
        async with aiofiles.open(MISSING_WORDS_FILE, "a+") as file:
            await file.write(f"{word[:MISSING_WORD_MAXLEN]}\n")  # 100 char limit
    except Exception:
        logging.warning("Failed to write missing word to file")


@router.get("/search", include_in_schema=False)  # pyright: ignore[reportArgumentType]
async def search(
    request: Request, q: str | None = "", limit: int | None = DEFAULT_SEARCH_LIMIT
) -> Response:
    """Return page with search results for query."""

    q = q.strip() if q else ""
    q = q[:100]  # Limit query length to 100 characters
    lim = clamp_search_limit(limit)

    title = PROJECT.NAME
    suggestions: tuple[str, ...] = ()
    if q:
        results, exact, has_more = cached_results(q, exact_match=False, limit=lim)

        # Offer "did you mean" suggestions when nothing at all was found
        if not results:
            suggestions = fuzzy_suggestions(q)

        # If a search word might be missing, log it to a file but
        # only if it is a single word and not a known missing word
        if not exact or not results:
            if re.match(r"^[a-zA-Z]+$", q) and q.lower() not in KNOWN_MISSING_WORDS:
                await _save_missing_word(q)

        title = f"„{q}“ leitarniðurstöður - {PROJECT.NAME}"
    else:
        results = []
        exact = False
        has_more = False

    return TemplateResponse(
        request,
        "result.html",
        {
            "request": request,
            "title": title,
            "q": q,
            "results": [format_item_html(r) for r in results],
            "exact": exact,
            "limit": lim,
            "has_more": has_more,
            "suggestions": suggestions,
        },
    )


@router.get("/item/{w}", include_in_schema=False)  # pyright: ignore[reportArgumentType]
@router.head("/item/{w}", include_in_schema=False)  # pyright: ignore[reportArgumentType]
@cache_response(SEARCH_CACHE_BYTES)
async def item(request: Request, w: str) -> Response:
    """Return page for a single dictionary word definition."""

    results, _, _ = cached_results(w, exact_match=True)
    if not results:
        raise HTTPException(status_code=404, detail="Síða fannst ekki")

    result = results[0]

    # Build plain-text meta description from raw (unformatted) definition
    raw_comp = unpack_definition(result["def"])
    raw_comp = {CAT_TO_NAME[k]: v for k, v in raw_comp.items()}
    desc_parts = []
    for cat, defs in raw_comp.items():
        desc_parts.append(f"({cat}) {', '.join(defs[:3])}")
    meta_description = "; ".join(desc_parts)
    if len(meta_description) > 160:
        meta_description = meta_description[:157] + "..."

    synonyms_list = result.get("synonyms", [])
    synonyms = [{"word": s, "exists": s in all_words_set} for s in synonyms_list]

    antonyms_list = result.get("antonyms", [])
    antonyms = [{"word": a, "exists": a in all_words_set} for a in antonyms_list]

    # Format for HTML display
    html_results = [format_item_html(r) for r in results]

    # Parse HTML-formatted definition into components for display
    comp = unpack_definition(html_results[0]["def"])
    comp = {CAT_TO_NAME[k]: v for k, v in comp.items()}

    return TemplateResponse(
        request,
        "item.html",
        {
            "request": request,
            "title": f"„{w}“ á íslensku - {PROJECT.NAME}",
            "q": w,
            "results": html_results,
            "word": w,
            "comp": comp,
            "synonyms": synonyms,
            "antonyms": antonyms,
            "meta_description": meta_description,
        },
    )


NUM_ORIGINAL_PAGES = 707


@router.get("/page/{n}", include_in_schema=False)  # pyright: ignore[reportArgumentType]
@router.head("/page/{n}", include_in_schema=False)  # pyright: ignore[reportArgumentType]
@cache_response(SMALL_CACHE_BYTES)
async def page(request: Request, n: str) -> Response:
    """Return page for a single dictionary page image."""
    try:
        page_num = int(n)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid page number")
    if page_num < 1 or page_num > NUM_ORIGINAL_PAGES:
        raise HTTPException(status_code=404, detail="Síða fannst ekki")

    pad = page_num - 1

    return TemplateResponse(
        request,
        "page.html",
        {
            "request": request,
            "title": f"Zoëga bls. {page_num} - {PROJECT.NAME}",
            "n": page_num,
            "npad": f"{pad:03}",
        },
    )


@router.get("/files", include_in_schema=False)
@router.head("/files", include_in_schema=False)
@cache_response
async def files(request: Request) -> Response:
    """Page containing download links to data files."""

    sqlite_size = icelandic_human_size(
        f"static/files/{PROJECT.BASE_DATA_FILENAME}.db.zip"
    )
    csv_size = icelandic_human_size(
        f"static/files/{PROJECT.BASE_DATA_FILENAME}.csv.zip"
    )
    json_size = icelandic_human_size(
        f"static/files/{PROJECT.BASE_DATA_FILENAME}.json.zip"
    )
    text_size = icelandic_human_size(
        f"static/files/{PROJECT.BASE_DATA_FILENAME}.txt.zip"
    )
    try:
        pdf_size = icelandic_human_size(
            f"static/files/{PROJECT.BASE_DATA_FILENAME}.pdf"
        )
    except FileNotFoundError:
        pdf_size = "ekki til"

    try:
        apple_dictionary_size = icelandic_human_size(
            f"static/files/{PROJECT.BASE_DATA_FILENAME}.dictionary.zip"
        )
    except FileNotFoundError:
        apple_dictionary_size = "ekki til"

    date_object = datetime.fromisoformat(metadata.get("generation_date", ""))
    formatted_date = date_object.strftime("%d/%m/%Y")

    return TemplateResponse(
        request,
        "files.html",
        {
            "request": request,
            "title": f"Gögn - {PROJECT.NAME}",
            "sqlite_size": sqlite_size,
            "csv_size": csv_size,
            "json_size": json_size,
            "text_size": text_size,
            "pdf_size": pdf_size,
            "apple_dictionary_size": apple_dictionary_size,
            "last_updated": formatted_date,
        },
    )


@router.get("/about", include_in_schema=False)
@router.head("/about", include_in_schema=False)
@cache_response
async def about(request: Request) -> Response:
    """About page."""
    return TemplateResponse(
        request,
        "about.html",
        {
            "request": request,
            "title": f"Um - {PROJECT.NAME}",
            "num_entries": num_entries,
            "num_additions": num_additional_entries,
            "entries_singular": sing_or_plur(num_entries),
            "additions_singular": sing_or_plur(num_additional_entries),
            "additions_percentage": perc(
                num_additional_entries, num_entries, icelandic=True
            ),
        },
    )


@router.get("/zoega", include_in_schema=False)
@router.head("/zoega", include_in_schema=False)
@cache_response
async def zoega(request: Request) -> Response:
    """Page with information about the original 1932 Zoëga dictionary."""
    return TemplateResponse(
        request,
        "zoega.html",
        {
            "request": request,
            "title": f"Orðabók Geirs T. Zoëga - {PROJECT.NAME}",
            "num_additions": num_additional_entries,
        },
    )


@router.get("/english", include_in_schema=False)
@router.head("/english", include_in_schema=False)
async def english_redirect(request: Request) -> Response:
    """Redirect to /english_icelandic_dictionary."""
    return RedirectResponse(url="/english_icelandic_dictionary", status_code=301)


@router.get("/english_icelandic_dictionary", include_in_schema=False)
@router.head("/english_icelandic_dictionary", include_in_schema=False)
@cache_response
async def english(request: Request) -> Response:
    """English page."""
    return TemplateResponse(
        request,
        "english.html",
        {
            "request": request,
            "title": f"{PROJECT.NAME} - {PROJECT.DESCRIPTION_EN}",
            "num_entries": num_entries,
            "num_additions": num_additional_entries,
            "entries_singular": num_entries,
            "additions_singular": num_additional_entries,
            "additions_percentage": perc(num_additional_entries, num_entries),
        },
    )


@router.get("/all", include_in_schema=False)
@router.head("/all", include_in_schema=False)
@cache_response
async def all_entries(request: Request) -> Response:
    """Page with links to all entries."""
    return TemplateResponse(
        request,
        "all.html",
        {
            "request": request,
            "title": f"Öll orðin - {PROJECT.NAME}",
            "num_words": len(all_words),
            "words": all_words,
        },
    )


@router.get("/cat/{category}", include_in_schema=False)  # pyright: ignore[reportArgumentType]
@router.head("/cat/{category}", include_in_schema=False)  # pyright: ignore[reportArgumentType]
@cache_response(SMALL_CACHE_BYTES)
async def cat(request: Request, category: str) -> Response:
    """Page with links to all entries in the given category."""
    entries = CAT2ENTRIES.get(category, [])
    words = [e["word"] for e in entries]
    return TemplateResponse(
        request,
        "cat.html",
        {
            "request": request,
            "title": f"Öll orð í flokknum {category} - {PROJECT.NAME}",
            "words": words,
            "category": category,
        },
    )


@router.get("/capitalized", include_in_schema=False)
@router.head("/capitalized", include_in_schema=False)
@cache_response
async def capitalized(request: Request) -> Response:
    """Page with links to all words that are capitalized."""
    return TemplateResponse(
        request,
        "capitalized.html",
        {
            "request": request,
            "title": f"Hástafir - {PROJECT.NAME}",
            "num_capitalized": num_capitalized_entries,
            "capitalized": capitalized_entries,
        },
    )


@router.get("/original", include_in_schema=False)
@router.head("/original", include_in_schema=False)
@cache_response
async def original(request: Request) -> Response:
    """Page with links to all words that are original."""
    return TemplateResponse(
        request,
        "original.html",
        {
            "request": request,
            "title": f"Upprunaleg orð - {PROJECT.NAME}",
            "num_original": num_original_entries,
            "original": original_entries,
        },
    )


@router.get("/nonascii", include_in_schema=False)
@router.head("/nonascii", include_in_schema=False)
@cache_response
async def nonascii_route(request: Request) -> Response:
    """Page with links to all words that contain non-ASCII characters."""
    return TemplateResponse(
        request,
        "nonascii.html",
        {
            "request": request,
            "title": f"Ekki ASCII - {PROJECT.NAME}",
            "num_nonascii": num_nonascii_entries,
            "nonascii": nonascii_entries,
        },
    )


@router.get("/multiword", include_in_schema=False)
@router.head("/multiword", include_in_schema=False)
@cache_response
async def multiword_route(request: Request) -> Response:
    """Page with links to all entries with more than one word."""
    return TemplateResponse(
        request,
        "multiword.html",
        {
            "request": request,
            "title": f"Fleiri en eitt orð - {PROJECT.NAME}",
            "num_multiword": num_multiword_entries,
            "multiword": multiword_entries,
        },
    )


@router.get("/duplicates", include_in_schema=False)
@router.head("/duplicates", include_in_schema=False)
@cache_response
async def duplicates(request: Request) -> Response:
    """Page with links to all words that are duplicates."""
    return TemplateResponse(
        request,
        "duplicates.html",
        {
            "request": request,
            "title": f"Samstæður - {PROJECT.NAME}",
            "num_duplicates": num_duplicate_entries,
            "duplicates": duplicate_entries,
        },
    )


@router.get("/additions", include_in_schema=False)
@router.head("/additions", include_in_schema=False)
@cache_response
async def additions_page(request: Request) -> Response:
    """Page with links to all words that are additions to the original dictionary."""
    return TemplateResponse(
        request,
        "additions.html",
        {
            "request": request,
            "title": f"Viðbætur - {PROJECT.NAME}",
            "additions": additional_entries,
            "num_additions": num_additional_entries,
            "additions_percentage": perc(num_additional_entries, num_entries),
        },
    )


@router.get("/stats", include_in_schema=False)
@router.head("/stats", include_in_schema=False)
@cache_response
async def stats(request: Request) -> Response:
    """Page with statistics on dictionary entries."""

    wordstats = {}
    for c in CAT2ENTRIES:
        cat = c.rstrip(".")
        wordstats[cat] = {}
        wordstats[cat]["num"] = len(CAT2ENTRIES[c])
        wordstats[cat]["perc"] = perc(wordstats[cat]["num"], num_entries)

    return TemplateResponse(
        request,
        "stats.html",
        {
            "request": request,
            "title": f"Tölfræði - {PROJECT.NAME}",
            "num_entries": num_entries,
            "num_additions": num_additional_entries,
            "perc_additions": perc(num_additional_entries, num_entries),
            "num_original": num_entries - num_additional_entries,
            "perc_original": perc(num_entries - num_additional_entries, num_entries),
            "no_uk_ipa": num_no_uk_ipa_entries,
            "no_us_ipa": num_no_us_ipa_entries,
            "perc_no_uk_ipa": perc(num_no_uk_ipa_entries, num_entries),
            "perc_no_us_ipa": perc(num_no_us_ipa_entries, num_entries),
            "no_page": num_no_page_entries,
            "perc_no_page": perc(num_no_page_entries, num_entries),
            "num_capitalized": num_capitalized_entries,
            "perc_capitalized": perc(num_capitalized_entries, num_entries),
            "num_nonascii": num_nonascii_entries,
            "perc_nonascii": perc(num_nonascii_entries, num_entries),
            "num_multiword": num_multiword_entries,
            "perc_multiword": perc(num_multiword_entries, num_entries),
            "num_duplicates": num_duplicate_entries,
            "perc_duplicates": perc(num_duplicate_entries, num_entries),
            "wordstats": wordstats,
        },
    )


@router.get("/random", include_in_schema=False)
@router.head("/random", include_in_schema=False)
async def random_route(request: Request) -> Response:
    """Redirect to a random entry."""
    word = random.choice(all_words)
    url = f"/item/{word}"
    headers = {
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0",
    }
    return RedirectResponse(url=url, status_code=302, headers=headers)


@router.get("/sitemap.xml", include_in_schema=False)
@router.head("/sitemap.xml", include_in_schema=False)
@cache_response
async def sitemap(request: Request) -> Response:
    return TemplateResponse(
        request,
        "sitemap.xml",
        {"request": request, "words": all_words},
        media_type="application/xml",
    )
