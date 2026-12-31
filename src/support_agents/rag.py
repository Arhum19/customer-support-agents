"""RAG: split the policies into sections, store them in ChromaDB, and find the relevant ones."""
import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2


@dataclass
class Section:
    id: str
    title: str
    text: str
    similarity: float = 0.0


def load_sections(folder: Path) -> list[Section]:
    """One section per '##' heading, so each chunk answers one topic and can be cited."""
    sections = []
    for file in sorted(folder.glob("*.md")):
        document, *parts = file.read_text(encoding="utf-8").split("\n## ")
        document_title = document.strip().removeprefix("# ").strip()
        for part in parts:
            heading, _, body = part.partition("\n")
            slug = heading.strip().lower().replace(" ", "_").replace("'", "")
            sections.append(Section(f"{file.stem}/{slug}", f"{document_title}: {heading.strip()}", body.strip()))
    return sections


class KnowledgeBase:
    def __init__(self, policies: Path, storage: Path, top_k: int, min_similarity: float):
        self.top_k, self.min_similarity = top_k, min_similarity
        self.sections = {s.id: s for s in load_sections(policies)}
        content = "".join(f"{s.id}{s.title}{s.text}" for s in self.sections.values())
        self.version = hashlib.sha256(content.encode()).hexdigest()[:12]  # changes when a policy changes
        client = chromadb.PersistentClient(str(storage / "chroma"), settings=Settings(anonymized_telemetry=False))
        self.collection = client.get_or_create_collection(
            f"policies-{self.version}", embedding_function=ONNXMiniLM_L6_V2(), metadata={"hnsw:space": "cosine"})
        if self.collection.count() != len(self.sections):
            items = list(self.sections.values())
            self.collection.upsert(ids=[s.id for s in items], documents=[f"{s.title}\n{s.text}" for s in items])

    def search(self, *queries: str) -> list[Section]:
        """Search with every phrase given and keep each section's best score."""
        found = self.collection.query(query_texts=[q for q in queries if q.strip()], n_results=self.top_k)
        best: dict[str, float] = {}
        for ids, distances in zip(found["ids"], found["distances"]):
            for section_id, distance in zip(ids, distances):
                best[section_id] = max(best.get(section_id, 0), round(1 - distance, 3))
        ranked = sorted(best.items(), key=lambda item: -item[1])[:self.top_k]
        return [Section(**{**asdict(self.sections[i]), "similarity": s}) for i, s in ranked if s >= self.min_similarity]
