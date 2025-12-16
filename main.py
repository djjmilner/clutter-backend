import base64
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from google.cloud import vision

app = FastAPI()

# --- 1. THE VISION "LENS" FEATURE ---
def analyze_image_with_vision(base64_image: str):
    """
    Decodes the image and sends it to Google Cloud Vision.
    Returns the detected box type: 'HERITAGE', 'MODERN', or 'UNKNOWN'.
    """
    try:
        client = vision.ImageAnnotatorClient()

        # Remove header if present (e.g., "data:image/jpeg;base64,")
        if "," in base64_image:
            base64_image = base64_image.split(",")[1]
            
        content = base64.b64decode(base64_image)
        image = vision.Image(content=content)

        # Detect Labels and Objects
        response = client.label_detection(image=image)
        labels = [label.description.lower() for label in response.label_annotations]
        
        # --- HEURISTICS BASED ON BOX BLIGHT REPORT ---
        
        # 1. HERITAGE (K2/K6) [cite: 292, 293]
        # These are red, traditional, and often listed.
        if "red telephone box" in labels or "payphone" in labels and "red" in labels:
            return "HERITAGE"
            
        # 2. DIGITAL HUBS (InLink) [cite: 277]
        # These are digital screens/advertising boards.
        if "digital signage" in labels or "billboard" in labels or "screen" in labels:
            return "MODERN_HUB"

        # 3. MODERN GLASS (KX100/KX+) [cite: 294]
        # These are the "glazed boxes of anodised aluminium".
        if "telephone booth" in labels or "glass" in labels or "structure" in labels:
            return "MODERN_GLASS"
            
        return "UNKNOWN"
        
    except Exception as e:
        print(f"Vision API Error: {e}")
        return "UNKNOWN"

# --- 2. THE LEGAL BRAIN ---
def get_legal_strategy(box_type, condition, is_active, has_asb, nearby_dist):
    
    # 1. USO Check [cite: 94]
    if nearby_dist > 400:
        return {
            "action": "STOP",
            "title": "Protected by USO",
            "message": "This box is the only one within 400m. It is protected by Ofcom rules."
        }

    # 2. Anti-Social Behaviour [cite: 365]
    if has_asb:
        return {
            "action": "CLOSURE_NOTICE",
            "title": "Report Anti-Social Behaviour",
            "legal_ref": "Anti-social Behaviour, Crime and Policing Act 2014",
            "template": "asb_closure"
        }

    # 3. Heritage Boxes (Repair Only) [cite: 441]
    if box_type == "HERITAGE":
        return {
            "action": "REPAIR_ORDER",
            "title": "Protect Heritage Asset",
            "legal_ref": "Section 215 Notice (Town & Country Planning Act 1990)",
            "template": "heritage_repair"
        }

    # 4. Modern Boxes (Removal Loophole) [cite: 266]
    # If post-1995 and unused, it breaches planning conditions.
    if box_type in ["MODERN_GLASS", "MODERN_HUB"] and not is_active:
        return {
            "action": "REMOVE_BREACH",
            "title": "Demand Removal (Breach of Condition)",
            "legal_ref": "GPDO 1995 / Section 187A Town & Country Planning Act",
            "template": "modern_removal"
        }

    # 5. Fallback Dilapidation [cite: 378]
    if condition == "dilapidated":
        return {
            "action": "CLEANUP",
            "title": "Report Dilapidation",
            "legal_ref": "Section 215 Notice",
            "template": "general_cleanup"
        }
    
    return {"action": "MANUAL", "title": "Contact Council", "message": "No clear legal breach detected."}

# --- 3. API ENDPOINT ---
class ScanRequest(BaseModel):
    lat: float
    lon: float
    image_base64: str  # The photo from the lens
    condition: str
    is_active: bool
    has_asb: bool

@app.post("/generate-action")
def generate_action(request: ScanRequest):
    # 1. AI Vision Analysis
    detected_type = analyze_image_with_vision(request.image_base64)
    
    # 2. Run Legal Strategy
    # (Simulated USO distance of 50m for this demo)
    strategy = get_legal_strategy(
        detected_type, 
        request.condition, 
        request.is_active, 
        request.has_asb, 
        50 
    )
    
    return {
        "detected_type": detected_type,
        "strategy": strategy,
        "email": {"to": "planning@council.gov.uk", "subject": "Draft Subject", "body": "Draft Body"} 
    }
