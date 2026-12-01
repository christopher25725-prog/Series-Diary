# Canonical show names: every spelling found in the files -> one title
import re

CANON = {
    "buffy": "Buffy the Vampire Slayer",
    "buffy: the vampire slayer": "Buffy the Vampire Slayer",
    "buffy the vampire slayer": "Buffy the Vampire Slayer",
    "angel": "Angel",
    "avatar herr der elemente": "Avatar: The Last Airbender",
    "avatar: the last airbander": "Avatar: The Last Airbender",
    "avatar: the last airbender": "Avatar: The Last Airbender",
    "avatar tla": "Avatar: The Last Airbender",
    "avatra tla": "Avatar: The Last Airbender",
    "avatar": "Avatar: The Last Airbender",
    "farscape": "Farscape",
    "farcsape": "Farscape",
    "babylon 5": "Babylon 5",
    "walking dead": "The Walking Dead",
    "the walking dead": "The Walking Dead",
    "twd": "The Walking Dead",
    "star gate: sg1": "Stargate SG-1",
    "stargate sg 1": "Stargate SG-1",
    "stargate": "Stargate SG-1",
    "stargate: atlantis": "Stargate Atlantis",
    "star wars the clone wars": "Star Wars: The Clone Wars",
    "star wars: the clone wars": "Star Wars: The Clone Wars",
    "the clone wars": "Star Wars: The Clone Wars",
    "the acolythe": "The Acolyte",
    "the acolyte": "The Acolyte",
    "ahsoka": "Ahsoka",
    "poi": "Person of Interest",
    "person of interest": "Person of Interest",
    "24": "24",
    "homeland": "Homeland",
    "himym": "How I Met Your Mother",
    "how i met your mother": "How I Met Your Mother",
    "big bang theory": "The Big Bang Theory",
    "the big bang theory": "The Big Bang Theory",
    "tbbt": "The Big Bang Theory",
    "modern family": "Modern Family",
    "rings of power": "The Rings of Power",
    "the rings of power": "The Rings of Power",
    "rop": "The Rings of Power",
    "fate/universe": "Fate Series",
    "fate": "Fate Series",
    "yu gi oh": "Yu-Gi-Oh!",
    "yu-gi-oh": "Yu-Gi-Oh!",
    "black clover": "Black Clover",
    "balck clover": "Black Clover",
    "the last of us": "The Last of Us",
    "tlou": "The Last of Us",
    "tld": "The Last of Us",
    "pachinko": "Pachinko",
    "the bear": "The Bear",
    "house of the dragon": "House of the Dragon",
    "game of thrones": "Game of Thrones",
    "beyond belief: fact or fiction": "Beyond Belief: Fact or Fiction",
    "dollhouse": "Dollhouse",
    "firefly": "Firefly",
    "severance": "Severance",
    "from": "From",
    "school spirits": "School Spirits",
    "daredevil": "Daredevil",
    "the shield": "The Shield",
    "true detective": "True Detective",
    "primal": "Primal",
    "gargoyles": "Gargoyles",
    "rent a girlfriend": "Rent a Girlfriend",
    "breaking bad": "Breaking Bad",
    "better call saul": "Better Call Saul",
}

def canon(name):
    if name is None:
        return None
    k = re.sub(r"\s+", " ", str(name)).strip().lower()
    k = re.sub(r":\s*season.*$", "", k).strip()
    return CANON.get(k)

GENRES = {
    "Babylon 5": ["Sci-Fi"], "Farscape": ["Sci-Fi"], "Dollhouse": ["Sci-Fi"], "Firefly": ["Sci-Fi"],
    "Severance": ["Sci-Fi", "Mystery"],
    "Buffy the Vampire Slayer": ["Horror", "Fantasy"], "Angel": ["Horror", "Fantasy"],
    "The Last of Us": ["Horror", "Drama"], "From": ["Horror", "Mystery"], "School Spirits": ["Mystery"],
    "Beyond Belief: Fact or Fiction": ["Mystery", "Anthology"],
    "Person of Interest": ["Thriller", "Sci-Fi"], "24": ["Thriller"], "Homeland": ["Thriller"],
    "Game of Thrones": ["Fantasy"], "House of the Dragon": ["Fantasy"], "The Rings of Power": ["Fantasy"],
    "Avatar: The Last Airbender": ["Animation", "Fantasy"], "Gargoyles": ["Animation"],
    "Yu-Gi-Oh!": ["Animation", "Anime"], "Rent a Girlfriend": ["Animation", "Anime"],
    "Fate Series": ["Animation", "Anime"], "Black Clover": ["Animation", "Anime"],
    "Breaking Bad": ["Drama", "Crime"], "Better Call Saul": ["Drama", "Crime"],
    "The Bear": ["Drama"], "Pachinko": ["Drama"],
    "How I Met Your Mother": ["Sitcom"], "The Big Bang Theory": ["Sitcom"], "Modern Family": ["Sitcom"],
    "Daredevil": ["Superhero", "Crime"], "The Walking Dead": ["Horror", "Drama"],
    "The Shield": ["Crime", "Drama"], "Stargate SG-1": ["Sci-Fi"], "Stargate Atlantis": ["Sci-Fi"],
    "True Detective": ["Crime", "Mystery"], "Star Wars: The Clone Wars": ["Animation", "Sci-Fi"],
    "Ahsoka": ["Sci-Fi"], "The Acolyte": ["Sci-Fi"], "Primal": ["Animation"],
}

def link_shows(text):
    """Find shows referenced in a free-text award/ranking entry like 'Faith (Buffy)'."""
    out = []
    if not text:
        return out
    for m in re.findall(r"\(([^()]*)\)", str(text)):
        part = m.split("/")[0]
        c = canon(part)
        if c and c not in out:
            out.append(c)
    c = canon(text)
    if c and c not in out:
        out.append(c)
    return out
