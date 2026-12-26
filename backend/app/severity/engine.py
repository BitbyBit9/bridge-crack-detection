from typing import Dict, Any, List

class SeverityEngine:
    """
    Transparent, configurable multi-parameter bridge crack severity assessment engine.
    Follows bridge engineering inspection criteria (IRC/FHWA defect guidelines).
    """
    DISCLAIMER = (
        "Automated severity assessment is intended for preliminary inspection assistance. "
        "Final structural assessment must be performed by a qualified engineer."
    )

    # Threshold rules (configurable)
    # Hairline cracks: width < 2.0px, area < 600px
    # Moderate cracks: width 2.0 - 5.0px, area 600 - 3000px
    # Major cracks: width > 5.0px, area > 3000px, or high cluster density
    
    @classmethod
    def assess_defect(
        cls, 
        pixel_area: float, 
        pixel_length: float, 
        pixel_width: float, 
        confidence: float,
        physical_width_mm: float = None
    ) -> Dict[str, Any]:
        """
        Evaluate individual crack defect.
        """
        evidence = {
            "pixel_area": pixel_area,
            "pixel_length": pixel_length,
            "pixel_width": pixel_width,
            "detection_confidence": confidence,
            "physical_width_mm": physical_width_mm,
            "calibrated": physical_width_mm is not None
        }

        # Check calibrated physical width if available (ACI 224R concrete crack limits: >0.3mm is critical for outdoor structures)
        if physical_width_mm is not None:
            if physical_width_mm >= 0.4:
                category = "Major"
                score = min(10.0, 7.5 + (physical_width_mm * 2.0))
                reason = f"Crack width ({physical_width_mm:.2f} mm) exceeds structural tolerance limit of 0.3 mm for reinforced concrete."
            elif physical_width_mm >= 0.2:
                category = "Moderate"
                score = 4.5 + ((physical_width_mm - 0.2) * 15.0)
                reason = f"Crack width ({physical_width_mm:.2f} mm) represents notable surface cracking requiring periodic monitoring."
            else:
                category = "Minor"
                score = max(1.0, physical_width_mm * 10.0)
                reason = f"Hairline crack with width ({physical_width_mm:.2f} mm) within normal concrete shrinkage tolerances."
            
            return {
                "category": category,
                "score": round(score, 1),
                "reason": reason,
                "evidence": evidence,
                "method": "Physical Scale Calibrated Width Standard (ACI 224R)",
                "disclaimer": cls.DISCLAIMER
            }

        # Pixel-based assessment when physical scale calibration is uncalibrated
        score = 0.0
        reasons = []

        # Area contribution (0 - 4 points)
        if pixel_area > 3500:
            score += 4.0
            reasons.append(f"High pixel area ({pixel_area:.0f} px²)")
        elif pixel_area > 800:
            score += 2.5
            reasons.append(f"Moderate pixel area ({pixel_area:.0f} px²)")
        else:
            score += 1.0
            reasons.append(f"Localized minor pixel area ({pixel_area:.0f} px²)")

        # Width contribution (0 - 4 points)
        if pixel_width > 6.0:
            score += 4.0
            reasons.append(f"Deep/broad crack width profile ({pixel_width:.1f} px)")
        elif pixel_width > 2.5:
            score += 2.5
            reasons.append(f"Noticeable crack width ({pixel_width:.1f} px)")
        else:
            score += 1.0
            reasons.append(f"Hairline surface width profile ({pixel_width:.1f} px)")

        # Length contribution (0 - 2 points)
        if pixel_length > 300:
            score += 2.0
            reasons.append(f"Extensive linear propagation ({pixel_length:.0f} px)")
        elif pixel_length > 100:
            score += 1.0
            reasons.append(f"Moderate propagation length ({pixel_length:.0f} px)")
        else:
            score += 0.5
            reasons.append(f"Short crack trajectory ({pixel_length:.0f} px)")

        score = min(10.0, score)

        if score >= 7.0:
            category = "Major"
            summary_reason = "Significant crack volume and width requiring structural engineer review. " + "; ".join(reasons)
        elif score >= 4.0:
            category = "Moderate"
            summary_reason = "Moderate crack propagation requiring scheduled monitoring. " + "; ".join(reasons)
        else:
            category = "Minor"
            summary_reason = "Minor superficial or hairline crack. " + "; ".join(reasons)

        return {
            "category": category,
            "score": round(score, 1),
            "reason": summary_reason,
            "evidence": evidence,
            "method": "Rule-based Morphological Metric Synthesis",
            "disclaimer": cls.DISCLAIMER
        }

    @classmethod
    def assess_inspection_aggregate(cls, defect_assessments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Aggregate inspection-level severity from all detected cracks.
        """
        if not defect_assessments:
            return {
                "overall_category": "Minor",
                "overall_score": 0.0,
                "summary": "No crack defects detected across inspection media.",
                "minor_count": 0,
                "moderate_count": 0,
                "major_count": 0,
                "disclaimer": cls.DISCLAIMER
            }

        minor = sum(1 for d in defect_assessments if d["category"] == "Minor")
        moderate = sum(1 for d in defect_assessments if d["category"] == "Moderate")
        major = sum(1 for d in defect_assessments if d["category"] == "Major")

        if major > 0:
            overall_category = "Major"
            summary = f"Major severity: {major} critical crack defect(s) detected. Prompt engineering evaluation recommended."
        elif moderate >= 2 or (moderate > 0 and minor >= 3):
            overall_category = "Moderate"
            summary = f"Moderate severity: {moderate} moderate and {minor} minor crack(s) identified. Periodic observation advised."
        elif moderate == 1:
            overall_category = "Moderate"
            summary = f"Moderate severity: 1 moderate crack defect identified."
        else:
            overall_category = "Minor"
            summary = f"Minor severity: {minor} superficial hairline crack(s) detected."

        avg_score = sum(d.get("score", 0.0) for d in defect_assessments) / len(defect_assessments)

        return {
            "overall_category": overall_category,
            "overall_score": round(avg_score, 1),
            "summary": summary,
            "minor_count": minor,
            "moderate_count": moderate,
            "major_count": major,
            "total_defects": len(defect_assessments),
            "disclaimer": cls.DISCLAIMER
        }

