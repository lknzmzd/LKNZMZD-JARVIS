import json
from assistant import ask_jarvis_about_image
from vision import get_camera_data_url, get_screenshot_data_url


def _extract_json(text: str):
    text = text.strip()

    try:
        return json.loads(text)
    except Exception:
        pass

    if "```" in text:
        parts = text.split("```")
        for part in parts:
            cleaned = part.strip()
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
            try:
                return json.loads(cleaned)
            except Exception:
                continue

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start:end + 1]
        try:
            return json.loads(candidate)
        except Exception:
            pass

    return None


def analyze_room_camera_structured(camera_name: str = "room_camera"):
    image_url = get_camera_data_url()
    if not image_url:
        return {
            "success": False,
            "message": f"Could not capture camera frame for {camera_name}."
        }

    prompt = f"""
Analyze this image from camera '{camera_name}' and return ONLY valid JSON.

Schema:
{{
  "people": [
    {{
      "name": "unknown_person",
      "location": "short location description",
      "confidence": 0.0,
      "recognized": false,
      "notes": "short note"
    }}
  ],
  "objects": [
    {{
      "name": "object name",
      "location": "short location description",
      "confidence": 0.0,
      "notes": "short note"
    }}
  ],
  "scene_summary": "one short sentence"
}}

Rules:
- Return only JSON
- Keep names simple
- Use empty arrays if nothing is found
- Do not invent exact identities
"""

    raw = ask_jarvis_about_image(prompt, image_url)
    parsed = _extract_json(raw)

    if not parsed:
        return {
            "success": False,
            "message": "Could not parse structured perception output.",
            "raw": raw,
        }

    parsed.setdefault("people", [])
    parsed.setdefault("objects", [])
    parsed.setdefault("scene_summary", "")

    return {
        "success": True,
        "data": parsed,
        "raw": raw,
        "camera_name": camera_name,
    }


def analyze_screen_structured():
    image_url = get_screenshot_data_url()
    if not image_url:
        return {
            "success": False,
            "message": "Could not capture screen."
        }

    prompt = """
Analyze this computer screen and return ONLY valid JSON.

Schema:
{
  "apps_visible": ["app1", "app2"],
  "main_content": "short summary",
  "possible_errors": ["error1", "error2"]
}

Rules:
- Return only JSON
- Keep it short
- Use empty arrays if needed
"""

    raw = ask_jarvis_about_image(prompt, image_url)
    parsed = _extract_json(raw)

    if not parsed:
        return {
            "success": False,
            "message": "Could not parse structured screen output.",
            "raw": raw,
        }

    parsed.setdefault("apps_visible", [])
    parsed.setdefault("main_content", "")
    parsed.setdefault("possible_errors", [])

    return {
        "success": True,
        "data": parsed,
        "raw": raw,
    }