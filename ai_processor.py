from dotenv import load_dotenv
import os
from google import genai

load_dotenv()


def format_transcript(transcript):
    lines = []

    for snippet in transcript:
        total_seconds = int(snippet.start)
        minutes = total_seconds // 60
        seconds = total_seconds % 60

        timestamp = f"{minutes}:{seconds:02d}"
        lines.append(f"[{timestamp}] {snippet.text}")

    return "\n".join(lines)


def extract_concepts(transcript):
    transcript_text = format_transcript(transcript)

    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

    prompt = f"""
You are a study assistant helping students extract knowledge from YouTube videos.

Below is a timestamped transcript. Extract the 5 to 8 most important concepts.

For each concept, respond in exactly this format:

## Short concept title
One clear sentence explaining the concept in plain English.
TIMESTAMP: MM:SS

Rules:
- Use timestamps from the transcript
- No intro or conclusion
- Only return concepts

TRANSCRIPT:
{transcript_text}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    return response.text


if __name__ == "__main__":
    from transcript import get_transcript

    url = "https://youtu.be/bxuYDT-BWaI?si=lgrWOpJlUqXmaROD"
    t = get_transcript(url)

    result = extract_concepts(t)
    print(result)