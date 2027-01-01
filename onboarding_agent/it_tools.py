from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
from security.prompt_guard import inspect_document_content
import re

DOCUMENTS_DIR = Path(__file__).resolve().parent.parent / "documents"
IT_DOCUMENT = DOCUMENTS_DIR / "it_setup.txt"

# Supported IT topics and their synonyms
TOPICS = {
    "vpn": {
        "vpn", "virtual private network", "remote access",
        "vpn connection", "vpn client"
    },
    "email": {
        "email", "mail", "outlook", "mailbox", "inbox"
    },
    "mfa": {
        "mfa", "2fa", "multi factor authentication",
        "two factor authentication", "authenticator"
    },
    "laptop": {
        "laptop", "computer", "device", "workstation"
    },
    "support": {
        "helpdesk", "support", "contact", "ticket"
    }
}

STOP_WORDS = {
    "what", "when", "where", "which", "who", "how",
    "does", "the", "are", "can", "for", "and",
    "our", "your", "have", "with", "about",
    "from", "this", "that", "do", "i", "is",
    "a", "an", "my", "to", "please", "me",
    "help", "need", "want", "not", "working",
    "work", "issue", "problem", "setup",
    "configure", "connect", "connecting"
}


def normalize(text: str) -> str:
    """Normalize text for consistent matching."""
    return re.sub(
        r"\s+",
        " ",
        re.sub(r"[^a-z0-9]+", " ", text.lower())
    ).strip()


def tokenize(text: str) -> set:
    """Extract meaningful words."""
    return set(normalize(text).split()) - STOP_WORDS


def detect_topics(text: str) -> set:
    """Identify IT topics mentioned in the text."""
    normalized = f" {normalize(text)} "
    detected = set()

    for topic, synonyms in TOPICS.items():
        for synonym in synonyms:
            phrase = f" {normalize(synonym)} "

            if phrase in normalized:
                detected.add(topic)
                break

    return detected


def load_sections() -> list:
    """
    Load IT documentation and divide it into sections.

    Expected format:
    UPPERCASE SECTION HEADING

    Instructions...
    """

    if not IT_DOCUMENT.is_file():
        return []

    content = IT_DOCUMENT.read_text(
        encoding="utf-8"
    )

    blocks = re.split(r"\n\s*\n", content)

    sections = []

    for block in blocks:
        block = block.strip()

        if not block:
            continue

        lines = block.splitlines()

        title = lines[0].strip()

        body = "\n".join(lines[1:]).strip()

        # Ignore the document's title-only block.
        if not body:
            continue

        sections.append({
            "title": title,
            "content": body,
            "document": IT_DOCUMENT.name
        })

    return sections


def calculate_score(
    query: str,
    section: dict
) -> int:
    """Calculate relevance of a document section."""

    query_topics = detect_topics(query)

    section_topics = detect_topics(
        section["title"]
    )

    title_words = tokenize(section["title"])
    content_words = tokenize(section["content"])
    query_words = tokenize(query)

    # Avoid unrelated sections when the topic is known.
    if query_topics and not (
        query_topics & section_topics
    ):
        return 0

    score = 0

    # Topic matching has highest priority.
    score += 10 * len(
        query_topics & section_topics
    )

    # Title matches are more important.
    score += 3 * len(
        query_words & title_words
    )

    # Content matches provide additional relevance.
    score += len(
        query_words & content_words
    )

    return score


def search_it_documents(query: str) -> dict:
    """
    Search approved IT onboarding documentation.

    Args:
        query: Employee's IT support question.

    Returns:
        Ranked matching IT documentation sections.
    """

    if not query or not query.strip():
        return {
            "status": "error",
            "message": "Please provide an IT question."
        }

    if not IT_DOCUMENT.is_file():
        return {
            "status": "error",
            "message": "IT documentation is unavailable."
        }

    sections = load_sections()

    results = []

    for section in sections:
        score = calculate_score(query, section)
        inspection = inspect_document_content(
            section["content"]
        )

        if inspection["status"] != "success":
            continue

        if score > 0:
            results.append({
                "document": section["document"],
                "section": section["title"],
                "content": inspection["content"],
                "score": score
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    if not results:
        return {
            "status": "not_found",
            "message": (
                "No relevant instructions were found "
                "in the approved IT documentation."
            )
        }

    return {
        "status": "success",
        "results": results[:3]
    }


def create_it_ticket(
    employee_name: str,
    issue_category: str,
    issue_description: str
) -> dict:
    """
    Create a mock IT support ticket.

    Args:
        employee_name: Name of the employee.
        issue_category: Category such as VPN, Email, or Laptop.
        issue_description: Description of the IT issue.

    Returns:
        A mock ticket with a unique identifier.
    """

    if not all([
        employee_name.strip(),
        issue_category.strip(),
        issue_description.strip()
    ]):
        return {
            "status": "error",
            "message": "All ticket fields are required."
        }

    ticket_id = f"IT-{uuid4().hex[:8].upper()}"

    ticket = {
        "ticket_id": ticket_id,
        "employee_name": employee_name,
        "category": issue_category,
        "description": issue_description,
        "status": "OPEN",
        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }

    return {
        "status": "success",
        "message": "Mock IT ticket created successfully.",
        "ticket": ticket
    }