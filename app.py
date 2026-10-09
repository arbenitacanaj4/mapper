"""Streamlit interface for YouTube Knowledge Mapper."""

from __future__ import annotations

import logging

import streamlit as st
import streamlit.components.v1 as components

from src.ai_processor import format_timestamp
from src.exceptions import KnowledgeMapperError
from src.formatter import (
    knowledge_map_to_json,
    knowledge_map_to_markdown,
    youtube_timestamp_url,
)
from src.graph import graph_to_html
from src.pipeline import build_knowledge_map
from src.transcript import TranscriptService, extract_video_id

logging.basicConfig(level=logging.INFO)

DEFAULT_VISIBLE_KEY_MOMENTS = 5


def main() -> None:
    st.set_page_config(page_title="YouTube Knowledge Mapper", page_icon="YK", layout="wide")

    st.title("YouTube Knowledge Mapper")
    st.caption("Extract transcript-backed concepts, relationships, study notes, and a concept graph from a YouTube video.")

    url = st.text_input("YouTube URL", placeholder="https://www.youtube.com/watch?v=...")
    service = TranscriptService()

    if url:
        try:
            video_id = extract_video_id(url)
            st.success(f"Detected video id: `{video_id}`")

            languages = service.list_languages(video_id)
            selected = st.selectbox(
                "Transcript language",
                languages,
                format_func=lambda item: f"{item.name} ({item.code}){' - auto-generated' if item.is_generated else ''}",
            )

            if st.button("Build knowledge map", type="primary"):
                with st.spinner("Fetching transcript and extracting concepts..."):
                    _, snippets, knowledge_map = build_knowledge_map(url, selected.code, transcript_service=service)

                st.session_state["snippets"] = snippets
                st.session_state["knowledge_map"] = knowledge_map
                st.session_state["video_id"] = video_id
        except KnowledgeMapperError as exc:
            st.error(str(exc))

    knowledge_map = st.session_state.get("knowledge_map")
    snippets = st.session_state.get("snippets", [])
    video_id = st.session_state.get("video_id")

    if not knowledge_map or not video_id:
        return

    st.divider()
    st.subheader("Summary")
    st.write(knowledge_map.summary or "No summary returned.")

    tab_concepts, tab_graph, tab_notes, tab_transcript, tab_export = st.tabs(
        ["Concepts", "Graph", "Study notes", "Transcript", "Export"]
    )

    with tab_concepts:
        for concept in knowledge_map.concepts:
            with st.expander(f"{concept.name}  |  importance {concept.importance}/5", expanded=True):
                st.write(concept.explanation)
                st.markdown("**Key moments:**")
                visible_moments = concept.timestamps[:DEFAULT_VISIBLE_KEY_MOMENTS]
                if not visible_moments:
                    st.caption("No timestamp provided.")
                for moment in visible_moments:
                    st.markdown(
                        f"- [{format_timestamp(moment.seconds)}]"
                        f"({youtube_timestamp_url(video_id, moment.seconds)}) - {moment.reason}"
                    )

                hidden_moments = concept.timestamps[DEFAULT_VISIBLE_KEY_MOMENTS:]
                if hidden_moments:
                    with st.expander("Show more timestamps"):
                        for moment in hidden_moments:
                            st.markdown(
                                f"- [{format_timestamp(moment.seconds)}]"
                                f"({youtube_timestamp_url(video_id, moment.seconds)}) - {moment.reason}"
                            )

        if knowledge_map.relationships:
            st.subheader("Relationships")
            concept_names = {concept.id: concept.name for concept in knowledge_map.concepts}
            for relationship in knowledge_map.relationships:
                st.write(
                    f"**{concept_names.get(relationship.source, relationship.source)}** -> "
                    f"**{concept_names.get(relationship.target, relationship.target)}** "
                    f"({relationship.relationship_type}): {relationship.explanation}"
                )

    with tab_graph:
        components.html(graph_to_html(knowledge_map), height=600, scrolling=True)

    with tab_notes:
        markdown = knowledge_map_to_markdown(knowledge_map)
        st.markdown(markdown)

    with tab_transcript:
        st.write(f"{len(snippets)} transcript snippets")
        st.text_area(
            "Transcript",
            "\n".join(f"[{format_timestamp(item.start_seconds)}] {item.text}" for item in snippets),
            height=420,
        )

    with tab_export:
        markdown = knowledge_map_to_markdown(knowledge_map)
        json_output = knowledge_map_to_json(knowledge_map)
        st.download_button("Download Markdown", markdown, file_name=f"{video_id}-knowledge-map.md")
        st.download_button("Download JSON", json_output, file_name=f"{video_id}-knowledge-map.json")


if __name__ == "__main__":
    main()
