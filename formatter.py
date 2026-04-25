import re


def add_youtube_links(markdown_text, video_id):
    def replace_timestamp(match):
        timestamp_str = match.group(1)

        parts = timestamp_str.split(":")
        minutes = int(parts[0])
        seconds = int(parts[1])

        total_seconds = minutes * 60 + seconds

        url = f"https://www.youtube.com/watch?v={video_id}&t={total_seconds}s"

        return f"[▶ Watch at {timestamp_str}]({url})"

    result = re.sub(r"TIMESTAMP:\s*(\d+:\d+)", replace_timestamp, markdown_text)
    return result


if __name__ == "__main__":
    sample = """## Web API Mechanism
Web APIs facilitate communication between clients and servers.
TIMESTAMP: 2:45
"""

    print(add_youtube_links(sample, "bxuYDT-BWaI"))