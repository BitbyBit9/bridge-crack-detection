import hashlib
import math
import re
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.models import Bridge, Inspection, InspectionReport
from app.core.config import settings

ENGINEERING_GUIDELINES = [
    {
        "id": "KB-01",
        "title": "ACI 224R Control of Cracking in Concrete Structures",
        "content": (
            "Permissible crack widths at the tensile face of reinforced concrete structures: "
            "Dry air or protective membrane: 0.41 mm. Humidity, moist air, soil: 0.30 mm. "
            "Deicing chemicals or seawater exposure: 0.18 mm. Water-retaining structures: 0.10 mm. "
            "Cracks exceeding 0.3 mm on exposed bridge decks or piers indicate potential rebar corrosion risks."
        ),
    },
    {
        "id": "KB-02",
        "title": "FHWA Bridge Inspector's Reference Manual - Concrete Defects",
        "content": (
            "Concrete cracks are classified by cause and pattern: Transverse cracks perpendicular to traffic; "
            "Longitudinal cracks parallel to traffic indicating live load stress; Diagonal/shear cracks near bearings; "
            "Map or pattern cracking resulting from alkali-silica reactivity (ASR) or thermal contraction. "
            "Active cracks with water seepage, efflorescence, or rust staining require elevated inspection frequency."
        ),
    },
    {
        "id": "KB-03",
        "title": "IRC Special Publication 18 - Bridge Maintenance and Inspection",
        "content": (
            "Categorization of bridge superstructure defects: "
            "Minor defects: Hairline surface crazing (<0.1 mm) with no rust stains or structural displacement. "
            "Moderate defects: Width between 0.1 mm and 0.3 mm requiring sealing and deflection monitoring. "
            "Major defects: Structural cracks >0.3 mm across primary load-bearing prestressed girders, piers, or abutments, "
            "accompanied by spalling or exposed rebar."
        ),
    },
    {
        "id": "KB-04",
        "title": "Automated Computer Vision Inspection Methodology & Calibration",
        "content": (
            "The detection system identifies crack bounding boxes and localized pixel masks. "
            "Pixel morphometry calculates crack area, medial-axis skeleton length, and Euclidean distance-transform width. "
            "Physical measurements in millimetres require valid camera calibration (mm/pixel scale). "
            "Rule-based severity scoring is intended for preliminary inspection assistance only; final assessment requires a qualified structural engineer."
        ),
    },
]

EMBED_DIM = 256
COLLECTION_NAME = "bridge_inspection_rag"


def _local_dense_embedding(text: str, dim: int = EMBED_DIM) -> List[float]:
    """
    Deterministic feature-hashing dense embedding (unigrams + character trigrams)
    used when external embedding API keys are absent.
    """
    vec = [0.0] * dim
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    features = list(tokens)
    for tok in tokens:
        if len(tok) >= 3:
            for i in range(len(tok) - 2):
                features.append(tok[i:i + 3])

    for feat in features:
        h = int(hashlib.md5(feat.encode("utf-8")).hexdigest(), 16)
        idx = h % dim
        sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


