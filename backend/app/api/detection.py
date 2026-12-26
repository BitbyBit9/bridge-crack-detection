import os
import cv2
import json
import time
import base64
import uuid
import numpy as np
from fastapi import APIRouter, Depends, UploadFile, File, Form, WebSocket, WebSocketDisconnect, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.config import settings
from app.core.security import decode_access_token
from app.models.models import Inspection, InspectionMedia, Detection, SegmentationResult, SeverityAssessment, Bridge, User
from app.detection.detector import detector
from app.segmentation.segmenter import segmenter
from app.severity.engine import SeverityEngine
from app.api.auth import get_current_user

router = APIRouter(tags=["Computer Vision Detection"])

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
ALLOWED_VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv"}


def _validate_upload(filename: str, contents: bytes, allowed_exts: set, max_mb: int):
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(allowed_exts))}",
        )
    if len(contents) > max_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed limit of {max_mb} MB",
        )


def _run_image_pipeline(
    image: np.ndarray,
    filename: str,
    raw_contents: bytes,
    conf_threshold: float,
    mm_per_pixel: Optional[float],
    bridge_id: Optional[int],
    inspector_name: str,
    method: str,
    db: Session
):
    start_time = time.time()
    height, width = image.shape[:2]
    unique_id = str(uuid.uuid4())[:8]
    safe_name = os.path.basename(filename or "capture.jpg")
    raw_filename = f"raw_{unique_id}_{safe_name}"
    raw_filepath = os.path.join(settings.UPLOAD_DIR, raw_filename)

    with open(raw_filepath, "wb") as f:
        f.write(raw_contents)

    t0 = time.time()
    raw_detections = detector.detect(image, conf_threshold=conf_threshold)
    det_latency_ms = (time.time() - t0) * 1000

    detections_output = []
    defect_assessments = []
    combined_mask = np.zeros((height, width), dtype=np.uint8)

    for det in raw_detections:
        bbox = det["bbox"]
        seg_res = segmenter.segment_detection(image, bbox)
        combined_mask = cv2.bitwise_or(combined_mask, seg_res["mask"])

        phys_len_mm = round(seg_res["pixel_length"] * mm_per_pixel, 2) if mm_per_pixel else None
        phys_wid_mm = round(seg_res["pixel_width"] * mm_per_pixel, 2) if mm_per_pixel else None

        sev_res = SeverityEngine.assess_defect(
            pixel_area=seg_res["pixel_area"],
            pixel_length=seg_res["pixel_length"],
            pixel_width=seg_res["pixel_width"],
            confidence=det["confidence"],
            physical_width_mm=phys_wid_mm,
        )
        defect_assessments.append(sev_res)

        detections_output.append({
            "crack_id": det["crack_id"],
            "confidence": det["confidence"],
            "bbox": bbox,
            "pixel_area": seg_res["pixel_area"],
            "pixel_length": seg_res["pixel_length"],
            "pixel_width": seg_res["pixel_width"],
            "physical_length_mm": phys_len_mm,
            "physical_width_mm": phys_wid_mm,
            "polygons": seg_res["polygons"],
            "severity": sev_res,
        })

    annotated = detector.draw_detections(image, raw_detections)
    annotated = segmenter.overlay_segmentation(annotated, combined_mask)

    annotated_filename = f"annotated_{unique_id}_{safe_name}"
    if not annotated_filename.lower().endswith((".jpg", ".jpeg", ".png")):
        annotated_filename += ".jpg"
    annotated_filepath = os.path.join(settings.DETECTION_DIR, annotated_filename)
    cv2.imwrite(annotated_filepath, annotated)

    mask_filename = f"mask_{unique_id}.png"
    mask_filepath = os.path.join(settings.DETECTION_DIR, mask_filename)
    cv2.imwrite(mask_filepath, combined_mask)

    _, buffer = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 85])
    annotated_b64 = base64.b64encode(buffer).decode("utf-8")
    _, mask_buffer = cv2.imencode(".png", combined_mask)
    mask_b64 = base64.b64encode(mask_buffer).decode("utf-8")

    aggregate_sev = SeverityEngine.assess_inspection_aggregate(defect_assessments)
    total_time_ms = (time.time() - start_time) * 1000

    inspection_record = None
    if bridge_id:
        bridge = db.query(Bridge).filter(Bridge.id == bridge_id).first()
        if not bridge:
            raise HTTPException(status_code=404, detail=f"Bridge {bridge_id} not found")

        insp = Inspection(
            bridge_id=bridge_id,
            inspector_name=inspector_name,
            method=method,
            status="Completed",
            overall_severity=aggregate_sev["overall_category"],
            crack_count=len(detections_output),
            summary=aggregate_sev["summary"],
        )
        db.add(insp)
        db.commit()
        db.refresh(insp)

        media = InspectionMedia(
            inspection_id=insp.id,
            media_type="image",
            file_path=raw_filepath,
            annotated_path=annotated_filepath,
            filename=safe_name,
        )
        db.add(media)
        db.commit()
        db.refresh(media)

        for d in detections_output:
            bbox = d["bbox"]
            det_model = Detection(
                inspection_id=insp.id,
                media_id=media.id,
                crack_id=d["crack_id"],
                confidence=d["confidence"],
                bbox_x1=bbox[0],
                bbox_y1=bbox[1],
                bbox_x2=bbox[2],
                bbox_y2=bbox[3],
                pixel_area=d["pixel_area"],
                pixel_length=d["pixel_length"],
                pixel_width=d["pixel_width"],
                physical_length_mm=d["physical_length_mm"],
                physical_width_mm=d["physical_width_mm"],
            )
            db.add(det_model)
            db.commit()
            db.refresh(det_model)

            seg_model = SegmentationResult(
                detection_id=det_model.id,
                mask_path=f"/storage/detections/{mask_filename}",
                polygon_data=d["polygons"],
                contour_count=len(d["polygons"]),
            )
            db.add(seg_model)

            sev_data = d["severity"]
            sev_model = SeverityAssessment(
                inspection_id=insp.id,
                detection_id=det_model.id,
                category=sev_data["category"],
                score=sev_data["score"],
                reason=sev_data["reason"],
                supporting_evidence=sev_data["evidence"],
                assessment_method=sev_data["method"],
            )
            db.add(sev_model)

        db.commit()
        inspection_record = {
            "inspection_id": insp.id,
            "bridge_id": insp.bridge_id,
            "status": insp.status,
        }

    return {
        "success": True,
        "filename": safe_name,
        "image_dimensions": {"width": width, "height": height},
        "crack_count": len(detections_output),
        "detections": detections_output,
        "aggregate_severity": aggregate_sev,
        "processing_time_ms": round(total_time_ms, 1),
        "detection_latency_ms": round(det_latency_ms, 1),
        "annotated_image_b64": f"data:image/jpeg;base64,{annotated_b64}",
        "mask_image_b64": f"data:image/png;base64,{mask_b64}",
        "annotated_file_url": f"/storage/detections/{annotated_filename}",
        "mask_file_url": f"/storage/detections/{mask_filename}",
        "raw_file_url": f"/storage/uploads/{raw_filename}",
        "inspection": inspection_record,
        "calibrated": mm_per_pixel is not None,
        "disclaimer": SeverityEngine.DISCLAIMER,
    }


