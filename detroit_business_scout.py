"""
Detroit Business Scout
----------------------
Type a business idea and a Detroit neighborhood, for example:
    python detroit_business_scout.py "coffee shop in Midtown Detroit"

The script then:
  1. SEARCH   - asks Tavily for local competitors, Detroit permit pages, and Michigan
                state license pages (LARA)
  2. EXTRACT  - asks Tavily to read the top permit pages and pull out the relevant parts
  3. WRITE    - sends everything to Claude, which writes a one-page brief
  4. SAVE     - prints the brief and saves it as Markdown and as a clean HTML page

Setup (once):
    pip install anthropic tavily-python
    export TAVILY_API_KEY=tvly-...        # from app.tavily.com
    export ANTHROPIC_API_KEY=sk-ant-...   # from platform.claude.com
"""

import html
import os
import re
import sys

import anthropic
from tavily import TavilyClient

MODEL = "claude-opus-5-5"


# ---------------------------------------------------------------------------
# Step 0: read what the user typed
# ---------------------------------------------------------------------------
def get_idea() -> str:
    if len(sys.argv) > 1:
        return " ".join(sys.argv[1:]).strip()
    return input("What business and where? (e.g. 'coffee shop in Midtown Detroit'): ").strip()


# ---------------------------------------------------------------------------
# Step 1: SEARCH - Tavily finds competitors and permit pages
# ---------------------------------------------------------------------------
def find_competitors(tavily: TavilyClient, idea: str) -> list[dict]:
    """Search the web for existing businesses like this one nearby."""
    results = tavily.search(
        query=f"best {idea} - existing local businesses, names, addresses, reviews",
        max_results=8,
        search_depth="advanced",
        country="united states",
    )
    return results.get("results", [])


def find_permit_pages(tavily: TavilyClient, idea: str) -> list[dict]:
    """Search for the permits and licenses Detroit requires, preferring official city pages."""
    results = tavily.search(
        query=f"City of Detroit business license and permits required to open a {idea}",
        max_results=6,
        search_depth="advanced",
        include_domains=["detroitmi.gov", "michigan.gov"],
        include_domains_mode="prefer",  # favour official sites, but still allow others
    )
    return results.get("results", [])


def find_state_license_pages(tavily: TavilyClient, idea: str) -> list[dict]:
    """Search Michigan's licensing department (LARA) for state occupational licenses,
    e.g. barber, cosmetology or food licenses that the city pages may not mention."""
    results = tavily.search(
        query=f"Michigan LARA state occupational license required to open a {idea}",
        max_results=4,
        search_depth="advanced",
        include_domains=["michigan.gov"],  # official State of Michigan pages only
    )
    return results.get("results", [])


# ---------------------------------------------------------------------------
# Step 2: EXTRACT - Tavily reads the top permit pages in full
# ---------------------------------------------------------------------------
def read_permit_pages(tavily: TavilyClient, idea: str, pages: list[dict],
                      state_pages: list[dict]) -> list[dict]:
    """Pull the most relevant passages out of the top 3 city pages and top 2 state pages."""
    urls = list(dict.fromkeys(p["url"] for p in pages[:3] + state_pages[:2]))
    if not urls:
        return []
    extracted = tavily.extract(
        urls=urls,
        query=f"permits, licenses, inspections and fees needed to open a {idea}",
        chunks_per_source=3,  # only the 3 most relevant passages per page
    )
    return extracted.get("results", [])


# ---------------------------------------------------------------------------
# Step 3: WRITE - Claude turns the research into a one-page brief
# ---------------------------------------------------------------------------
def format_research(competitors, permit_pages, state_pages, permit_details) -> str:
    """Put all the research into one block of text Claude can read."""
    lines = ["## Competitor search results"]
    for r in competitors:
        lines.append(f"- {r['title']} ({r['url']})\n  {r.get('content', '')}")

    lines.append("\n## Permit / license search results")
    for r in permit_pages:
        lines.append(f"- {r['title']} ({r['url']})\n  {r.get('content', '')}")

    lines.append("\n## Michigan state license search results (LARA)")
    for r in state_pages:
        lines.append(f"- {r['title']} ({r['url']})\n  {r.get('content', '')}")

    lines.append("\n## Passages read from the top permit pages")
    for r in permit_details:
        lines.append(f"### {r['url']}\n{r.get('raw_content', '')}")
    return "\n".join(lines)


SYSTEM_PROMPT = """You are a small-business advisor for Detroit entrepreneurs.
Write a one-page brief (about 350-450 words) in Markdown with exactly these sections:

# Detroit Business Scout: <business> in <neighborhood>
## Local competitors
3-6 real businesses from the research, one line each: name - what they offer - why they matter.
## Permits and licenses needed
A checklist of the Detroit/Michigan permits, licenses and inspections this business likely needs,
with the agency that issues each. Cite the source URL in brackets after each item.
## 2 ideas to stand out
Two specific, practical ideas based on gaps you see in the competitors.
## Next step
One sentence on what to do first.

Include any State of Michigan occupational licenses (issued by LARA) found in the research, naming
LARA and the specific board or bureau as the issuing agency.

Use only the research provided for competitor names and permit names. If something is not in the
research, say "verify with the City of Detroit" (for city items) or "verify with Michigan LARA"
(for state licenses) rather than guessing. Do not invent addresses."""


