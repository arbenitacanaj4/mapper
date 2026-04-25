from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound


def extract_video_id(url):
    if "v=" in url:
        return url.split("v=")[1].split("&")[0]
    elif "youtu.be/" in url:
        return url.split("youtu.be/")[1].split("?")[0]
    else:
        raise ValueError("Invalid YouTube URL")


def get_transcript(url):
    video_id = extract_video_id(url)
    ytt_api = YouTubeTranscriptApi()

    try:
        transcript = ytt_api.fetch(video_id)
        return transcript
    except TranscriptsDisabled:
        raise Exception("Transcripts are disabled for this video.")
    except NoTranscriptFound:
        raise Exception("No transcript found.")


if __name__ == "__main__":
    url = "https://youtu.be/bxuYDT-BWaI?si=lgrWOpJlUqXmaROD"
    t = get_transcript(url)

    for snippet in t[:5]:
        print(f"[{snippet.start:.0f}s] {snippet.text}")