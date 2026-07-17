# AI Profile Builder

An AI-powered multi-step workflow that generates structured public profiles for individuals using live web search, LLM-based extraction, conflict detection, and source attribution.

Unlike a single-prompt solution, this project implements a complete retrieval and extraction pipeline that plans targeted searches, gathers public information, extracts structured facts, detects conflicting data, and produces a final Markdown profile.

Built with Python, Tavily Search API, and Groq's Llama 3.3 70B.

---

## Features

* Multi-step AI workflow
* Tool calling using Tavily Search API
* Section-specific search and retrieval
* Structured JSON extraction using Groq
* Source attribution for every extracted fact
* Conflict detection for inconsistent information
* Automatic Markdown profile generation
* Graceful handling of missing information
* Logging and error tracking
* Modular and extensible architecture

---

## Architecture

```text
                 Name + Context
                        │
                        ▼
          1. PLANNER (search_agent.plan_queries)
                        │
                        ▼
          2. RETRIEVER (Tavily Search)
                        │
                        ▼
          3. EXTRACTOR (Groq Llama 3.3)
                        │
                        ▼
          4. CONFLICT CHECKER
                        │
                        ▼
          5. FORMATTER
                        │
                        ▼
             Markdown Profile Output
```

---

## How It Works

This project follows a five-step pipeline, where each component is responsible for a single task.

### 1. Planner

* Accepts a person's name and contextual information.
* Generates targeted search queries for each profile section.

Examples:

* Basic Details
* Biography
* Career Timeline
* Education
* Interests
* Net Worth
* Recent News

Instead of issuing a single broad query, the planner creates one query per section to improve retrieval quality.

---

### 2. Retriever

Uses the Tavily Search API to:

* Execute section-specific queries.
* Retrieve relevant web pages.
* Collect URLs and content snippets.

Example:

```python
"Satya Nadella education"
"Satya Nadella net worth"
"Satya Nadella recent news"
```

---

### 3. Extractor

Uses Groq's Llama 3.3 70B in JSON mode to extract only the requested facts.

Rules enforced:

* Use only retrieved sources.
* Never use model memory.
* Return valid JSON.
* Attach a source URL to every fact.
* Return `"Not publicly available"` when data is unavailable.
* Preserve multiple values when sources disagree.

Example:

```json
{
  "field": "net_worth",
  "value": "$1.2 Billion",
  "source_url": "https://example.com"
}
```

---

### 4. Conflict Checker

Identifies fields with multiple values across sources.

Example:

```text
Net Worth

Source A: $800M
Source B: $1.2B
Source C: $950M
```

Rather than silently selecting one value, all conflicting entries are preserved and flagged.

---

### 5. Formatter

Generates the final Markdown report in the required format.

Generated sections include:

* Executive Summary
* Basic Details
* Biography
* Career Timeline
* Education
* Interests
* Estimated Net Worth
* Recent News
* References

---

## Why This Is an AI Workflow

This project intentionally avoids a "single prompt" approach.

| Capability              | Implementation                  |
| ----------------------- | ------------------------------- |
| Tool Calling            | Tavily Search API               |
| Multi-Step Workflow     | Planner → Retriever → Extractor |
| Structured Output       | JSON Mode                       |
| Conflict Handling       | Dedicated Conflict Agent        |
| Missing Data Handling   | Explicit fallback values        |
| Logging                 | `run.log`                       |
| Error Handling          | `try/except` blocks             |
| Final Report Generation | Markdown Formatter              |

---

## Tech Stack

| Technology    | Purpose                |
| ------------- | ---------------------- |
| Python 3.x    | Core application       |
| Tavily API    | Web retrieval          |
| Groq API      | LLM inference          |
| Llama 3.3 70B | Structured extraction  |
| dotenv        | Environment management |
| logging       | Runtime monitoring     |
| JSON          | Structured outputs     |

---

## Project Structure

```text
ai-profile-builder/
│
├── main.py
│
├── agents/
│   ├── search_agent.py
│   ├── extraction_agent.py
│   ├── conflict_agent.py
│   └── formatter.py
│
├── utils/
│   └── logger.py
│
├── sample_output/
│   └── satya_nadella_profile.md
│
├── docs/
│   └── architecture.png
│
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
└── LICENSE
```

---

## Setup

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/ai-profile-builder.git

cd ai-profile-builder
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Obtain API Keys

#### Tavily

* https://app.tavily.com
* Free tier available.

#### Groq

* https://console.groq.com
* Free tier available.

---

### 4. Configure Environment Variables

Create a `.env` file:

```env
TAVILY_API_KEY=your_key_here
GROQ_API_KEY=your_key_here
```

---

## Running the Project

```bash
python main.py --name "Satya Nadella" --context "CEO of Microsoft"
```

Another example:

```bash
python main.py --name "Indra Nooyi" --context "Former CEO of PepsiCo"
```

The application will generate:

```text
profile_output.md
```

---

## Example Output

```text
# PROFILE: SATYA NADELLA

## Executive Summary

Satya Nadella is an Indian-American business executive serving
as Chairman and CEO of Microsoft...

## Basic Details

- Full Name: Satya Narayana Nadella
- Nationality: Indian-American

...

## References

- https://example1.com
- https://example2.com
```

---

## License

This project is released under the MIT License.

---

## Author

**Rahul Reddy**

* B.Tech CSE (AI & ML), Woxsen University
* President, Jashn Cultural Club
* Passionate about AI Engineering, Machine Learning, and Data Science

---

> *Note: This project compiles information exclusively from publicly available sources. Fields marked "Not publicly available" indicate that no supporting evidence was retrieved. Fields marked with ⚠️ indicate conflicting information across sources.*
