import json


def translate(text, translation):
    # Get main translation and alternatives
    hypotheses = translation.hypotheses(text, num_hypotheses=4)

    result = {
        "translatedText": hypotheses[0].value,
        "alternatives": [h.value for h in hypotheses[1:]],
    }

    return result["translatedText"], result["alternatives"]
