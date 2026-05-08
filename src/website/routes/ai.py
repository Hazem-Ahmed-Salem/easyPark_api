from fastapi import (
    APIRouter, 
    Request,
    UploadFile,
    File,
    HTTPException,
    Form,
)
from src.website.dependencies import templates
import base64
import httpx

from uuid import uuid4
from pathlib import Path


router = APIRouter(tags=["Website"])

UPLOAD_DIR = Path("uploads/results")

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)



@router.get("/ai-lab")
async def dashboard(request: Request):

    garages = [
        {"name": "Garage A", "spots": 10},
        {"name": "Garage B", "spots": 5},
    ]
    
    return templates.TemplateResponse(
        "plate_detector.html",
        {
            "request": request,
            "garages": garages
        }
    )
    


@router.post("/api/detect-plate")
async def detect_plate_proxy(

    image: UploadFile | None = File(default=None),

    use_default: str | None = Form(default=None),
):

    try:

        # ===== PREPARE REQUEST =====

        files = None
        form_data = {}

        # ===== DEFAULT IMAGE =====

        if use_default == "true":

            form_data["use_default"] = "true"

        # ===== UPLOADED IMAGE =====

        elif image is not None:

            contents = await image.read()

            files = {
                "image": (
                    image.filename,
                    contents,
                    image.content_type
                )
            }

        else:

            raise HTTPException(
                status_code=400,
                detail="No image provided"
            )

        # ===== CALL AI SERVICE =====

        async with httpx.AsyncClient(
            timeout=60.0
        ) as client:

            response = await client.post(
                "http://ai-service:8080/detect-plate",

                files=files,

                data=form_data
            )

        # ===== VALIDATE RESPONSE =====

        if response.status_code != 200:

            raise HTTPException(
                status_code=response.status_code,
                detail=response.text
            )

        payload = response.json()

        # ===== AI FAILURE =====

        if not payload.get("success"):

            return {
                "success": False,
                "error": payload.get(
                    "error",
                    "Detection failed"
                )
            }

        data = payload["data"]

        # ===== DECODE ORIGINAL =====

        original_bytes = base64.b64decode(
            data["original_image_base64"]
        )

        # ===== DECODE ANNOTATED =====

        annotated_bytes = base64.b64decode(
            data["annotated_image_base64"]
        )

        # ===== FILENAMES =====

        original_filename = (
            f"original_{uuid4()}.jpg"
        )

        annotated_filename = (
            f"annotated_{uuid4()}.jpg"
        )

        # ===== PATHS =====

        original_path = (
            UPLOAD_DIR / original_filename
        )

        annotated_path = (
            UPLOAD_DIR / annotated_filename
        )

        # ===== SAVE ORIGINAL =====

        with open(original_path, "wb") as f:
            f.write(original_bytes)

        # ===== SAVE ANNOTATED =====

        with open(annotated_path, "wb") as f:
            f.write(annotated_bytes)

        # ===== SUCCESS RESPONSE =====

        return {

            "success": True,

            "original_image_url":
                f"/uploads/results/{original_filename}",

            "annotated_image_url":
                f"/uploads/results/{annotated_filename}",

            "plate_text":
                data["plate_text"],

            "confidence":
                data["confidence"]
        }

    # ===== PASS THROUGH HTTP ERRORS =====

    except HTTPException:
        raise

    # ===== UNEXPECTED ERRORS =====

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
        
@router.post("/api/detect-cars")
async def detect_cars_website(

    image: UploadFile | None = File(default=None),

    use_default: str | None = Form(default=None),
):

    try:

        # =================================================
        # PREPARE REQUEST
        # =================================================

        files = None
        form_data = {}

        # =================================================
        # DEFAULT IMAGE
        # =================================================

        if use_default == "true":

            form_data["use_default"] = "true"

        # =================================================
        # UPLOADED IMAGE
        # =================================================

        elif image is not None:

            contents = await image.read()

            files = {
                "image": (
                    image.filename,
                    contents,
                    image.content_type
                )
            }

        # =================================================
        # NO IMAGE PROVIDED
        # =================================================

        else:

            raise HTTPException(
                status_code=400,
                detail="No image provided"
            )

        # =================================================
        # CALL AI SERVICE
        # =================================================

        async with httpx.AsyncClient(
            timeout=60.0
        ) as client:

            response = await client.post(
                "http://ai-service:8080/detect-car",
                files=files,
                data=form_data
            )

        # =================================================
        # VALIDATE RESPONSE
        # =================================================

        if response.status_code != 200:

            raise HTTPException(
                status_code=response.status_code,
                detail=response.text
            )

        payload = response.json()

        # =================================================
        # AI FAILURE
        # =================================================

        if not payload.get("success"):

            return {
                "success": False,
                "error": payload.get(
                    "error",
                    "Detection failed"
                )
            }

        data = payload["data"]

        # =================================================
        # DECODE ORIGINAL IMAGE
        # =================================================

        original_bytes = base64.b64decode(
            data["original_image_base64"]
        )

        # =================================================
        # DECODE ANNOTATED IMAGE
        # =================================================

        annotated_bytes = base64.b64decode(
            data["annotated_image_base64"]
        )

        # =================================================
        # FILENAMES
        # =================================================

        original_filename = (
            f"original_{uuid4()}.jpg"
        )

        annotated_filename = (
            f"annotated_{uuid4()}.jpg"
        )

        # =================================================
        # PATHS
        # =================================================

        original_path = (
            UPLOAD_DIR / original_filename
        )

        annotated_path = (
            UPLOAD_DIR / annotated_filename
        )

        # =================================================
        # SAVE ORIGINAL IMAGE
        # =================================================

        with open(original_path, "wb") as f:
            f.write(original_bytes)

        # =================================================
        # SAVE ANNOTATED IMAGE
        # =================================================

        with open(annotated_path, "wb") as f:
            f.write(annotated_bytes)

        # =================================================
        # DETECTION STATS
        # =================================================

        detections = data["detections"]

        car_count = 0
        bus_count = 0
        truck_count = 0

        confidences = []

        for det in detections:

            label = det["label"]

            confidence = det["confidence"]

            confidences.append(confidence)

            if label == "car":
                car_count += 1

            elif label == "bus":
                bus_count += 1

            elif label == "truck":
                truck_count += 1

        # =================================================
        # TOTAL COUNT
        # =================================================

        total_count = (
            car_count +
            bus_count +
            truck_count
        )

        # =================================================
        # AVG CONFIDENCE
        # =================================================

        avg_confidence = (
            sum(confidences) / len(confidences)
            if confidences else 0
        )

        # =================================================
        # SUCCESS RESPONSE
        # =================================================

        return {

            "success": True,

            "original_image_url":
                f"/uploads/results/{original_filename}",

            "annotated_image_url":
                f"/uploads/results/{annotated_filename}",

            "total_count":
                total_count,

            "car_count":
                car_count,

            "bus_count":
                bus_count,

            "truck_count":
                truck_count,

            "avg_confidence":
                round(avg_confidence, 4),

            "detections":
                detections
        }

    # =====================================================
    # PASS THROUGH HTTP ERRORS
    # =====================================================

    except HTTPException:
        raise

    # =====================================================
    # UNEXPECTED ERRORS
    # =====================================================

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )