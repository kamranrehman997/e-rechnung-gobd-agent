import sys
from pathlib import Path

from anthropic import Anthropic

from reconcile import reconcile

MODEL = "claude-haiku-5-5"

SYSTEM_PROMPT = """You explain invoice check results to an accountant at a German company.
You receive a status, a reason, and a suggested action, all produced by deterministic code.
Rules:
- Do not change the status, the amounts, or the action.
- Do not calculate anything new.
- Do not give tax advice.
- Write 2 to 3 short sentences in plain English."""


def explain(result: dict) -> str:
    """Ask Claude to explain a reconciliation result. Claude does not decide anything."""
    # Anthropic() reads ANTHROPIC_API_KEY from the environment automatically
    client = Anthropic()
    message = client.messages.create(
        model=MODEL,
        max_tokens=300,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"Status: {result['status']}\nReason: {result['reason']}\nAction: {result['action']}",
        }],
    )
    return message.content[0].text


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 src/explain_result.py <invoice-file>")
        sys.exit(1)

    result = reconcile(Path(sys.argv[1]))
    print(f"Status:   {result['status']}")
    print(f"Reason:   {result['reason']}")
    print(f"Action:   {result['action']}")
    print()
    print("Explanation:")
    print(explain(result))
