# Laad benodigde packages
import streamlit as st
import requests
import numpy as np
import pandas as pd


# use AI or simple method for toxicity analysis
LOAD_FANCY_AI = True

if LOAD_FANCY_AI: # import fancy AI if desired
    try:
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        import torch

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    except:
        print("Something went wrong with the fancy AI. Using backup toxicity algorithm.")

# for BACKUP to AI method, we have a simpler toxicity score
from toxicity_backup import simple_toxicity_score

### Define a few flexible user-set parameters here, later find another solution that is UI-based

HIGH_PRIORITY_CATEGORIES=["Overlast"]
TOX_THRESHOLD = 0.5



###############################################
### DEFINE KEY VARIABLES

from predefined_variables import categories

###############################################

# Lijst van Utrechtse wijken met prioriteitsscores tussen -2 en +2. Deze kunnen worden aangepast door de gebruiker in het zijpaneel.
default_neighborhoods = {
    "Binnenstad": 0,
    "Lombok": 1,
    "Wittevrouwen": -1,
    "Oog in Al": -2,
    "Leidsche Rijn": -1,
    "Overvecht": 2,
    "Kanaleneiland": 2,
    "Zuilen": 1,
    "Tuindorp": -2,
    "Hoograven": 1,
    "Tolsteeg": -1,
    "Vleuten-De Meern": -1,
    "Voordorp": -2,
    "De Uithof (Utrecht Science Park)": 0,
    "Nieuw Engeland": 1,
    "Dichterswijk": 0,
    "Rivierenwijk": 1,
    "Hoge Weide": -1,
    "Parkwijk": 0,
    "Terwijde": -1,
    "Papendorp": 2,
    "Elinkwijk": 2,
}


######## FUNCTIES #########


if LOAD_FANCY_AI:
# Laad het Nederlandse toxicity model
    tokenizer = AutoTokenizer.from_pretrained("ml6team/robbert-dutch-base-toxic-comments")
    model = AutoModelForSequenceClassification.from_pretrained("ml6team/robbert-dutch-base-toxic-comments")
    model.to(device)  # This works only if model is loaded with real weights, not meta

# Functie: Analyseren van toxiciteit op basis van robBERT-model. Geeft een probability score tussen 0 en 1.
def analyze_toxicity(text, use_fancy_ai=True):

    explanation = ""

    if use_fancy_ai:
        try:
            inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=512)
            inputs = {k: v.to(device) for k, v in inputs.items()}
            with torch.no_grad():
                outputs = model(**inputs)
            probabilities = torch.nn.functional.softmax(outputs.logits, dim=-1)
            toxicity_score = probabilities[0][1].item()
            explanation = f"Toxiciteitsscore van {toxicity_score:.2f} bepaald door taalmodel 'robbert-dutch-base-toxic-comments'"
            print(f"Toxicity: {toxicity_score}")
        except: #if AI fails, use simple backup
            toxicity_score, explanation = simple_toxicity_score(text)
            explanation += " (Het taalmodel werkte niet, dus een simpler algoritme werd gebruikt)"

    else: # no AI use desired, use simple backup
        toxicity_score, explanation = simple_toxicity_score(text)


    return toxicity_score, explanation

# Functie: Berekenen van de prioriteitsscore op basis van toxicity score, categorie, keywords en wijkscore. Deze score wordt afgerond tussen 1 en 10.
def calculate_priority_score(toxicity_score, category, found_keywords, text, neighborhood_score, 
                             high_priority_categories, tox_threshold):
    base_score = 2

    # Adjust score based on toxicity
    if toxicity_score > tox_threshold:
        toxicity_factor = toxicity_score * 3  # Scale toxicity appropriately
        base_score += toxicity_factor

    # Adjust score based on category
    if category in high_priority_categories:
        base_score += 3
    if category in categories and not "Onbekend":
        base_score += 1
        
    # Adjust score based on urgent keywords
    urgent_keywords = ["gevaarlijk", "onveilig", "spoed", "levensgevaar", "gewond", "overstroming", "brand", 
                       "explosie", "instorting", "giftig", "gaslek", "stroomuitval", "ongeluk", "aanrijding", 
                       "verwonding", "verstikking", "verdrinking", "bedreiging", "inbraak", "overval", "vandalisme", 
                       "agressie", "geweld", "paniek", "evacuatie", "noodsituatie", "ramp", "crisis", "epidemie", 
                       "besmetting", "vergiftiging", "ontploffing", "verzakking", "botsing", "calamiteit"]
    if any(keyword in text.lower() for keyword in urgent_keywords):
        base_score += 2

    # Add neighborhood score
    base_score += neighborhood_score

    # Ensure the final score is between 1 and 10
    final_score = max(1, min(round(base_score), 10))
    return final_score

# Functie: Analyseer klacht. Identificeert de categorie, 
def analyze_complaint(text, updated_categories, neighborhood_score, 
                      tox_threshold=TOX_THRESHOLD, high_priority_categories = HIGH_PRIORITY_CATEGORIES, use_fancy_ai = True):
    
    toxicity_score, tox_explanation  = analyze_toxicity(text, use_fancy_ai=use_fancy_ai)

    # explanation str generated for curious users
    explanation = ""
    
    # Match keywords using the updated categories
    category_matches = {
        category: [word for word in keywords if word in text.lower() and word != '']
        for category, keywords in updated_categories.items()
    }

    # Find the category with the most matches\
    relevant_keywords = []
    matched_category = max(category_matches, key=lambda category: len(category_matches[category]))
    print(">> Matched category to ", matched_category, "due to", category_matches)

    # if no category, assign 'onbekend' and explain
    if len(category_matches) == 0:
        matched_category = "Onbekend"
        explanation += "Geen categorien om categorie toe te kennen\n\n"
    elif not any(category_matches.values()): # if all match lists empty
        matched_category = "Onbekend"
        explanation += "Geen trefwoorden die bij een categorie horen, dus 'Onbekend\n\n'"
    else: # if category match, explain that as well
        # Collect relevant keywords
        relevant_keywords = category_matches[matched_category]
        explanation += f"Koos categorie {matched_category} vanwege trefwoorden: {", ".join(relevant_keywords)}\n\n"

    # also add toxicity explanation
    explanation += f"**Toxiciteitsanalyse:** {tox_explanation}"


    # Calculate priority score
    priority_score = calculate_priority_score(toxicity_score, matched_category, relevant_keywords, text, neighborhood_score, 
                                              high_priority_categories=high_priority_categories, tox_threshold=tox_threshold) # inherit high prio and tox_threshold from analyze_complaint parameters

    threat = toxicity_score > tox_threshold
    return (
        f"Klacht over {matched_category}: {', '.join(relevant_keywords)}",
        matched_category,
        threat,
        relevant_keywords,
        toxicity_score,
        priority_score,
        explanation
    )

