# YouTube Knowledge Mapper

YouTube Knowledge Mapper turns a YouTube transcript into structured study material: key concepts, timestamp evidence, relationships, generated notes, and a visual concept graph.

The project is intentionally modest in scope. It demonstrates a complete Python application flow around transcript processing, structured LLM output, validation, graph modeling, Streamlit UI, export, and tests without adding infrastructure that the project does not need.

## Problem

Long educational videos are hard to review after watching. A normal transcript is searchable, but it does not show the main ideas, where those ideas appear, or how they connect. This application builds a transcript-backed knowledge map that is easier to study and export.

## Features

- Streamlit interface for entering a YouTube URL.
- URL validation for `youtube.com/watch?v=`, `youtu.be/`, and `youtube.com/shorts/`.
- Transcript language selection when multiple transcript languages are available.
- User-friendly handling for invalid URLs, missing transcripts, disabled transcripts, empty transcripts, missing API keys, and invalid AI responses.
- Transcript chunking with overlap for long videos.
- Gemini extraction into structured JSON rather than final Markdown.
- Pydantic validation for concepts, representative timestamp moments, relationships, and complete knowledge maps.
- Timestamp clustering so nearby repeated mentions become one useful key moment.
- Concept deduplication across transcript chunks.
- NetworkX graph construction and PyVis graph rendering.
- Study-note generation from validated data.
- Markdown and JSON export.
- Pytest tests with mocked transcript and Gemini calls.
- GitHub Actions workflow for linting and tests.

## Screenshots

Screenshots are not committed yet. Run the app locally with `streamlit run app.py` and capture the main input screen, concept tab, and graph tab.

## Architecture

```mermaid
flowchart TD
    A[Streamlit app] --> B[URL validation]
    B --> C[TranscriptService]
    C --> D[Transcript snippets]
    D --> E[Chunking]
    E --> F[GeminiKnowledgeExtractor]
    F --> G[Pydantic validation]
    G --> H[KnowledgeMap]
    H --> I[Study notes export]
    H --> J[NetworkX graph]
    J --> K[PyVis HTML graph]
```

## Data Flow

1. The user enters a supported YouTube URL.
2. `src.transcript.extract_video_id` validates and extracts the video id.
3. `TranscriptService` lists transcript languages and fetches the selected transcript.
4. Transcript snippets are chunked before Gemini processing.
5. Gemini returns JSON for concepts, relationships, and a summary.
6. Pydantic validates the JSON as a `KnowledgeMap`.
7. Chunk-level maps are deduplicated and combined.
8. Streamlit displays concepts, relationships, transcript, graph, notes, and exports.

## Technology Stack

- Python
- Streamlit
- Google Gemini API through `google-genai`
- `youtube-transcript-api`
- Pydantic
- NetworkX
- PyVis
- Pytest
- Ruff
- GitHub Actions

## Local Setup

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a local `.env` file:

```bash
GEMINI_API_KEY=your_api_key_here
```

Never commit `.env`. Use `.env.example` as the template.

## Usage

```bash
streamlit run app.py
```

Then paste a supported YouTube URL, select a transcript language, and build the knowledge map.

## Testing

```bash
pytest
ruff check .
```

The tests mock transcript fetching and Gemini responses. They do not call the real Gemini API.

## Known Limitations

- Video metadata such as title and channel are not fetched yet.
- Transcript availability depends on YouTube and `youtube-transcript-api`.
- Gemini output quality depends on the transcript and model behavior, although schema validation prevents malformed data from entering the app.
- Chunking uses character length rather than exact model token counting.
- The graph is useful for small to medium concept maps, but it is not a full graph editor.

## Future Improvements

- Add video metadata retrieval.
- Add token-aware chunking.
- Add caching for transcript and Gemini results.
- Add optional concept search/filtering in the UI.
- Add screenshot assets to the README.
- Add deployment instructions for Streamlit Community Cloud or another chosen host.
