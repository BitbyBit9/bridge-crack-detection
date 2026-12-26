import os
import datetime
from typing import Optional
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
)
from app.models.models import Inspection, InspectionReport
from app.core.config import settings
from app.severity.engine import SeverityEngine
from app.historical.comparator import HistoricalComparator


class ReportGenerator:
    """
    Generates structured engineering bridge inspection reports covering all 17
    required sections with both HTML preview and genuine binary PDF export via ReportLab.
    """

    @staticmethod
    def generate_report(
        db: Session,
        inspection_id: int,
        title: Optional[str] = None,
        existing_report: Optional[InspectionReport] = None
    ) -> InspectionReport:
        inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
        if not inspection:
            raise ValueError(f"Inspection {inspection_id} not found.")

        bridge = inspection.bridge
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        report_number = (
            existing_report.report_number
            if existing_report
            else f"RPT-{inspection.id:04d}-{now_utc.strftime('%Y%m%d%H%M%S')}"
        )
        report_title = title or f"Structural Crack Inspection Report - {bridge.name if bridge else 'Bridge'}"

        detections = inspection.detections
        crack_count = len(detections)
        avg_conf = (sum(d.confidence for d in detections) / crack_count) if crack_count > 0 else 0.0
        total_pixel_area = sum(d.pixel_area or 0.0 for d in detections)
        max_width = max((d.pixel_width or 0.0 for d in detections), default=0.0)

        # Fetch historical context for Section 13
        prior_insp = db.query(Inspection).filter(
            Inspection.bridge_id == inspection.bridge_id,
            Inspection.id != inspection.id,
            Inspection.inspection_date <= inspection.inspection_date
        ).order_by(Inspection.inspection_date.desc()).first()

        if prior_insp:
            comp = HistoricalComparator.compare_inspections(db, prior_insp.id, inspection.id)
            historical_text = comp.get("diff_summary", "Prior inspection comparison completed.")
        else:
            historical_text = "No earlier inspection exists for this bridge. This inspection serves as the structural baseline."

        ai_summary = (
            f"Automated computer vision scan of {bridge.name if bridge else 'the bridge structure'} "
            f"conducted via {inspection.method} inspection on {inspection.inspection_date.strftime('%B %d, %Y')}. "
            f"A total of {crack_count} visible crack defect(s) were localized and segmented with an average "
            f"detection confidence of {avg_conf:.1%}. Aggregate preliminary severity is rated as "
            f"{inspection.overall_severity}. Morphological measurements indicate maximum estimated crack width of "
            f"{max_width:.1f} px and total segmented crack surface area of {total_pixel_area:.0f} px². "
            f"Recommended Action: "
            f"{'Priority structural remediation and non-destructive testing advised.' if inspection.overall_severity == 'Major' else 'Periodic scheduled monitoring and engineer review advised.'}"
        )

        # Resolve media paths
        media_files = inspection.media or []
        annotated_img_path = next(
            (m.annotated_path for m in media_files if m.annotated_path and os.path.exists(m.annotated_path)),
            None
        )
        media_names = ", ".join(m.filename for m in media_files) if media_files else "Survey metadata record"

        html_content = ReportGenerator._build_html_report(
            inspection=inspection,
            bridge=bridge,
            report_number=report_number,
            title=report_title,
            ai_summary=ai_summary,
            historical_text=historical_text,
            media_names=media_names,
            annotated_img_path=annotated_img_path,
            detections=detections
        )

        # Write real PDF file using ReportLab
        pdf_filename = f"{report_number}.pdf"
        pdf_path = os.path.join(settings.REPORT_DIR, pdf_filename)
        ReportGenerator._build_pdf_report(
            pdf_path=pdf_path,
            inspection=inspection,
            bridge=bridge,
            report_number=report_number,
            title=report_title,
            ai_summary=ai_summary,
            historical_text=historical_text,
            media_names=media_names,
            annotated_img_path=annotated_img_path,
            detections=detections,
            avg_conf=avg_conf
        )

        if existing_report:
            existing_report.title = report_title
            existing_report.generated_date = now_utc
            existing_report.pdf_path = pdf_path
            existing_report.html_content = html_content
            existing_report.ai_summary = ai_summary
            existing_report.status = "Regenerated"
            db.commit()
            db.refresh(existing_report)
            return existing_report

        report_rec = InspectionReport(
            inspection_id=inspection.id,
            report_number=report_number,
            title=report_title,
            generated_date=now_utc,
            pdf_path=pdf_path,
            html_content=html_content,
            ai_summary=ai_summary,
            status="Generated"
        )
        db.add(report_rec)
        db.commit()
        db.refresh(report_rec)
        return report_rec

    @staticmethod
    def _build_pdf_report(
        pdf_path: str,
        inspection,
        bridge,
        report_number: str,
        title: str,
        ai_summary: str,
        historical_text: str,
        media_names: str,
        annotated_img_path: Optional[str],
        detections,
        avg_conf: float
    ):
        doc = SimpleDocTemplate(
            pdf_path,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )
        styles = getSampleStyleSheet()
        h1_style = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#1e3a8a"), spaceAfter=6)
        sec_style = ParagraphStyle("Sec", parent=styles["Heading2"], fontSize=11, textColor=colors.HexColor("#1d4ed8"), spaceBefore=12, spaceAfter=4)
        body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.5, leading=13, textColor=colors.HexColor("#1e293b"))
        warn_style = ParagraphStyle("Warn", parent=styles["Normal"], fontSize=8.5, leading=12, textColor=colors.HexColor("#92400e"))

        story = []
        story.append(Paragraph(title, h1_style))
        story.append(Paragraph(
            f"<b>1. Project:</b> AI-Based Bridge Crack Detection and Severity Assessment System (Group B14, PES MCOE / SPPU) &nbsp;|&nbsp; "
            f"<b>Report No:</b> {report_number}",
            body_style
        ))
        story.append(Spacer(1, 10))

        # Sections 2-6 Metadata Table
        story.append(Paragraph("2-6. Bridge Information & Inspection Parameters", sec_style))
        meta_data = [
            ["2. Bridge Name / ID", f"{bridge.name if bridge else 'N/A'} ({bridge.bridge_id if bridge else 'N/A'})",
             "3. Inspection ID", f"INSP-{inspection.id:04d}"],
            ["Location", bridge.location if bridge else "N/A",
             "4. Inspection Date", inspection.inspection_date.strftime("%Y-%m-%d %H:%M UTC")],
            ["Type & Material", f"{bridge.bridge_type if bridge else 'N/A'} / {bridge.material if bridge else 'N/A'}",
             "5. Method / Inspector", f"{inspection.method} / {inspection.inspector_name}"],
            ["6. Input Media", media_names,
             "12. Overall Severity", inspection.overall_severity],
        ]
        meta_tbl = Table(meta_data, colWidths=[1.35 * inch, 2.25 * inch, 1.35 * inch, 2.15 * inch])
        meta_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(meta_tbl)

        # Sections 7-12 Detection, Segmentation & Measurements Table
        story.append(Paragraph(
            f"7-12. Detection Summary (8. Crack Count: {len(detections)}, 9. Avg Confidence: {avg_conf:.2f})",
            sec_style
        ))
        det_rows = [["Crack ID", "Confidence", "Pixel Area", "Length", "Est. Width", "Calibrated", "Severity"]]
        for d in detections:
            sev = d.severity.category if d.severity else "Minor"
            len_str = f"{d.physical_length_mm:.2f} mm" if d.physical_length_mm else f"{d.pixel_length or 0:.1f} px"
            wid_str = f"{d.physical_width_mm:.2f} mm" if d.physical_width_mm else f"{d.pixel_width or 0:.1f} px"
            cal_str = "Yes" if d.physical_width_mm else "No"
            det_rows.append([
                d.crack_id,
                f"{d.confidence:.2f}",
                f"{d.pixel_area or 0:.0f} px²",
                len_str,
                wid_str,
                cal_str,
                sev,
            ])
        if len(det_rows) == 1:
            det_rows.append(["None", "-", "0 px²", "-", "-", "No", "Minor"])

        det_tbl = Table(det_rows, colWidths=[1.15 * inch, 0.85 * inch, 0.95 * inch, 1.0 * inch, 1.0 * inch, 0.75 * inch, 1.4 * inch])
        det_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(det_tbl)

        # Section 13 Historical Comparison
        story.append(Paragraph("13. Historical Comparison", sec_style))
        story.append(Paragraph(historical_text, body_style))

        # Section 14 Annotated Image
        if annotated_img_path and os.path.exists(annotated_img_path):
            story.append(Paragraph("14. Annotated Detection & Segmentation Output", sec_style))
            try:
                story.append(RLImage(annotated_img_path, width=5.6 * inch, height=3.4 * inch, kind="proportional"))
            except Exception:
                story.append(Paragraph(f"Annotated media stored at: {annotated_img_path}", body_style))

        # Section 15 AI Narrative
        story.append(Paragraph("15. AI-Assisted Inspection Summary", sec_style))
        story.append(Paragraph(ai_summary, body_style))

        # Section 16 Limitations & Disclaimer
        story.append(Paragraph("16. Measurement Limitations & Engineering Disclaimer", sec_style))
        story.append(Paragraph(
            "Pixel measurements cannot automatically be interpreted as physical millimetres without valid scale calibration. "
            + SeverityEngine.DISCLAIMER,
            warn_style
        ))

        # Section 17 Engineer Review
        story.append(Paragraph("17. Engineer Review & Sign-Off", sec_style))
        overridden = [s for s in inspection.severity_assessments if s.is_overridden]
        review_txt = (
            f"Reviewed/Overridden by {overridden[0].reviewer_name}: {overridden[0].engineer_notes}"
            if overridden
            else f"Field Inspector: {inspection.inspector_name} | Pending Structural Engineer Final Sign-Off"
        )
        story.append(Paragraph(review_txt, body_style))

        doc.build(story)

    @staticmethod
    def _build_html_report(
        inspection,
        bridge,
        report_number: str,
        title: str,
        ai_summary: str,
        historical_text: str,
        media_names: str,
        annotated_img_path: Optional[str],
        detections
    ) -> str:
        detections_table_rows = ""
        for d in detections:
            sev = d.severity.category if d.severity else "Minor"
            badge_color = "#dc2626" if sev == "Major" else ("#d97706" if sev == "Moderate" else "#16a34a")
            len_str = f"{d.physical_length_mm:.2f} mm" if d.physical_length_mm else f"{d.pixel_length or 0:.1f} px"
            wid_str = f"{d.physical_width_mm:.2f} mm" if d.physical_width_mm else f"{d.pixel_width or 0:.1f} px"
            detections_table_rows += f"""
            <tr>
                <td style="padding: 10px; border-bottom: 1px solid #e2e8f0; font-family: monospace;">{d.crack_id}</td>
                <td style="padding: 10px; border-bottom: 1px solid #e2e8f0;">{d.confidence:.2f}</td>
                <td style="padding: 10px; border-bottom: 1px solid #e2e8f0;">{d.pixel_area or 0:.0f} px²</td>
                <td style="padding: 10px; border-bottom: 1px solid #e2e8f0;">{len_str}</td>
                <td style="padding: 10px; border-bottom: 1px solid #e2e8f0;">{wid_str}</td>
                <td style="padding: 10px; border-bottom: 1px solid #e2e8f0;">
                    <span style="background: {badge_color}22; color: {badge_color}; padding: 3px 8px; border-radius: 4px; font-weight: 600; font-size: 12px;">{sev}</span>
                </td>
            </tr>
            """

        if not detections_table_rows:
            detections_table_rows = "<tr><td colspan='6' style='padding: 20px; text-align: center; color: #64748b;'>No individual crack defects recorded.</td></tr>"

        img_section = ""
        if annotated_img_path:
            img_url = "/storage/detections/" + os.path.basename(annotated_img_path)
            img_section = f"""
            <div class="section-title">14. Annotated Detection & Segmentation Visuals</div>
            <div style="text-align: center; background: #0f172a; padding: 16px; border-radius: 6px;">
                <img src="{img_url}" alt="Annotated Crack Inspection" style="max-width: 100%; max-height: 420px; border-radius: 4px;" />
            </div>
            """

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{title} - {report_number}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #0f172a; background: #f8fafc; margin: 0; padding: 32px; }}
        .report-card {{ max-width: 900px; margin: 0 auto; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 40px; }}
        .header {{ border-bottom: 3px solid #2563eb; padding-bottom: 20px; margin-bottom: 24px; display: flex; justify-content: space-between; }}
        .section-title {{ font-size: 14px; font-weight: 700; color: #1e3a8a; text-transform: uppercase; letter-spacing: 0.05em; margin-top: 28px; margin-bottom: 12px; border-bottom: 1px solid #cbd5e1; padding-bottom: 6px; }}
        .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }}
        .meta-box {{ background: #f1f5f9; padding: 14px; border-radius: 6px; }}
        .meta-label {{ font-size: 11px; font-weight: 600; color: #64748b; text-transform: uppercase; }}
        .meta-value {{ font-size: 14px; font-weight: 600; color: #0f172a; margin-top: 4px; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
        th {{ background: #f8fafc; text-align: left; padding: 10px; border-bottom: 2px solid #cbd5e1; color: #475569; }}
        .callout {{ background: #eff6ff; border-left: 4px solid #2563eb; padding: 14px; border-radius: 4px; font-size: 13.5px; line-height: 1.6; }}
        .disclaimer {{ background: #fffbeb; border: 1px solid #fef3c7; border-left: 4px solid #f59e0b; padding: 12px; font-size: 12px; color: #92400e; border-radius: 4px; margin-top: 24px; }}
    </style>
</head>
<body>
    <div class="report-card">
        <div class="header">
            <div>
                <h1 style="margin:0 0 6px 0; font-size:22px;">{title}</h1>
                <p style="margin:0; color:#64748b; font-size:13px;">1. Project: AI-Based Bridge Crack Detection & Severity Assessment (Group B14, PES MCOE / SPPU)</p>
            </div>
            <div style="text-align: right;">
                <div style="font-weight: 700; color: #2563eb; font-size: 16px;">{report_number}</div>
                <div style="font-size: 12px; color: #64748b; margin-top: 4px;">4. Date: {inspection.inspection_date.strftime('%Y-%m-%d')}</div>
            </div>
        </div>

        <div class="section-title">2-6. Bridge Information & Inspection Parameters</div>
        <div class="grid-2">
            <div class="meta-box">
                <div class="meta-label">2. Bridge Name & ID</div>
                <div class="meta-value">{bridge.name if bridge else 'N/A'} ({bridge.bridge_id if bridge else 'N/A'})</div>
                <div style="margin-top: 8px;" class="meta-label">Location & Material</div>
                <div class="meta-value">{bridge.location if bridge else 'N/A'} • {bridge.material if bridge else 'N/A'}</div>
            </div>
            <div class="meta-box">
                <div class="meta-label">3. Inspection ID & 5. Method</div>
                <div class="meta-value">INSP-{inspection.id:04d} • {inspection.method} ({inspection.inspector_name})</div>
                <div style="margin-top: 8px;" class="meta-label">6. Input Media</div>
                <div class="meta-value">{media_names}</div>
            </div>
        </div>

        <div class="section-title">7-12. Detection Summary, Segmentation & Measurements</div>
        <table>
            <thead>
                <tr>
                    <th>Crack ID</th>
                    <th>9. Confidence</th>
                    <th>Pixel Area</th>
                    <th>Length</th>
                    <th>Width</th>
                    <th>12. Severity</th>
                </tr>
            </thead>
            <tbody>{detections_table_rows}</tbody>
        </table>

        {img_section}

        <div class="section-title">13. Historical Comparison</div>
        <p style="font-size: 13.5px; color: #334155;">{historical_text}</p>

        <div class="section-title">15. AI-Generated Inspection Narrative</div>
        <div class="callout">{ai_summary}</div>

        <div class="disclaimer">
            <strong>16. Limitations & Advisory:</strong> Pixel measurements cannot be interpreted as physical millimetres without scale calibration. {SeverityEngine.DISCLAIMER}
        </div>

        <div style="margin-top: 32px; padding-top: 16px; border-top: 1px solid #e2e8f0; display: flex; justify-content: space-between; font-size: 12.5px; color: #475569;">
            <span>Inspector: {inspection.inspector_name}</span>
            <span>17. Engineer Review: Prof. Dr. B. Phulpagar / Lead Engineer</span>
        </div>
    </div>
</body>
</html>"""
