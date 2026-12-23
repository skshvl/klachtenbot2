import re

BAD_WORDS = [
    "godverdomme", "verdomme", "gvd", "kut", "klote", "shit", "fuck", "tering",
    "tyfus", "kankerlijer", "kankerlijers", "klootzak", "klootzakken", "lul",
    "hoer", "eikel", "idioot", "idioten", "debiel", "debielen", "sukkel",
    "sukkels", "prutser", "prutsers", "mongool", "hufter", "trut", "fuck"
]

# medical uses of kanker that should be excepted from the "kanker" rule
MEDICAL = ("kankeronderzoek", "kankerbehandeling", "kankerdiagnose")

def simple_toxicity_score(text: str) -> float:
    """Return toxicity score between 0 and 1"""

    explanation = ""

    words = [w.strip(".,!?;:\"'()") for w in text.lower().split()]
    if not words:
        return 0.0

    nr_hits = 0
    flagged_words = {}

    for word in words:
        bad = any(b in word for b in BAD_WORDS) # check if any bad substrings are in the words of message

        # separately check for words that start with kanker- but are not "kanker"

        kanker = (word.startswith("kanker") and word != "kanker"
                  and not word.startswith(MEDICAL))
        if bad or kanker:
            flagged_words.add(word)
            nr_hits += 1

    score = min(1.0, 7 * nr_hits / len(words))
    print("Simple toxicity score:", score)
    if nr_hits == 0:
        explanation = f"Toxiciteitsscore is {score:.2f}. Geen ongewenste woorden gesignaleerd."
    else:
        explanation = f"Toxiciteitsscore is {score:.2f} vanwege ongewenste onderdelen in de volgende woorden: {", ".join(flagged_words)}"
    return score, explanation

# test on some examples
if __name__ == "__main__":
    tests = [
        "",
        "De container bij ons flatgebouw zit vol, kan die geleegd worden?",
        "Godverdomme, vijf keer gebeld en niemand komt de verwarming repareren.",
        "Stelletje prutsers, wat een klootzakken!",
        "Er hangt een grote tak boven het fietspad bij de Dom.",
        """Godverdomme, ik ben er helemaal KLAAR mee. Vijf keer gebeld en niemand doet niks. 
    De muren in de slaapkamer van mijn dochtertje zijn zwart van de schimmel en ze hoest de hele nacht.
    Ik ben zo fucking boos!""",
    ]

    for text in tests:
        print(f"{simple_toxicity_score(text):.2f} | {text!r}")