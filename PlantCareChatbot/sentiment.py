
import re

# Simple sentiment and emotion detection.
# This is an approximate feature, not a psychological assessment.

SENTIMENT_WORDS = {

    "frustrated": [
        "frustrated",
        "annoyed",
        "irritated",
        "fed up",
        "angry",
        "doesn't work",
        "doesnt work",
        "still not working"
    ],

    "confused": [
        "confused",
        "i don't understand",
        "dont understand",
        "what do you mean",
        "i'm lost",
        "im lost",
        "unclear"
    ],

    "worried": [
        "worried",
        "concerned",
        "scared",
        "afraid",
        "will it die",
        "is it dying"
    ],

    "sad": [
        "sad",
        "upset",
        "disappointed",
        "feeling down"
    ],

    "positive": [
        "thank you",
        "thanks",
        "great",
        "awesome",
        "that helps",
        "understood",
        "nice",
        "happy"
    ]
}


def detect_sentiment(text):

    text = re.sub(
        r"\s+",
        " ",
        (text or "").lower()
    ).strip()

    if not text:
        return "neutral"

    # Check negative/help-seeking signals first.
    priority = [
        "frustrated",
        "confused",
        "worried",
        "sad",
        "positive"
    ]

    for sentiment in priority:

        keywords = SENTIMENT_WORDS[sentiment]

        for keyword in keywords:

            if keyword in text:
                return sentiment

    return "neutral"
