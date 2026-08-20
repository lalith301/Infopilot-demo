"""
InfoPilot - Flask API Server (demo build)
No auth, no tokens, no database — just the three things the presentation needs.

Endpoints:
  GET  /api/health
  GET  /api/doc-types
  POST /api/chat            → RAG + Agent
  POST /api/chat/stream     → RAG + Agent (streamed)
  POST /api/agentic-demo    → multi-agent orchestrator
  POST /api/generate-doc    → PDF drafting
  POST /api/transcribe      → voice input
"""

import os
import json
from flask import Flask, request, jsonify, send_file, Response, stream_with_context
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})


# ─── Health ───────────────────────────────────────────────────────────────────

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "InfoPilot API", "version": "demo"})


# ─── Doc types ────────────────────────────────────────────────────────────────

@app.route("/api/doc-types", methods=["GET"])
def doc_types():
    from document_gen import SUPPORTED_DOC_TYPES
    return jsonify({"doc_types": SUPPORTED_DOC_TYPES})


# ─── /api/chat ────────────────────────────────────────────────────────────────

@app.route("/api/chat", methods=["POST"])
def chat():
    data  = request.get_json(silent=True) or {}
    query = data.get("query", "").strip()

    if not query:
        return jsonify({"error": "Field 'query' is required."}), 400

    try:
        from agent import get_agent_answer
        result = get_agent_answer(query)
        return jsonify(result)
    except Exception as e:
        print(f"[chat] Error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chat/stream", methods=["POST"])
def chat_stream():
    data  = request.get_json(silent=True) or {}
    query = data.get("query", "").strip()

    if not query:
        return jsonify({"error": "Field 'query' is required."}), 400

    def generate():
        from agent import get_agent_answer_stream
        try:
            for event in get_agent_answer_stream(query):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            print(f"[chat_stream] Error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ─── /api/agentic-demo ────────────────────────────────────────────────────────

@app.route("/api/agentic-demo", methods=["POST"])
def agentic_demo():
    data = request.get_json(silent=True) or {}
    goal = data.get("goal", "").strip()

    if not goal:
        return jsonify({"error": "Field 'goal' is required."}), 400

    try:
        from orchestrator import run_agentic_demo
        result = run_agentic_demo(goal)
        return jsonify(result)
    except Exception as e:
        print(f"[agentic-demo] Error: {e}")
        return jsonify({"error": str(e)}), 500


# ─── /api/generate-doc ────────────────────────────────────────────────────────

@app.route("/api/generate-doc", methods=["POST"])
def generate_doc():
    data     = request.get_json(silent=True) or {}
    doc_type = data.get("doc_type", "").strip()
    fields   = data.get("fields", {})

    if not doc_type:
        return jsonify({"error": "Field 'doc_type' is required."}), 400
    if not isinstance(fields, dict) or not fields:
        return jsonify({"error": "Field 'fields' must be a non-empty object."}), 400

    try:
        from document_gen import generate_document, SUPPORTED_DOC_TYPES
        import io

        if doc_type not in SUPPORTED_DOC_TYPES:
            return jsonify({
                "error":     f"Unknown doc_type '{doc_type}'.",
                "supported": list(SUPPORTED_DOC_TYPES.keys()),
            }), 400

        pdf_bytes = generate_document(doc_type, fields)
        doc_title = SUPPORTED_DOC_TYPES[doc_type].replace(" ", "_")
        filename  = f"InfoPilot_{doc_title}.pdf"

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename,
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        print(f"[generate-doc] Error: {e}")
        return jsonify({"error": str(e)}), 500


# ─── /api/transcribe ───────────────────────────────────────────────────────────

@app.route("/api/transcribe", methods=["POST"])
def transcribe():
    if "audio" not in request.files:
        return jsonify({"error": "Audio file required."}), 400

    audio_file  = request.files["audio"]
    ext         = os.path.splitext(audio_file.filename or "audio.wav")[1].lower() or ".wav"
    audio_bytes = audio_file.read()

    if len(audio_bytes) > 25 * 1024 * 1024:
        return jsonify({"error": "Audio file too large. Maximum 25 MB."}), 413

    try:
        from whisper_utils import transcribe_audio_bytes
        result = transcribe_audio_bytes(audio_bytes, ext=ext)
        if "error" in result:
            return jsonify(result), 400
        return jsonify({"text": result["text"], "language": result["language"]})
    except Exception as e:
        print(f"[transcribe] Error: {e}")
        return jsonify({"error": "Transcription failed."}), 500


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port  = int(os.getenv("FLASK_PORT", 8000))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    print(f"[infopilot] Starting server on http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=debug)