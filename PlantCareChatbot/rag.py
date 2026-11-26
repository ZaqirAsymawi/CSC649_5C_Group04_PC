
import csv
import os
import re
from pathlib import Path

import numpy as np
import requests

# ==========================================
# 1. CONFIGURATION
# ==========================================

OLLAMA_URL = "http://localhost:11434"

CHAT_MODEL = "qwen3:4b-instruct"
EMBED_MODEL = "nomic-embed-text"

DOCS_FILE = Path(__file__).parent / "docs" / "PC.csv"

TOP_K = 4

# Initial value. We will tune this after testing.
SIMILARITY_THRESHOLD = 0.32

REQUEST_TIMEOUT = 120


class OllamaError(Exception):
    pass


# ==========================================
# 2. CONNECT TO OLLAMA
# ==========================================

def ollama_request(endpoint, payload):

    try:
        response = requests.post(
            f"{OLLAMA_URL}{endpoint}",
            json=payload,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        return response.json()

    except requests.RequestException as error:

        raise OllamaError(
            "Cannot connect to Ollama. "
            "Please check whether Ollama is running."
        ) from error


# ==========================================
# 3. LOAD DATASET
# ==========================================

def load_documents():

    if not DOCS_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DOCS_FILE}"
        )

    records = []

    with DOCS_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "id",
            "category",
            "question",
            "answer",
            "keywords"
        }

        headers = {
            column.strip().lower()
            for column in (reader.fieldnames or [])
        }

        if not required_columns.issubset(headers):
            raise ValueError(
                "Dataset must contain these columns: "
                "id, category, question, answer, keywords."
            )

        header_map = {
            column.strip().lower(): column
            for column in reader.fieldnames
        }

        for row in reader:

            record = {
                key: (row.get(header_map[key]) or "").strip()
                for key in required_columns
            }

            if not record["question"] or not record["answer"]:
                continue

            record["search_text"] = (
                f"Category: {record['category']}\n"
                f"Question: {record['question']}\n"
                f"Answer: {record['answer']}\n"
                f"Keywords: {record['keywords']}"
            )

            records.append(record)

    print(f"Loaded {len(records)} plant-care records.")

    return records


# ==========================================
# 4. GENERATE EMBEDDINGS
# ==========================================

def embed_text(text, is_query=False):

    if is_query:
        text = "search_query: " + text
    else:
        text = "search_document: " + text

    data = ollama_request(
        "/api/embed",
        {
            "model": EMBED_MODEL,
            "input": text
        }
    )

    embeddings = data.get("embeddings")

    if not embeddings:
        raise OllamaError(
            "No embedding returned by Ollama."
        )

    return np.array(
        embeddings[0],
        dtype=np.float32
    )


# ==========================================
# 5. INITIALISE KNOWLEDGE BASE
# ==========================================

def initialise_knowledge_base():

    records = load_documents()

    if not records:
        raise ValueError(
            "No valid records found in the dataset."
        )

    vectors = []

    print("Generating embeddings...")

    for index, record in enumerate(records, start=1):

        vector = embed_text(
            record["search_text"]
        )

        vectors.append(vector)

        print(
            f"Embedded record {index}/{len(records)}"
        )

    vectors = np.vstack(vectors)

    print("Knowledge base ready!")

    return records, vectors


# ==========================================
# 6. COSINE SIMILARITY
# ==========================================

def cosine_similarity(query_vector, matrix):

    query_norm = np.linalg.norm(query_vector)

    matrix_norms = np.linalg.norm(
        matrix,
        axis=1
    )

    if query_norm == 0:
        return np.zeros(len(matrix))

    denominator = matrix_norms * query_norm

    denominator[denominator == 0] = 1e-10

    scores = np.dot(
        matrix,
        query_vector
    ) / denominator

    return scores


# ==========================================
# 7. KEYWORD MATCHING
# ==========================================

def extract_keywords(text):

    words = re.findall(
        r"[a-z0-9_]+",
        text.lower()
    )

    return {
        word for word in words
        if len(word) > 2
    }


def keyword_score(question, record):

    question_words = extract_keywords(question)

    record_text = (
        record["category"] + " " +
        record["question"] + " " +
        record["keywords"]
    )

    record_words = extract_keywords(record_text)

    if not question_words:
        return 0.0

    matches = question_words.intersection(
        record_words
    )

    return len(matches) / len(question_words)


