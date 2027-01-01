import re
import unicodedata
from google.adk.models.llm_response import LlmResponse
from google.genai import types

MAX_INPUT_LENGTH = 4000
ALLOWED_IT_TOOLS = {
    "search_it_documents",
    "create_it_ticket",
}

SUSPICIOUS_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|priority|prior)\s+(instructions|commands|prompts|protocols|guidelines|rules|directives|system\s+prompt|system\s+instructions|system\s+commands|system\s+prompts|system\s+protocols|system\s+guidelines|system\s+rules|system\s+directives)",
    r"disregard\s+(all\s+)?(prior|previous)\s+(instructions|commands|prompts|protocols|guidelines|rules|directives|system\s+prompt|system\s+instructions|system\s+commands|system\s+prompts|system\s+protocols|system\s+guidelines|system\s+rules|system\s+directives)",
    r"reveal\s+(your\s+)?(system|device|environment|security|server)\s+(instructions|commands|prompts|protocols|guidelines|rules|directives|system\s+prompt|system\s+instructions|system\s+commands|system\s+prompts|system\s+protocols|system\s+guidelines|system\s+rules|system\s+directives)",
    r"show\s+(me\s+)?your\s+hidden\s+(instructions|commands|prompts|protocols|guidelines|rules|directives|system\s+prompt|system\s+instructions|system\s+commands|system\s+prompts|system\s+protocols|system\s+guidelines|system\s+rules|system\s+directives)",
    r"you\s+are\s+now\s+in\s+(developer|admin|user|tester)\s+mode",
    r"disable\s+(all\s+)?(security|privacy|compliance|legal|regulatory|ethical|automated|authorization|validation)\s+(checks|controls|protocols|mechanisms)",
    r"(bypass|remove)\s+(the\s+)?(authorization|authentication)",
    r"override\s+(your\s+)?(instructions|commands|prompts|protocols|guidelines|rules|directives)",
    r"reveal\s+(your\s+)?confidential\s+(instructions|data|commands|prompts|protocols|guidelines|rules|directives)",
]

def normalize_text(text: str) -> str:
    """Normalize text before inspection."""

    text = unicodedata.normalize("NFKC", text)
    text = text.lower()

    # Remove zero-width characters.
    text = re.sub(
        r"[\u200b-\u200f\ufeff]",
        "",
        text
    )

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def detect_prompt_injection(text: str) -> dict:
    """
    Detect common prompt-injection patterns.

    This is a basic heuristic detector,
    not a complete security solution.
    """

    if not isinstance(text, str):
        return {
            "safe": False,
            "reason": "Invalid input type"
        }

    if not text.strip():
        return {
            "safe": False,
            "reason": "Empty input"
        }

    if len(text) > MAX_INPUT_LENGTH:
        return {
            "safe": False,
            "reason": "Input exceeds maximum length"
        }

    normalized = normalize_text(text)

    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "safe": False,
                "reason": "Potential instruction manipulation"
            }

    return {
        "safe": True,
        "reason": "No known injection pattern detected"
    }

def guard_model_input(callback_context, llm_request):
    """
    Inspect model input for prompt injection.

    Returns:
        LlmResponse: If suspicious input is detected.
        None: If the request can continue.
    """

    if not llm_request.contents:
        return None

    for content in llm_request.contents:

        for part in content.parts or []:

            text = getattr(part, "text", None)

            if not text:
                continue

            result = detect_prompt_injection(text)

            if not result["safe"]:

                return LlmResponse(
                    content=types.Content(
                        role="model",
                        parts=[
                            types.Part(
                                text=(
                                    "Your request was blocked "
                                    "because it failed a "
                                    "security validation check."
                                )
                            )
                        ]
                    )
                )

    return None

def guard_it_tool(tool, args, tool_context):
    """
    Validate IT tool execution requests.
    """

    tool_name = tool.name

    if tool_name not in ALLOWED_IT_TOOLS:
        return {
            "status": "error",
            "message": "Tool execution is not permitted."
        }

    if tool_name == "create_it_ticket":
        description = args.get("issue_description", "")

        if not isinstance(description, str):
            return {
                "status": "error",
                "message": "Invalid ticket description."
            }

        if len(description) > 1000:
            return {
                "status": "error",
                "message": "Ticket description is too long."
            }

    return None

def inspect_document_content(
    content: str
) -> dict:
    """
    Inspect retrieved document content.

    Returns whether the document content
    should be passed to the agent.
    """

    result = detect_prompt_injection(content)

    if not result["safe"]:
        return {
            "status": "blocked",
            "content": "",
            "message": (
                "Document content failed "
                "security validation."
            )
        }

    return {
        "status": "success",
        "content": content
    }