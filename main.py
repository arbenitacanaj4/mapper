from transcript import get_transcript, extract_video_id
from ai_processor import extract_concepts
from formatter import add_youtube_links


if __name__ == "__main__":
    url = "https://youtu.be/bxuYDT-BWaI?si=lgrWOpJlUqXmaROD"

    video_id = extract_video_id(url)

    print("Fetching transcript...")
    transcript = get_transcript(url)

    print("Extracting concepts...")
    markdown = extract_concepts(transcript)

    print("Adding links...")
    final_markdown = add_youtube_links(markdown, video_id)

    with open("output.md", "w", encoding="utf-8") as f:
        f.write(final_markdown)

    print("Done. Check output.md")
    print(final_markdown)