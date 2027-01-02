from pathlib import Path
from security.prompt_guard import inspect_document_content
import re

DOCUMENTS_DIR = Path(__file__).resolve().parent.parent / "documents"

ALLOWED_DOCUMENTS = {
    "leave_policy.txt",
    "employee_handbook.txt",
    "onboarding_checklist.txt",
    "hr_policy.txt",
    "it_setup.txt",
}


def search_hr_documents(query: str) -> dict:
    """
    Search approved HR documents for information relevant
    to an employee's question.

    Args:
        query: The employee's HR-related question.

    Returns:
        A dictionary containing matching document excerpts.
    """

    if not query or not query.strip():
        return {
            "status": "error",
            "message": "Please provide a question.",
        }

    # Convert query into searchable words.
    stop_words = {
        "what", "when", "where", "which", "who",
        "how", "does", "the", "are", "can", "for",
        "and", "our", "your", "have", "with",
        "about", "from", "this", "that", "many",
        "much", "days", "do", "i", "is", "a", "an",
    }

    query_words = set(
        re.findall(r"[a-z0-9]+", query.lower())
    ) - stop_words

    if not query_words:
        return {
            "status": "not_found",
            "message": "Please ask a more specific HR question.",
        }

    results = []

    for filename in sorted(ALLOWED_DOCUMENTS):
        file_path = DOCUMENTS_DIR / filename

        if not file_path.is_file():
            continue

        content = file_path.read_text(encoding="utf-8")

        # Split into paragraphs for retrieval.
        paragraphs = re.split(
            r"\n\s*\n",
            content,
        )

        for paragraph in paragraphs:
            paragraph_words = set(
                re.findall(
                    r"[a-z0-9]+",
                    paragraph.lower(),
                )
            )

            score = len(
                query_words.intersection(paragraph_words)
            )
            inspection = inspect_document_content(
                paragraph.strip()
            )
    
            if inspection["status"] != "success":
                continue
            if score > 0:
                results.append({
                    "document": filename,
                    "content": inspection["content"],
                    "score": score,
                })

    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    if not results:
        return {
            "status": "not_found",
            "message": (
                "No matching information was found "
                "in the approved HR documents."
            ),
        }

    return {
        "status": "success",
        "results": results[:5],
    }