class RAGAssistant:
    """
    Qdrant-backed RAG Assistant:
    - Indexes engineering guidelines and live SQL database records into Qdrant
    - Retrieves top-k relevant context vectors via cosine similarity
    - Uses Google Gemini (`google-genai`) when GEMINI_API_KEY is configured, or
      grounded extractive synthesis over Qdrant-retrieved chunks otherwise
    """

    def __init__(self):
        self.qdrant_client = None
        self.qdrant_mode = "unavailable"
        self.genai_client = None
        self._init_qdrant()
        self._init_llm()

    def _init_qdrant(self):
        try:
            from qdrant_client import QdrantClient
            if settings.QDRANT_API_KEY and settings.QDRANT_HOST.startswith("http"):
                self.qdrant_client = QdrantClient(url=settings.QDRANT_HOST, api_key=settings.QDRANT_API_KEY)
                self.qdrant_mode = "qdrant-cloud"
            elif settings.QDRANT_HOST not in ("", "localhost", "127.0.0.1"):
                self.qdrant_client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
                self.qdrant_mode = "qdrant-remote"
            else:
                # Try local Qdrant server first, fallback cleanly to embedded in-memory Qdrant
                try:
                    client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT, timeout=1.0)
                    client.get_collections()
                    self.qdrant_client = client
                    self.qdrant_mode = "qdrant-server"
                except Exception:
                    self.qdrant_client = QdrantClient(location=":memory:")
                    self.qdrant_mode = "qdrant-memory"
            print(f"[RAG] Qdrant initialized ({self.qdrant_mode}).")
        except Exception as e:
            print(f"[RAG] Qdrant init failed ({e}).")

    def _init_llm(self):
        if settings.GEMINI_API_KEY:
            try:
                from google import genai
                self.genai_client = genai.Client(api_key=settings.GEMINI_API_KEY)
                print("[RAG] Google GenAI client initialized.")
            except Exception as e:
                print(f"[RAG] Google GenAI init failed ({e}).")

    def _sync_qdrant_index(self, db: Session):
        if not self.qdrant_client:
            return
        from qdrant_client.models import Distance, VectorParams, PointStruct

        # Recreate collection with fresh snapshot of DB + guidelines
        if self.qdrant_client.collection_exists(COLLECTION_NAME):
            self.qdrant_client.delete_collection(COLLECTION_NAME)
        self.qdrant_client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=EMBED_DIM, distance=Distance.COSINE),
        )

        docs: List[Dict[str, Any]] = []
        for g in ENGINEERING_GUIDELINES:
            docs.append({
                "source_type": "guideline",
                "title": g["title"],
                "text": f"{g['title']}: {g['content']}",
            })

        bridges = db.query(Bridge).all()
        for b in bridges:
            total_cracks = sum(i.crack_count for i in b.inspections)
            docs.append({
                "source_type": "database-bridge",
                "title": f"Bridge {b.name} ({b.bridge_id})",
                "text": (
                    f"Bridge {b.name} (ID: {b.bridge_id}), located at {b.location}. "
                    f"Type: {b.bridge_type}, Material: {b.material}. "
                    f"Recorded inspections: {len(b.inspections)}, Cumulative cracks: {total_cracks}. "
                    f"Description: {b.description or 'N/A'}."
                ),
            })

        inspections = db.query(Inspection).order_by(Inspection.inspection_date.desc()).all()
        for insp in inspections:
            b_name = insp.bridge.name if insp.bridge else f"Bridge #{insp.bridge_id}"
            det_summaries = "; ".join(
                f"{d.crack_id} (conf={d.confidence:.2f}, area={d.pixel_area or 0:.0f}px², width={d.pixel_width or 0:.1f}px, sev={d.severity.category if d.severity else 'Minor'})"
                for d in insp.detections
            )
            docs.append({
                "source_type": "database-inspection",
                "title": f"Inspection #{insp.id} - {b_name} ({insp.inspection_date.strftime('%Y-%m-%d')})",
                "text": (
                    f"Inspection #{insp.id} on bridge {b_name} dated {insp.inspection_date.strftime('%Y-%m-%d')}. "
                    f"Inspector: {insp.inspector_name}, Method: {insp.method}, Status: {insp.status}. "
                    f"Cracks detected: {insp.crack_count}, Overall preliminary severity: {insp.overall_severity}. "
                    f"Summary: {insp.summary or 'None'}. Defects: {det_summaries or 'None recorded'}."
                ),
            })

        reports = db.query(InspectionReport).order_by(InspectionReport.generated_date.desc()).all()
        for rpt in reports:
            docs.append({
                "source_type": "database-report",
                "title": f"Report {rpt.report_number}",
                "text": f"Report {rpt.report_number} ({rpt.title}) generated on {rpt.generated_date.strftime('%Y-%m-%d')}. {rpt.ai_summary or ''}",
            })

        points = [
            PointStruct(
                id=idx + 1,
                vector=_local_dense_embedding(d["text"]),
                payload=d,
            )
            for idx, d in enumerate(docs)
        ]
        if points:
            self.qdrant_client.upsert(collection_name=COLLECTION_NAME, points=points)

    def _retrieve(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        if not self.qdrant_client:
            return []
        q_vec = _local_dense_embedding(query)
        res = self.qdrant_client.query_points(
            collection_name=COLLECTION_NAME,
            query=q_vec,
            limit=top_k,
        )
        hits = []
        for pt in res.points:
            payload = pt.payload or {}
            hits.append({
                "score": round(float(pt.score), 3),
                "source_type": payload.get("source_type", "unknown"),
                "title": payload.get("title", "Document"),
                "text": payload.get("text", ""),
            })
        return hits

    def answer_query(self, query: str, db: Session, bridge_id: Optional[int] = None) -> Dict[str, Any]:
        """Index fresh DB state into Qdrant, retrieve matching chunks, and answer strictly from verified facts."""
        self._sync_qdrant_index(db)
        retrieved = self._retrieve(query, top_k=5)

        # Build verified SQL aggregates so quantitative queries are always exact
        bridges = db.query(Bridge).all()
        inspections = db.query(Inspection).order_by(Inspection.inspection_date.desc()).all()

        top_bridge_line = "No bridges registered."
        if bridges:
            ranked = sorted(
                bridges,
                key=lambda b: sum(i.crack_count for i in b.inspections),
                reverse=True,
            )
            tb = ranked[0]
            top_bridge_line = f"{tb.name} ({tb.bridge_id}) with {sum(i.crack_count for i in tb.inspections)} total recorded cracks across {len(tb.inspections)} inspection(s)."

        latest_line = "No inspections recorded yet."
        if inspections:
            li = inspections[0]
            b_name = li.bridge.name if li.bridge else f"Bridge #{li.bridge_id}"
            latest_line = f"Inspection #{li.id} on {b_name} ({li.inspection_date.strftime('%Y-%m-%d')}) by {li.inspector_name}: {li.crack_count} crack(s), {li.overall_severity} severity."

        sql_facts = (
            f"Database Snapshot: {len(bridges)} bridges, {len(inspections)} inspections, "
            f"{sum(i.crack_count for i in inspections)} total cracks. "
            f"Highest defect bridge: {top_bridge_line} Latest inspection: {latest_line}"
        )

        sources = [
            {"type": h["source_type"], "title": f"{h['title']} (sim={h['score']})"}
            for h in retrieved
        ]

        # If Gemini API key is configured, generate LLM answer strictly grounded in retrieved chunks + SQL facts
        if self.genai_client is not None:
            try:
                context_block = "\n\n".join(f"[{h['title']}]\n{h['text']}" for h in retrieved)
                prompt = (
                    "You are an AI Bridge Inspection Assistant. Answer strictly from the verified database facts "
                    "and retrieved engineering context below. Never invent inspection dates, crack counts, widths, or severity ratings. "
                    "If information is unavailable, explicitly say so.\n\n"
                    f"VERIFIED DATABASE SUMMARY:\n{sql_facts}\n\n"
                    f"RETRIEVED QDRANT CONTEXT:\n{context_block}\n\n"
                    f"USER QUESTION: {query}"
                )
                resp = self.genai_client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                )
                if resp and resp.text:
                    return {"answer": resp.text, "sources": sources}
            except Exception as e:
                print(f"[RAG] Gemini generation fallback ({e}).")

        # Grounded extractive synthesis over Qdrant-retrieved documents + verified SQL metrics
        q_lower = query.lower()
        answer_parts = []
        if "most" in q_lower and ("defect" in q_lower or "crack" in q_lower):
            answer_parts.append(f"**Highest Defect Bridge:** {top_bridge_line}")
        elif "latest" in q_lower or "recent" in q_lower:
            answer_parts.append(f"**Latest Inspection:** {latest_line}")
        elif "compare" in q_lower and len(inspections) >= 2:
            i1, i2 = inspections[0], inspections[1]
            delta = i1.crack_count - i2.crack_count
            answer_parts.append(
                f"**Inspection Comparison (#{i2.id} → #{i1.id}):**\n"
                f"- Earlier (#{i2.id}, {i2.inspection_date.strftime('%Y-%m-%d')}): {i2.crack_count} cracks ({i2.overall_severity})\n"
                f"- Latest (#{i1.id}, {i1.inspection_date.strftime('%Y-%m-%d')}): {i1.crack_count} cracks ({i1.overall_severity})\n"
                f"- Delta: {'+' if delta >= 0 else ''}{delta} crack(s)"
            )

        if retrieved:
            answer_parts.append("**Retrieved Context (via Qdrant Semantic Search):**")
            for h in retrieved[:3]:
                answer_parts.append(f"- **{h['title']}**: {h['text']}")
        else:
            answer_parts.append(sql_facts)

        answer_parts.append(
            "\n*Mode: Qdrant vector retrieval + grounded database facts (set `GEMINI_API_KEY` in `.env` to enable generative LLM phrasing).*"
        )
        return {"answer": "\n\n".join(answer_parts), "sources": sources}


rag_assistant = RAGAssistant()
