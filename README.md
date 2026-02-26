# Meet Jargon

A local tool that reads meeting transcripts or notes and generates a glossary of
technical terms with college-level definitions, powered by the Claude API.

## Setup

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. Add your Anthropic API key**

```bash
cp .env.example .env
# Edit .env and replace "your_api_key_here" with your actual key
```

Get a key at https://console.anthropic.com

**3. Launch the app**

```bash
streamlit run app.py
```

The tool opens automatically in your browser at `http://localhost:8501`.

---

## Usage

1. **Upload** a transcript file or paste text directly into the app
   - Supported formats: `.txt`, `.vtt` (WebVTT), `.srt`, `.docx`
   - Google Meet saves transcripts as `.txt` or `.docx` in Google Drive
2. **Add context** (optional) — describe the domain so Claude focuses on the right terms
   - e.g. *"This is a demo of a Kubernetes-based CI/CD platform"*
3. **Click Analyze** — Claude identifies technical terms and writes definitions
4. **Browse the glossary** — click any term to highlight it in the transcript panel
5. **Copy as Markdown** — export the full glossary to paste elsewhere

---

## Supported Input Formats

| Format | Source |
|--------|--------|
| `.txt` | Google Meet transcript download |
| `.vtt` | WebVTT captions (Google Meet, Zoom) |
| `.srt` | SubRip captions |
| `.docx` | Google Doc export from Drive |
| Paste | Any copied text or notes |
