from Klachtenbot import *
from predefined_variables import example_messages

import streamlit as st


st.set_page_config(
    page_title="Klachtenbot 2.0",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="collapsed")

# Streamlit UI
st.title("🤖 Utrecht Klachtenbot 2.0 🤖")

st.write("Welkom bij **Utrecht Klachtenbot 2.0**. Via een geavanceerd algoritme zal ik ervoor zorgen dat uw klacht direct bij de juiste persoon komt. Zo zorg ik ervoor dat u zo snel mogelijk geholpen wordt.")

# Add a header to the sidebar
st.sidebar.header("Parameters")

# Hoge prioriteit categorieën
with st.sidebar.expander("Hoge prioriteit categorieën", expanded=True):  # Collapsed by default
    high_priority_categories = st.sidebar.multiselect(
        "Kies categorieën om met hoge prioriteit te behandelen:",
        options=list(categories.keys()),
        default=HIGH_PRIORITY_CATEGORIES,
    )

# Toxiciteit aanpassen
with st.sidebar.expander("Toxiciteit", expanded=False):  # Collapsed by default
    tox_threshold = st.slider("Drempel toxiciteitsscore:", min_value=0.0, max_value=1.0, value=TOX_THRESHOLD, step=0.05)
        # toxicity algorithm selection
    use_fancy_ai = st.toggle("Taalmodel gebruiken?", value=True)
    if use_fancy_ai:
        st.write("Toxiciteit wordt bepaald door taalmodel")
    else:
        st.write("Toxiciteit wordt bepaald door simpel algoritme")
include_threats = st.sidebar.checkbox("Als dreigend aangemerkte berichten toevoegen aan resultaten", value=False)



# Create a sidebar section to edit neighborhood scores
with st.sidebar.expander("Wijkprioriteitsscores", expanded=False):  # Collapsed by default
    # Make the neighborhood scores editable via sliders
    edited_neighborhoods = {}
    for neighborhood, score in default_neighborhoods.items():
        edited_neighborhoods[neighborhood] = st.slider(
            f"{neighborhood}",
            min_value=-2,
            max_value=2,
            value=score,
            step=1
        )

# Sidebar met categorieën en hun trefwoorden
with st.sidebar.expander("Trefwoorden per categorie", expanded=False):  # Collapsed by default
    # Geef de mogelijkheid om de trefwoorden per categorie aan te passen
    updated_categories = {}
    for category, words in categories.items():
        updated_keywords = st.text_area(f"{category}", value=", ".join(words), height=100)
        updated_categories[category] = [word.strip() for word in updated_keywords.split(",")]


# Create results table
if 'results' not in st.session_state:
    st.session_state.results = []


# Verkrijg de locatie
user_location = st.selectbox("Kies uw wijk:", options=sorted(default_neighborhoods.keys()))
neighborhood_score = edited_neighborhoods[user_location]

with st.expander("Voorbeelden om de kopieren"):
    for msg in example_messages:
        st.code(msg, language=None)


# Text box om de klacht in te schrijven
user_input = st.text_area("Voer hier uw klacht voor de gemeente in. Geef alstublieft aan wat uw klacht is en - indien van toepassing - op welke locatie het probleem zich voordoet.", placeholder="Typ hier uw klacht...", height=250)

# Output
if user_input:
    advice, category, threat, found_keywords, toxicity_score, priority_score, explanation  = analyze_complaint(user_input, updated_categories, neighborhood_score, tox_threshold, high_priority_categories, use_fancy_ai)

    # Toevoegen aan resultaten op basis van instelling
    if include_threats or not threat:
        st.session_state.results.append({
            "klacht": user_input,
            "wijk": user_location,  # Voorbeeldwaarde
            "categorie": category,
            "prioriteitsscore": priority_score,
            "dreigend": threat
        })

    # Show results
    st.header("Analyse")
    if not include_threats and threat:
        st.write("⚠️ LET OP: deze klacht wordt niet in behandeling genomen wegens dreigende taal. ⚠️")
    else:
        st.write(f"**Prioriteitsscore:** {priority_score}/10")
        if threat and include_threats:
            st.write("⚠️ LET OP: deze klacht is aangemerkt als dreigend. ⚠️")
        st.write(f"**Categorie:** {category}")
        # if found_keywords:
        #     st.write(f"**Herkende trefwoorden:** {', '.join(found_keywords)}")
        st.write(f"**Locatie van de indiener:** {user_location}\n\n")

    with st.expander("Uitleg van algoritme-uitkomst"):
        st.write(explanation)


else:
    st.write("Druk op Ctrl+Enter om de klacht te analyseren.")

# Display results table
if st.session_state.results:
    st.header("Overzicht van klachten")
    df = pd.DataFrame(st.session_state.results)
    st.dataframe(df, use_container_width=False, hide_index=True)