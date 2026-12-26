import base64
import os
import sys
import cv2
import numpy as np
from fastapi.testclient import TestClient

sys.path.insert(0, "./backend")


def _make_crack_image_bytes() -> bytes:
    img = np.full((320, 320, 3), 160, dtype=np.uint8)
    rng = np.random.default_rng(42)
    noise = rng.integers(-15, 16, (320, 320, 3), dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    pts = np.array([[40, 80], [110, 120], [180, 145], [240, 210], [280, 260]], np.int32)
    cv2.polylines(img, [pts], False, (35, 35, 35), 4)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def _make_crack_video_bytes() -> bytes:
    path = "./storage/uploads/_test_clip.mp4"
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (240, 240))
    frame = np.full((240, 240, 3), 165, dtype=np.uint8)
    cv2.line(frame, (30, 50), (200, 190), (30, 30, 30), 4)
    for _ in range(10):
        writer.write(frame)
    writer.release()
    with open(path, "rb") as f:
        data = f.read()
    os.remove(path)
    return data


def test_full_pipeline():
    print("=" * 60)
    print("  FULL END-TO-END SYSTEM INTEGRATION TEST SUITE")
    print("=" * 60)

    from app.main import app
    client = TestClient(app)

    # 1. Verify Protected Route Rejection (401 without token)
    unauth = client.get("/api/bridges")
    assert unauth.status_code == 401, f"Expected 401 without token, got {unauth.status_code}"
    print("[OK] Protected routes reject unauthenticated requests (401).")

    # 2. Authenticate with seeded engineer
    login_res = client.post("/api/auth/login", json={
        "email": "engineer@bridgeinspect.ai",
        "password": "Admin@1234",
    })
    assert login_res.status_code == 200, login_res.text
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200
    print(f"[OK] JWT Auth verified for {me_res.json()['email']}.")

    # 3. Bridge CRUD
    create_b = client.post("/api/bridges", headers=headers, json={
        "bridge_id": "BR-TEST-99",
        "name": "Test Integration Viaduct",
        "location": "Pune Test Span",
        "bridge_type": "Girder",
        "material": "Reinforced Concrete",
        "description": "Automated test bridge",
    })
    assert create_b.status_code == 200, create_b.text
    b_id = create_b.json()["id"]
    upd_b = client.put(f"/api/bridges/{b_id}", headers=headers, json={"name": "Test Viaduct Updated"})
    assert upd_b.status_code == 200 and upd_b.json()["name"] == "Test Viaduct Updated"
    print(f"[OK] Bridge CRUD verified (id={b_id}).")

    # 4. Image Detection + Segmentation + DB Persistence
    img_bytes = _make_crack_image_bytes()
    det_res = client.post(
        "/api/detection/image",
        headers=headers,
        files={"file": ("crack_test.jpg", img_bytes, "image/jpeg")},
        data={"bridge_id": str(b_id), "conf_threshold": "0.20", "mm_per_pixel": "0.15"},
    )
    assert det_res.status_code == 200, det_res.text
    det_json = det_res.json()
    assert det_json["crack_count"] >= 1
    assert det_json["calibrated"] is True
    insp_id = det_json["inspection"]["inspection_id"]
    print(f"[OK] Image Detection & Segmentation verified ({det_json['crack_count']} crack(s), Inspection #{insp_id}).")

    # 5. Dedicated /api/segmentation/image endpoint
    seg_res = client.post(
        "/api/segmentation/image",
        headers=headers,
        files={"file": ("seg_test.jpg", img_bytes, "image/jpeg")},
    )
    assert seg_res.status_code == 200, seg_res.text
    print("[OK] Dedicated /api/segmentation/image verified.")

    # 6. Video Processing
    vid_bytes = _make_crack_video_bytes()
    vid_res = client.post(
        "/api/detection/video",
        headers=headers,
        files={"file": ("clip.mp4", vid_bytes, "video/mp4")},
        data={"sample_rate": "5", "conf_threshold": "0.20"},
    )
    assert vid_res.status_code == 200, vid_res.text
    assert vid_res.json()["sampled_frames"] >= 1
    print(f"[OK] Video analysis verified ({vid_res.json()['sampled_frames']} sampled frames).")

    # 7. Live Camera WebSocket
    frame_b64 = base64.b64encode(img_bytes).decode("utf-8")
    with client.websocket_connect(f"/api/detection/live?token={token}") as ws:
        ws.send_json({
            "frame_data": f"data:image/jpeg;base64,{frame_b64}",
            "timestamp": 12345.0,
            "conf_threshold": 0.20,
            "perform_segmentation": True,
        })
        ws_resp = ws.receive_json()
        assert "detections" in ws_resp and "fps" in ws_resp
    print(f"[OK] Live WebSocket detection verified ({ws_resp['crack_count']} live crack(s)).")

    # 8. Severity Override & Inspection Detail
    insp_detail = client.get(f"/api/inspections/{insp_id}", headers=headers).json()
    sev_id = insp_detail["severity_assessments"][0]["id"]
    ov_res = client.post(
        f"/api/inspections/severity/{sev_id}/override",
        headers=headers,
        json={"category": "Major", "engineer_notes": "Verified wide crack", "reviewer_name": "Prof. Dr. B. Phulpagar"},
    )
    assert ov_res.status_code == 200 and ov_res.json()["is_overridden"] is True
    print("[OK] Engineer severity override verified.")

    # 9. Historical Comparison
    hist_res = client.get(f"/api/bridges/{b_id}/history", headers=headers)
    assert hist_res.status_code == 200 and len(hist_res.json()["inspections"]) >= 1
    print("[OK] Historical timeline verified.")

    # 10. Qdrant RAG Assistant
    chat_res = client.post("/api/chat", headers=headers, json={"content": "Summarize the latest bridge inspection."})
    assert chat_res.status_code == 200
    assert len(chat_res.json()["sources"]) > 0
    print("[OK] Qdrant RAG Assistant query verified.")

    # 11. 17-Section Report & Binary PDF Generation
    rpt_res = client.post("/api/reports/generate", headers=headers, json={"inspection_id": insp_id})
    assert rpt_res.status_code == 200, rpt_res.text
    rpt_id = rpt_res.json()["id"]
    pdf_res = client.get(f"/api/reports/{rpt_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content[:4] == b"%PDF"
    print(f"[OK] Binary PDF report generation verified ({len(pdf_res.content)} bytes).")

    # 12. Model Status, Honest Metrics, and Runtime Config
    st_res = client.get("/api/model/status", headers=headers)
    met_res = client.get("/api/model/metrics", headers=headers)
    cfg_res = client.get("/api/model/config", headers=headers)
    assert st_res.status_code == 200 and met_res.status_code == 200 and cfg_res.status_code == 200
    print(f"[OK] Model status & metrics verified (evaluated={met_res.json()['evaluated']}).")

    # Cleanup test bridge
    del_b = client.delete(f"/api/bridges/{b_id}", headers=headers)
    assert del_b.status_code == 200
    print("[OK] Cleaned up temporary test bridge.")

    print("=" * 60)
    print("  ALL INTEGRATION TESTS PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    test_full_pipeline()
