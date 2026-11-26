
from flask import Flask, jsonify, render_template, request

from rag import (
    OllamaError,
    generate_answer,
    initialise_knowledge_base,
    retrieve
)

from sentiment import detect_sentiment


# ==========================================
# 1. FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

app.config["JSON_AS_ASCII"] = False


# ==========================================
# 2. INITIALISE KNOWLEDGE BASE
# ==========================================

try:

    RECORDS, VECTORS = initialise_knowledge_base()

    STARTUP_ERROR = None

    print(
        f"PlantCare chatbot loaded "
        f"{len(RECORDS)} records."
    )

except Exception as error:

    RECORDS = []
    VECTORS = None

    STARTUP_ERROR = str(error)

    print(
        "Knowledge base error:",
        STARTUP_ERROR
    )


# ==========================================
# 3. HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# 4. CHECK CHATBOT STATUS
# ==========================================

@app.route("/api/status", methods=["GET"])
def status():

    return jsonify({

        "ready": (
            bool(RECORDS)
            and VECTORS is not None
        ),

        "record_count": len(RECORDS),

        "error": STARTUP_ERROR

    })


# ==========================================
# 5. CHAT API
# ==========================================

@app.route("/api/chat", methods=["POST"])
def chat():

    payload = request.get_json(silent=True) or {}

    message = str(
        payload.get("message", "")
    ).strip()

    history = payload.get("history", [])

    # Validate user message.
    if not message:

        return jsonify({
            "error": "Please enter a question."
        }), 400

    # Validate conversation history.
    if not isinstance(history, list):
        history = []

    clean_history = []

    for item in history[-6:]:

        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if (
            role in {"user", "assistant"}
            and isinstance(content, str)
        ):

            clean_history.append({

                "role": role,

                "content": content[:2000]

            })

    # Check knowledge base.
    if not RECORDS or VECTORS is None:

        return jsonify({

            "error": (
                STARTUP_ERROR
                or "Knowledge base is not ready."
            )

        }), 503

    # Detect sentiment.
    sentiment = detect_sentiment(message)

    try:

        # Retrieve relevant records.
        retrieved, confidence = retrieve(
            message,
            RECORDS,
            VECTORS,
            history=clean_history
        )

        # No relevant records found.
        if not retrieved:

            return jsonify({

                "answer": (
                    "I'm currently specialised in "
                    "plant care, but I couldn't find "
                    "relevant information for your "
                    "question in my knowledge base. "
                    "Could you rephrase it or provide "
                    "more details about your plant?"
                ),

                "sentiment": sentiment,

                "sources": []

            })

        # Generate chatbot answer.
        answer = generate_answer(

            message,

            retrieved,

            history=clean_history,

            sentiment=sentiment

        )

        if not answer:

            answer = (
                "Sorry, I couldn't generate an answer. "
                "Please try again."
            )

        # Prepare source information.
        sources = []

        for item in retrieved:

            record = item["record"]

            sources.append({

                "id": record["id"],

                "category": record["category"],

                "question": record["question"],

                "score": round(
                    item["score"],
                    3
                )

            })

        return jsonify({

            "answer": answer,

            "sentiment": sentiment,

            "sources": sources

        })

    except OllamaError as error:

        return jsonify({

            "error": str(error)

        }), 503

    except Exception as error:

        app.logger.exception(
            "Chat request failed"
        )

        return jsonify({

            "error": "Something went wrong. Please try again."

        }), 500


# ==========================================
# 6. RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(

        host="127.0.0.1",

        port=5000,

        debug=False

    )