def write_brief(client: anthropic.Anthropic, idea: str, research: str) -> str:
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        output_config={"effort": "medium"},
        # If Claude's safety check declines, the API retries on a fallback model automatically.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{
            "role": "user",
            "content": f"Business idea: {idea}\n\nResearch:\n{research}",
        }],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined to write this brief. Try rephrasing the idea.")
    return "".join(block.text for block in response.content if block.type == "text")


# ---------------------------------------------------------------------------
# Step 4: SAVE - print the brief and save it to a file
# ---------------------------------------------------------------------------
def inline_html(text: str) -> str:
    """Escape text, then turn **bold**, [label](url) and [url] into HTML."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank">\1</a>', text)
    text = re.sub(r"\[(https?://[^\]\s]+)\]",
                  lambda m: f'<a href="{m.group(1)}" target="_blank">source</a>', text)
    return text


def brief_to_html(brief: str) -> str:
    """Turn the Markdown brief into one clean, self-contained HTML page."""
    body, in_list, title = [], False, "Detroit Business Scout"
    for raw in brief.splitlines():
        line = raw.strip()
        is_item = line.startswith(("- ", "* ")) or re.match(r"^\d+\.\s", line)
        if in_list and not is_item:
            body.append("</ul>")
            in_list = False
        if not line:
            continue
        if line.startswith("# "):
            title = line[2:].strip()
            body.append(f"<h1>{inline_html(title)}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{inline_html(line[3:])}</h2>")
        elif line.startswith("### "):
            body.append(f"<h3>{inline_html(line[4:])}</h3>")
        elif is_item:
            if not in_list:
                body.append("<ul>")
                in_list = True
            item = re.sub(r"^(?:[-*]|\d+\.)\s+(\[[ xX]\]\s+)?", "", line)
            body.append(f"<li>{inline_html(item)}</li>")
        else:
            body.append(f"<p>{inline_html(line)}</p>")
    if in_list:
        body.append("</ul>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
  body {{ margin: 0; background: #f4f5f7; color: #1d2433;
         font: 17px/1.6 -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
  main {{ max-width: 760px; margin: 40px auto; background: #fff; padding: 44px 52px;
          border-radius: 14px; box-shadow: 0 2px 18px rgba(0,0,0,.07); }}
  .tag {{ color: #2f6f4f; font-weight: 600; font-size: 13px; letter-spacing: .08em;
          text-transform: uppercase; }}
  h1 {{ font-size: 30px; line-height: 1.25; margin: 6px 0 24px; }}
  h2 {{ font-size: 20px; margin: 30px 0 10px; padding-bottom: 6px; border-bottom: 2px solid #e6e8ec; }}
  ul {{ padding-left: 22px; margin: 0; }}
  li {{ margin: 6px 0; }}
  a {{ color: #2f6f4f; }}
  footer {{ margin-top: 32px; color: #6b7280; font-size: 13px; }}
  @media print {{ body {{ background: #fff; }} main {{ box-shadow: none; margin: 0; }} }}
</style>
</head>
<body>
<main>
<div class="tag">Detroit Business Scout</div>
{chr(10).join(body)}
<footer>Research by Tavily search and extract. Brief written by Claude.
Always confirm permit requirements with the City of Detroit.</footer>
</main>
</body>
</html>
"""


def save_brief(idea: str, brief: str) -> tuple[str, str]:
    slug = re.sub(r"[^a-z0-9]+", "-", idea.lower()).strip("-")[:60]
    md_file, html_file = f"brief-{slug}.md", f"brief-{slug}.html"
    with open(md_file, "w", encoding="utf-8") as f:
        f.write(brief)
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(brief_to_html(brief))
    return md_file, html_file


def main() -> None:
    idea = get_idea()
    if not idea:
        sys.exit("Please type a business idea, e.g. 'coffee shop in Midtown Detroit'.")

    missing = [k for k in ("TAVILY_API_KEY", "ANTHROPIC_API_KEY") if not os.environ.get(k)]
    if missing:
        sys.exit(f"Missing {' and '.join(missing)}. Set it with: export NAME=your-key")

    # Keys come only from environment variables - never write them into this file.
    tavily = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    claude = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    print(f"\nScouting: {idea}\n")

    print("Step 1/4  Searching for local competitors...")
    competitors = find_competitors(tavily, idea)
    print(f"          found {len(competitors)} results")

    print("Step 1/4  Searching for Detroit permits and licenses...")
    permit_pages = find_permit_pages(tavily, idea)
    print(f"          found {len(permit_pages)} results")

    print("Step 1/4  Searching for Michigan state licenses (LARA)...")
    state_pages = find_state_license_pages(tavily, idea)
    print(f"          found {len(state_pages)} results")

    print("Step 2/4  Reading the top permit pages...")
    permit_details = read_permit_pages(tavily, idea, permit_pages, state_pages)
    print(f"          read {len(permit_details)} pages")

    print("Step 3/4  Claude is writing your brief...\n")
    research = format_research(competitors, permit_pages, state_pages, permit_details)
    brief = write_brief(claude, idea, research)

    print("=" * 70)
    print(brief)
    print("=" * 70)

    md_file, html_file = save_brief(idea, brief)
    print(f"\nStep 4/4  Saved to {md_file} and {html_file} (open the .html file for the demo)")


if __name__ == "__main__":
    try:
        main()
    except anthropic.AuthenticationError:
        sys.exit("Claude API key missing or wrong: set ANTHROPIC_API_KEY.")
    except anthropic.APIStatusError as e:
        sys.exit(f"Claude API error ({e.status_code}): {e.message}")
    except anthropic.APIConnectionError:
        sys.exit("Could not reach the Claude API. Check your internet connection.")
