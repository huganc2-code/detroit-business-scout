<div align="center" markdown="1">

# 🏙️ Detroit Business Scout

**Thinking about opening a business in Detroit? Get a one-page neighborhood brief in about a minute.**

Type a business idea and a neighborhood. Detroit Business Scout finds the local competition, the city and state permits you'll likely need, and two ways to stand out.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Claude](https://img.shields.io/badge/Written%20by-Claude-D97757)
![Tavily](https://img.shields.io/badge/Research%20by-Tavily-2f6f4f)
![Made in Detroit](https://img.shields.io/badge/Made%20in-Detroit-1d2433)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow)

**[👉 See a sample brief: Barbershop in Corktown](https://huganc2-code.github.io/detroit-business-scout/examples/barbershop-in-corktown.html)**

</div>

---

## ✨ What you get

Every brief fits on one page and has four parts:

| Section | What it tells you |
|---|---|
| 🏪 **Local competitors** | 3–6 real businesses nearby, what they offer, and why they matter |
| 📋 **Permits and licenses** | A checklist of City of Detroit and Michigan (LARA) permits, with the agency and a source link for each |
| 💡 **2 ideas to stand out** | Practical ideas based on gaps in the local competition |
| 👣 **Next step** | The one thing to do first |

You get the brief as a **Markdown file** and as a **clean web page** you can print or share.

## ⚙️ How it works

```mermaid
flowchart LR
    A["You type:<br/>coffee shop in Midtown"] --> B["🔎 Search<br/>Tavily finds competitors,<br/>city permits, state licenses"]
    B --> C["📖 Read<br/>Tavily pulls the key parts<br/>of the official permit pages"]
    C --> D["✍️ Write<br/>Claude turns the research<br/>into a one-page brief"]
    D --> E["💾 Save<br/>.md file + .html page"]
```

Claude only uses business and permit names found in the research. If something isn't confirmed, the brief says "verify with the City of Detroit" or "verify with Michigan LARA" instead of guessing.

## 🚀 Try it yourself

**1. Get the code and install it**

```bash
git clone https://github.com/huganc2-code/detroit-business-scout.git
cd detroit-business-scout
pip install -r requirements.txt
```

**2. Add your two API keys** (free to sign up)

- Tavily key from [app.tavily.com](https://app.tavily.com)
- Claude key from [platform.claude.com](https://platform.claude.com)

```bash
export TAVILY_API_KEY=your-tavily-key
export ANTHROPIC_API_KEY=your-claude-key
```

> 🔒 Keys stay on your computer. Never paste them into the code or commit them.

**3. Run it**

```bash
python detroit_business_scout.py "coffee shop in Midtown Detroit"
```

Open the `.html` file it creates to see your brief.

## 🗺️ Ideas to try

- `"barbershop in Corktown"`
- `"food truck in Eastern Market"`
- `"daycare in Jefferson Chalmers"`
- `"fitness studio in New Center"`

## 📁 What's in this repo

| File | What it is |
|---|---|
| `detroit_business_scout.py` | The whole app, in one file |
| `requirements.txt` | The two Python packages it needs |
| `examples/` | Sample briefs |
| `LICENSE` | MIT License: free to use, change, and share |

## ⚠️ Good to know

Detroit Business Scout is a research starting point, not legal advice. Permit rules change, so always confirm requirements with the [City of Detroit](https://detroitmi.gov) and [Michigan LARA](https://www.michigan.gov/lara) before you open.

## 📄 License

Released under the [MIT License](LICENSE). You're free to use, change, and share it, as long as the copyright notice stays with it.

## 👋 About

Built by **Jeffrey Hugan** at the Claude Community × Tavily Build Day in Detroit, December 2026.

Questions, ideas, or want to help? [Open an issue](https://github.com/huganc2-code/detroit-business-scout/issues).
