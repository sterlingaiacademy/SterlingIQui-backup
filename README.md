# BizMath Mentor — Real-World Business Math Chatbot

A Python (Flask) hybrid chatbot built for **Business & Management degree teachers and students** (BBA / BCom / MBA). When a student types any mathematics topic, the chatbot explains where it is used in real-life business, provides concrete corporate applications, a worked numerical mini case study, career roles, and a faculty classroom discussion prompt.

## Features

- **Works Offline Out-of-the-Box**: Includes 28 curated Business & Management math modules across 5 syllabus areas (Calculus & Optimization, Financial Mathematics, Statistics & Business Analytics, Linear Algebra & Operations Research, Decision Science & Game Theory) with smart natural-language and typo-tolerant matching.
- **Hybrid AI Support (Optional)**: Add a Google Gemini or OpenAI API key (via `.env` or directly in the **AI Settings** modal) to answer *any* custom math topic or industry-specific question.
- **Built for Faculty & Students**:
  - Audience level selector (**BBA / Undergraduate**, **MBA / Executive Strategy**, **Quick Managerial Intuition**)
  - Searchable syllabus topic sidebar
  - One-click **Copy Lesson Card** & **Export Notes** (`.md`) for slides or LMS handouts

## Quick Start

1. **Activate the virtual environment** (already created in `.venv`):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
   *(Or create one fresh with `python -m venv .venv` and `pip install -r requirements.txt`.)*

2. **Run the Flask web app**:
   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```

3. **Open in your browser**:
   Visit `http://127.0.0.1:5000`

## Enabling Optional AI Mode

- **In the Web UI**: Click **AI Settings** in the bottom-left sidebar, choose **Google Gemini** or **OpenAI**, and paste your API key.
- **Or via `.env`**: Copy `.env.example` to `.env` and set `GEMINI_API_KEY` or `OPENAI_API_KEY`.

## Customizing the Syllabus

To add or edit offline topics for your specific course syllabus, edit the `TOPICS` list in `knowledge_base.py`.