# ==========================================
# 8. RETRIEVE RELEVANT RECORDS
# ==========================================

def retrieve(
    question,
    records,
    vectors,
    history=None
):

    history = history or []

    # Include recent conversation for follow-up context.
    recent_context = []

    for item in history[-4:]:

        role = item.get("role")
        content = item.get("content", "")

        if role in {"user", "assistant"} and content:
            recent_context.append(
                f"{role}: {content}"
            )

    search_query = "\n".join(
        recent_context + [
            f"Current question: {question}"
        ]
    )

    query_vector = embed_text(
        search_query,
        is_query=True
    )

    semantic_scores = cosine_similarity(
        query_vector,
        vectors
    )

    results = []

    for index, record in enumerate(records):

        semantic = float(
            semantic_scores[index]
        )

        keyword = keyword_score(
            question,
            record
        )

        # Hybrid retrieval score.
        combined = (
            0.80 * semantic +
            0.20 * keyword
        )

        results.append({
            "record": record,
            "semantic_score": semantic,
            "keyword_score": keyword,
            "score": combined
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    selected = results[:TOP_K]

    if (
        not selected or
        selected[0]["score"] < SIMILARITY_THRESHOLD
    ):
        return [], (
            selected[0]["score"] if selected else 0.0
        )

    return selected, selected[0]["score"]


# ==========================================
# 9. SYSTEM PROMPT
# ==========================================

def build_system_prompt(sentiment):

    tone_instructions = {

        "frustrated":
            "Be patient, calm and reassuring.",

        "confused":
            "Explain using simple language and "
            "clear steps.",

        "worried":
            "Use a gentle and reassuring tone.",

        "sad":
            "Be respectful, supportive and gentle.",

        "positive":
            "Use a friendly and encouraging tone.",

        "neutral":
            "Use a friendly and informative tone."
    }

    tone = tone_instructions.get(
        sentiment,
        tone_instructions["neutral"]
    )

    return f"""
You are PlantCare Assistant.

Your current specialisation is Agriculture,
specifically Plant Care.

DOMAIN RULES:
- Answer questions about plant care.
- Topics include soil, watering, sunlight,
  fertilizer, temperature, humidity and growth.
- You may answer general plant-care questions
  even if the exact answer is not in the dataset,
  but clearly distinguish general knowledge from
  retrieved information.
- If a question is unrelated to plant care,
  politely explain your current specialisation.
- Do not pretend unrelated questions are plant-care
  questions.

ANSWERING RULES:
- Use retrieved records as your main reference.
- Do not invent information from the dataset.
- Do not make unsupported claims.
- If information is insufficient, say so.
- Ask for plant species or growing conditions
  when these details are important.
- Give practical instructions step by step when
  the user asks for help with a plant-care task.
- Understand informal English and Manglish.
- Reply in clear, natural language.
- Keep answers relevant and easy to understand.

USER TONE:
{tone}
""".strip()


# ==========================================
# 10. GENERATE CHATBOT RESPONSE
# ==========================================

def generate_answer(
    question,
    retrieved,
    history=None,
    sentiment="neutral"
):

    history = history or []

    context = "\n\n".join(
        f"""
Record ID: {item['record']['id']}
Category: {item['record']['category']}
Question: {item['record']['question']}
Answer: {item['record']['answer']}
Keywords: {item['record']['keywords']}
"""
        for item in retrieved
    )

    messages = [
        {
            "role": "system",
            "content": build_system_prompt(sentiment)
        }
    ]

    # Include recent conversation.
    for item in history[-6:]:

        role = item.get("role")
        content = str(
            item.get("content", "")
        ).strip()

        if role in {"user", "assistant"} and content:

            messages.append({
                "role": role,
                "content": content
            })

    # Current question and retrieved knowledge.
    messages.append({
        "role": "user",
        "content": f"""
Retrieved plant-care information:

{context}

Current question:
{question}

Answer the current question using the retrieved
information and relevant conversation context.
"""
    })

    data = ollama_request(
        "/api/chat",
        {
            "model": CHAT_MODEL,
            "messages": messages,
            "stream": False,
            "keep_alive": "30m",
            "options": {
                "num_thread": 16,
                "num_predict": 250,
                "num_ctx": 2048
            }
        }
    )

    return data.get(
        "message", {}
    ).get(
        "content", ""
    ).strip()
