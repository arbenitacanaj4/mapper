"""Knowledge graph construction and Streamlit-friendly visualization."""

from __future__ import annotations

import networkx as nx
from pyvis.network import Network

from src.models import KnowledgeMap


def build_graph(knowledge_map: KnowledgeMap) -> nx.DiGraph:
    """Build a directed graph from validated concepts and relationships."""

    graph = nx.DiGraph(video_id=knowledge_map.video_id)
    for concept in knowledge_map.concepts:
        graph.add_node(
            concept.id,
            label=concept.name,
            title=concept.explanation,
            importance=concept.importance,
            timestamps=[moment.seconds for moment in concept.timestamps],
        )

    for relationship in knowledge_map.relationships:
        graph.add_edge(
            relationship.source,
            relationship.target,
            label=relationship.relationship_type,
            title=relationship.explanation,
        )
    return graph


def graph_to_html(knowledge_map: KnowledgeMap) -> str:
    """Render an interactive graph as embeddable HTML."""

    graph = build_graph(knowledge_map)
    network = Network(height="560px", width="100%", directed=True, bgcolor="#ffffff", font_color="#111827")
    network.barnes_hut(gravity=-2500, central_gravity=0.25, spring_length=140)

    for node_id, attrs in graph.nodes(data=True):
        network.add_node(
            node_id,
            label=attrs["label"],
            title=attrs["title"],
            value=max(1, attrs["importance"]),
        )

    for source, target, attrs in graph.edges(data=True):
        network.add_edge(source, target, label=attrs["label"], title=attrs["title"], arrows="to")

    return network.generate_html(notebook=False)
