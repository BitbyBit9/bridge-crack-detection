import sys
import os
import datetime

# Add backend to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from app.core.database import SessionLocal, engine, Base
from app.core.security import get_password_hash
from app.models.models import User, Bridge, Inspection, InspectionMedia, Detection, SegmentationResult, SeverityAssessment, InspectionReport

def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # 1. Create Default Users (Engineers & Academic Team)
    if not db.query(User).filter(User.email == "engineer@bridgeinspect.ai").first():
        admin = User(
            email="engineer@bridgeinspect.ai",
            hashed_password=get_password_hash("Admin@1234"),
            full_name="Tanmay Ade (Team Lead - B14)",
            role="lead_engineer"
        )
        db.add(admin)
        print("[Seed] Created default engineer account: engineer@bridgeinspect.ai / Admin@1234")

    # 2. Create Sample Bridges
    bridges_data = [
        {
            "bridge_id": "BR-MH-PUN-01",
            "name": "Sangam Road Flyover",
            "location": "Pune, Maharashtra (18.5284° N, 73.8739° E)",
            "bridge_type": "Girder",
            "material": "Prestressed Concrete",
            "description": "Multi-span prestressed concrete girder flyover constructed in 2012. Heavy urban vehicular traffic."
        },
        {
            "bridge_id": "BR-MH-PUN-02",
            "name": "Bund Garden Heritage River Bridge",
            "location": "Mula-Mutha River, Pune (18.5362° N, 73.8860° E)",
            "bridge_type": "Arch",
            "material": "Stone Masonry & Reinforced Concrete Piers",
            "description": "Historic masonry arch bridge with concrete reinforced piers. Subjected to seasonal monsoon flooding."
        },
        {
            "bridge_id": "BR-MH-MUM-03",
            "name": "Vashi Creek Superstructure Viaduct",
            "location": "Thane Creek, Navi Mumbai (19.0625° N, 72.9912° E)",
            "bridge_type": "Cable-stayed",
            "material": "High-Performance Concrete & Structural Steel",
            "description": "Marine environment exposure bridge viaduct with severe saline and atmospheric chloride exposure."
        },
        {
            "bridge_id": "BR-MH-NAS-04",
            "name": "Godavari River Expressway Span",
            "location": "Nashik, Maharashtra (19.9975° N, 73.7898° E)",
            "bridge_type": "Truss-Composite",
            "material": "Reinforced Concrete Deck Slab on Steel Truss",
            "description": "Four-lane expressway bridge crossing the Godavari basin. Subject to heavy freight axle loads."
        }
    ]

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    created_bridges = []
    for b_data in bridges_data:
        existing = db.query(Bridge).filter(Bridge.bridge_id == b_data["bridge_id"]).first()
        if not existing:
            bridge = Bridge(**b_data, registration_date=now_utc - datetime.timedelta(days=120))
            db.add(bridge)
            db.commit()
            db.refresh(bridge)
            created_bridges.append(bridge)
            print(f"[Seed] Created Bridge: {bridge.name}")
        else:
            created_bridges.append(existing)

    # 3. Create Sample Inspections and Detections
    if created_bridges:
        b1 = created_bridges[0]
        # Earlier inspection (baseline)
        if not db.query(Inspection).filter(Inspection.bridge_id == b1.id).first():
            insp1 = Inspection(
                bridge_id=b1.id,
                inspection_date=now_utc - datetime.timedelta(days=60),
                inspector_name="Bhavesh Chavan (Field Inspector)",
                method="Image",
                status="Completed",
                overall_severity="Minor",
                crack_count=1,
                summary="Routine baseline aerial survey. Single isolated longitudinal hairline crack observed on Pier 3 cap."
            )
            db.add(insp1)
            db.commit()
            db.refresh(insp1)

            det1 = Detection(
                inspection_id=insp1.id,
                crack_id="CRACK-001",
                confidence=0.88,
                bbox_x1=120.0,
                bbox_y1=180.0,
                bbox_x2=280.0,
                bbox_y2=240.0,
                pixel_area=420.0,
                pixel_length=160.0,
                pixel_width=2.1
            )
            db.add(det1)
            db.commit()
            db.refresh(det1)

            sev1 = SeverityAssessment(
                inspection_id=insp1.id,
                detection_id=det1.id,
                category="Minor",
                score=2.8,
                reason="Isolated hairline crack along tensile zone. Well within concrete shrinkage bounds.",
                assessment_method="Rule-based Multi-parameter Crack Analysis"
            )
            db.add(sev1)

            # Recent inspection (showing crack propagation / historical comparison)
            insp2 = Inspection(
                bridge_id=b1.id,
                inspection_date=now_utc - datetime.timedelta(days=5),
                inspector_name="Ganesh Jadhav (Field Inspector)",
                method="Image",
                status="Completed",
                overall_severity="Moderate",
                crack_count=2,
                summary="Follow-up inspection detected crack widening and a secondary diagonal branch near the bearing seat."
            )
            db.add(insp2)
            db.commit()
            db.refresh(insp2)

            det2_a = Detection(
                inspection_id=insp2.id,
                crack_id="CRACK-001",
                confidence=0.92,
                bbox_x1=115.0,
                bbox_y1=175.0,
                bbox_x2=310.0,
                bbox_y2=250.0,
                pixel_area=950.0,
                pixel_length=210.0,
                pixel_width=3.8
            )
            det2_b = Detection(
                inspection_id=insp2.id,
                crack_id="CRACK-002",
                confidence=0.84,
                bbox_x1=340.0,
                bbox_y1=260.0,
                bbox_x2=480.0,
                bbox_y2=320.0,
                pixel_area=720.0,
                pixel_length=150.0,
                pixel_width=3.2
            )
            db.add_all([det2_a, det2_b])
            db.commit()

            sev2_a = SeverityAssessment(
                inspection_id=insp2.id,
                detection_id=det2_a.id,
                category="Moderate",
                score=5.6,
                reason="Crack width profile increased; propagation toward girder connection requires scheduled monitoring.",
                assessment_method="Rule-based Multi-parameter Crack Analysis"
            )
            sev2_b = SeverityAssessment(
                inspection_id=insp2.id,
                detection_id=det2_b.id,
                category="Moderate",
                score=4.9,
                reason="Secondary branching crack observed under dynamic live loading.",
                assessment_method="Rule-based Multi-parameter Crack Analysis"
            )
            db.add_all([sev2_a, sev2_b])
            db.commit()

            # Create Inspection Report
            rpt = InspectionReport(
                inspection_id=insp2.id,
                report_number="RPT-0002-20261120",
                title=f"Structural Crack Inspection Report - {b1.name}",
                generated_date=now_utc,
                ai_summary="Automated computer vision scan completed. Two crack defects localized with Moderate aggregate severity.",
                status="Approved"
            )
            db.add(rpt)
            db.commit()
            print("[Seed] Created realistic inspection history and report records for demo.")

    db.close()
    print("[Seed] Database seeding completed successfully.")

if __name__ == "__main__":
    seed_database()