@router.post("/detection/image")
async def detect_image(
    file: UploadFile = File(...),
    bridge_id: Optional[int] = Form(None),
    inspector_name: Optional[str] = Form(None),
    conf_threshold: Optional[float] = Form(0.25),
    mm_per_pixel: Optional[float] = Form(None),
    method: Optional[str] = Form("Image Upload"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    contents = await file.read()
    _validate_upload(file.filename, contents, ALLOWED_IMAGE_EXTS, settings.MAX_IMAGE_SIZE_MB)
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Corrupted or unreadable image file")

    return _run_image_pipeline(
        image=image,
        filename=file.filename,
        raw_contents=contents,
        conf_threshold=conf_threshold or settings.DEFAULT_CONFIDENCE_THRESHOLD,
        mm_per_pixel=mm_per_pixel,
        bridge_id=bridge_id,
        inspector_name=inspector_name or current_user.full_name,
        method=method or "Image Upload",
        db=db,
    )


@router.post("/segmentation/image")
async def segment_image_endpoint(
    file: UploadFile = File(...),
    conf_threshold: Optional[float] = Form(0.25),
    mm_per_pixel: Optional[float] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Dedicated endpoint for pixel-level crack segmentation and morphometry (per spec Section 21)."""
    contents = await file.read()
    _validate_upload(file.filename, contents, ALLOWED_IMAGE_EXTS, settings.MAX_IMAGE_SIZE_MB)
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Corrupted or unreadable image file")

    return _run_image_pipeline(
        image=image,
        filename=file.filename,
        raw_contents=contents,
        conf_threshold=conf_threshold or settings.DEFAULT_CONFIDENCE_THRESHOLD,
        mm_per_pixel=mm_per_pixel,
        bridge_id=None,
        inspector_name=current_user.full_name,
        method="Segmentation",
        db=db,
    )


@router.post("/detection/video")
async def detect_video(
    file: UploadFile = File(...),
    bridge_id: Optional[int] = Form(None),
    inspector_name: Optional[str] = Form(None),
    sample_rate: Optional[int] = Form(5),
    conf_threshold: Optional[float] = Form(0.25),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    contents = await file.read()
    _validate_upload(file.filename, contents, ALLOWED_VIDEO_EXTS, settings.MAX_VIDEO_SIZE_MB)

    unique_id = str(uuid.uuid4())[:8]
    safe_name = os.path.basename(file.filename or "survey.mp4")
    video_filename = f"video_{unique_id}_{safe_name}"
    video_path = os.path.join(settings.UPLOAD_DIR, video_filename)

    with open(video_path, "wb") as f:
        f.write(contents)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise HTTPException(status_code=400, detail="Could not decode video file")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    out_filename = f"annotated_{unique_id}_{os.path.splitext(safe_name)[0]}.mp4"
    out_path = os.path.join(settings.DETECTION_DIR, out_filename)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out_writer = cv2.VideoWriter(out_path, fourcc, max(1.0, fps / max(1, sample_rate)), (width, height))

    frame_idx = 0
    sampled_count = 0
    total_cracks_detected = 0
    max_cracks_in_frame = 0
    frame_timeline = []
    sample_snapshots = []
    saved_detections = []

    t0 = time.time()
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret or frame_idx > 450:
            break

        if frame_idx % max(1, sample_rate) == 0:
            timestamp_sec = round(frame_idx / fps, 2)
            raw_dets = detector.detect(frame, conf_threshold=conf_threshold)
            det_count = len(raw_dets)
            total_cracks_detected += det_count
            max_cracks_in_frame = max(max_cracks_in_frame, det_count)

            annotated_frame = detector.draw_detections(frame, raw_dets)
            cv2.putText(
                annotated_frame,
                f"Time: {timestamp_sec:.2f}s | Cracks: {det_count}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 255),
                2,
            )
            out_writer.write(annotated_frame)

            # Save up to 4 representative keyframe thumbnails with cracks for instant web preview
            if det_count > 0 and len(sample_snapshots) < 4:
                snap_name = f"vidframe_{unique_id}_{frame_idx}.jpg"
                cv2.imwrite(os.path.join(settings.DETECTION_DIR, snap_name), annotated_frame)
                sample_snapshots.append({
                    "frame": frame_idx,
                    "timestamp_sec": timestamp_sec,
                    "crack_count": det_count,
                    "url": f"/storage/detections/{snap_name}",
                })

            for d in raw_dets:
                if len(saved_detections) < 25:
                    seg = segmenter.segment_detection(frame, d["bbox"])
                    sev = SeverityEngine.assess_defect(
                        pixel_area=seg["pixel_area"],
                        pixel_length=seg["pixel_length"],
                        pixel_width=seg["pixel_width"],
                        confidence=d["confidence"],
                    )
                    saved_detections.append((frame_idx, d, seg, sev))

            frame_timeline.append({
                "frame": frame_idx,
                "timestamp_sec": timestamp_sec,
                "crack_count": det_count,
            })
            sampled_count += 1

        frame_idx += 1

    cap.release()
    out_writer.release()
    total_proc_time = time.time() - t0

    severity_cat = "Major" if max_cracks_in_frame >= 3 else ("Moderate" if max_cracks_in_frame >= 1 else "Minor")

    inspection_record = None
    if bridge_id:
        bridge = db.query(Bridge).filter(Bridge.id == bridge_id).first()
        if bridge:
            insp = Inspection(
                bridge_id=bridge_id,
                inspector_name=inspector_name or current_user.full_name,
                method="Video Analysis",
                status="Completed",
                overall_severity=severity_cat,
                crack_count=total_cracks_detected,
                summary=f"Video inspection sampled {sampled_count} frames (every {sample_rate} frames). Peak {max_cracks_in_frame} crack(s) in a single frame.",
            )
            db.add(insp)
            db.commit()
            db.refresh(insp)

            media = InspectionMedia(
                inspection_id=insp.id,
                media_type="video",
                file_path=video_path,
                annotated_path=out_path,
                filename=safe_name,
            )
            db.add(media)
            db.commit()
            db.refresh(media)

            for f_idx, d, seg, sev in saved_detections:
                bbox = d["bbox"]
                det_m = Detection(
                    inspection_id=insp.id,
                    media_id=media.id,
                    crack_id=f"{d['crack_id']}-F{f_idx}",
                    confidence=d["confidence"],
                    bbox_x1=bbox[0],
                    bbox_y1=bbox[1],
                    bbox_x2=bbox[2],
                    bbox_y2=bbox[3],
                    pixel_area=seg["pixel_area"],
                    pixel_length=seg["pixel_length"],
                    pixel_width=seg["pixel_width"],
                )
                db.add(det_m)
                db.commit()
                db.refresh(det_m)

                db.add(SeverityAssessment(
                    inspection_id=insp.id,
                    detection_id=det_m.id,
                    category=sev["category"],
                    score=sev["score"],
                    reason=sev["reason"],
                    supporting_evidence=sev["evidence"],
                    assessment_method=sev["method"],
                ))
            db.commit()
            inspection_record = {"inspection_id": insp.id, "bridge_id": insp.bridge_id}

    return {
        "success": True,
        "video_filename": safe_name,
        "total_frames": frame_idx,
        "sampled_frames": sampled_count,
        "sampling_interval": sample_rate,
        "processing_time_sec": round(total_proc_time, 2),
        "total_crack_instances": total_cracks_detected,
        "max_cracks_per_frame": max_cracks_in_frame,
        "overall_severity": severity_cat,
        "annotated_video_url": f"/storage/detections/{out_filename}",
        "keyframe_snapshots": sample_snapshots,
        "frame_timeline": frame_timeline,
        "inspection": inspection_record,
        "disclaimer": SeverityEngine.DISCLAIMER,
    }


@router.websocket("/detection/live")
async def websocket_live_detection(websocket: WebSocket, token: Optional[str] = Query(None)):
    """
    Live Camera WebSocket Stream:
    Validates optional JWT query token, receives browser webcam frames,
    runs crack detection + segmentation, and returns bounding boxes, polygons, FPS & latency.
    """
    if token:
        payload = decode_access_token(token)
        if not payload:
            await websocket.close(code=1008)
            return

    await websocket.accept()
    last_time = time.time()

    try:
        while True:
            data_text = await websocket.receive_text()
            req = json.loads(data_text)

            frame_data = req.get("frame_data", "")
            client_ts = req.get("timestamp", time.time())
            conf_thresh = req.get("conf_threshold", 0.25)
            do_seg = req.get("perform_segmentation", True)

            t_start = time.time()
            if "," in frame_data:
                frame_data = frame_data.split(",")[1]
            img_bytes = base64.b64decode(frame_data)
            nparr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if frame is None:
                await websocket.send_json({"error": "Failed to decode frame"})
                continue

            raw_dets = detector.detect(frame, conf_threshold=conf_thresh)
            results = []
            for det in raw_dets:
                bbox = det["bbox"]
                polygons = []
                pixel_area = 0.0
                pixel_length = 0.0
                pixel_width = 0.0

                if do_seg:
                    seg = segmenter.segment_detection(frame, bbox)
                    polygons = seg["polygons"]
                    pixel_area = seg["pixel_area"]
                    pixel_length = seg["pixel_length"]
                    pixel_width = seg["pixel_width"]

                sev = SeverityEngine.assess_defect(
                    pixel_area=pixel_area,
                    pixel_length=pixel_length,
                    pixel_width=pixel_width,
                    confidence=det["confidence"],
                )

                results.append({
                    "crack_id": det["crack_id"],
                    "confidence": det["confidence"],
                    "bbox": bbox,
                    "polygon": polygons,
                    "pixel_area": pixel_area,
                    "severity": sev["category"],
                })

            proc_ms = (time.time() - t_start) * 1000
            now = time.time()
            fps = round(1.0 / max(now - last_time, 1e-6), 1)
            last_time = now

            prelim_sev = (
                "Major" if any(r["severity"] == "Major" for r in results)
                else ("Moderate" if any(r["severity"] == "Moderate" for r in results) else "Minor")
            )

            await websocket.send_json({
                "timestamp": client_ts,
                "processing_time_ms": round(proc_ms, 1),
                "fps": min(60.0, fps),
                "crack_count": len(results),
                "detections": results,
                "preliminary_severity": prelim_sev,
                "disclaimer": SeverityEngine.DISCLAIMER,
            })

    except WebSocketDisconnect:
        print("[Live Camera] Client disconnected gracefully.")
    except Exception as e:
        print(f"[Live Camera] Error: {e}")
