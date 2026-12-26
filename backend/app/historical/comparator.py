from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.models import Bridge, Inspection, Detection, SeverityAssessment

class HistoricalComparator:
    """
    Analyzes historical inspection data for a bridge, tracking defect progression,
    severity shifts, and chronological structural health trends.
    """
    @staticmethod
    def get_bridge_timeline(db: Session, bridge_id: int) -> List[Dict[str, Any]]:
        inspections = db.query(Inspection).filter(
            Inspection.bridge_id == bridge_id
        ).order_by(Inspection.inspection_date.asc()).all()

        timeline = []
        for insp in inspections:
            severity_counts = {"Minor": 0, "Moderate": 0, "Major": 0}
            for s in insp.severity_assessments:
                cat = s.category if s.category in severity_counts else "Minor"
                severity_counts[cat] += 1

            timeline.append({
                "inspection_id": insp.id,
                "inspection_date": insp.inspection_date.strftime("%Y-%m-%d"),
                "inspector_name": insp.inspector_name,
                "method": insp.method,
                "status": insp.status,
                "overall_severity": insp.overall_severity,
                "crack_count": insp.crack_count,
                "minor_count": severity_counts["Minor"],
                "moderate_count": severity_counts["Moderate"],
                "major_count": severity_counts["Major"],
                "summary": insp.summary
            })
        return timeline

    @staticmethod
    def compare_inspections(db: Session, inspection_a_id: int, inspection_b_id: int) -> Dict[str, Any]:
        """
        Compare two inspection events for structural progression.
        Note: Clearly states this is an inspection-level comparison, not individual crack identity matching.
        """
        insp_a = db.query(Inspection).filter(Inspection.id == inspection_a_id).first()
        insp_b = db.query(Inspection).filter(Inspection.id == inspection_b_id).first()

        if not insp_a or not insp_b:
            return {"error": "One or both inspections not found"}

        # Determine chronological order
        first, second = (insp_a, insp_b) if insp_a.inspection_date <= insp_b.inspection_date else (insp_b, insp_a)

        crack_delta = second.crack_count - first.crack_count
        
        # Severity hierarchy
        severity_rank = {"None": 0, "Minor": 1, "Moderate": 2, "Major": 3}
        rank_first = severity_rank.get(first.overall_severity, 1)
        rank_second = severity_rank.get(second.overall_severity, 1)

        if rank_second > rank_first:
            shift = f"Escalated from {first.overall_severity} to {second.overall_severity}"
        elif rank_second < rank_first:
            shift = f"De-escalated from {first.overall_severity} to {second.overall_severity}"
        else:
            shift = f"Unchanged at {second.overall_severity}"

        diff_summary = (
            f"Inspection on {second.inspection_date.strftime('%Y-%m-%d')} recorded {second.crack_count} crack(s) "
            f"compared to {first.crack_count} crack(s) on {first.inspection_date.strftime('%Y-%m-%d')} "
            f"(Delta: {'+' if crack_delta >= 0 else ''}{crack_delta}). Structural severity status {shift}."
        )

        return {
            "bridge_id": first.bridge_id,
            "earlier_inspection": {
                "id": first.id,
                "date": first.inspection_date.strftime("%Y-%m-%d"),
                "inspector": first.inspector_name,
                "crack_count": first.crack_count,
                "overall_severity": first.overall_severity
            },
            "later_inspection": {
                "id": second.id,
                "date": second.inspection_date.strftime("%Y-%m-%d"),
                "inspector": second.inspector_name,
                "crack_count": second.crack_count,
                "overall_severity": second.overall_severity
            },
            "crack_count_delta": crack_delta,
            "severity_shift": shift,
            "diff_summary": diff_summary,
            "methodology_note": "Inspection-level aggregate comparison. Direct crack identity matching requires registered 3D laser photogrammetry or coordinate-tagged sensors."
        }

