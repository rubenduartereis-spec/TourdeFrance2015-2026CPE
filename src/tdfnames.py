"""Names and labels shared by the build scripts: team projects, English place names, display-name tidy-up.

One team 'project' is one licence/lineage across sponsor names (first matching rule wins, so order matters: 'giant' before 'alpecin').
B&B Hotels was a separate licence until the 2024 merger with Arkea; Dimension Data / NTT / Qhubeka is one lineage."""
import re

import tdfkeys as K

RULES = [("katusha", "Katusha–Alpecin"), ("giant|sunweb|dsm|picnic", "Picnic PostNL"), ("alpecin", "Alpecin–Premier Tech"),
         ("jumbo|visma|lottonl", "Visma–Lease a Bike"), ("sky|ineos", "Ineos Grenadiers"), ("uae|lampre", "UAE Team Emirates"), ("quick", "Soudal Quick-Step"),
         ("bora|red bull", "Red Bull–BORA–hansgrohe"), ("trek|lidl", "Lidl–Trek"), ("bahrain", "Bahrain Victorious"),
         ("cannondale|garmin|ef education|ef pro", "EF Education–EasyPost"), ("orica|greenedge|mitchelton|bikeexchange|jayco", "Jayco AlUla"),
         ("fdj|groupama", "Groupama–FDJ"), ("ag2r|decathlon", "Decathlon CMA CGM"), ("astana", "XDS Astana"), ("israel|nsn", "NSN Cycling"),
         ("cofidis", "Cofidis"), ("bretagne|fortuneo|arkea|samsic", "Arkéa–B&B Hotels"), ("b&b|vital concept", "B&B Hotels"),
         ("direct energie|europcar|totalenergies", "TotalEnergies"), ("lotto", "Lotto"), ("wanty|gobert|intermarche", "Intermarché–Wanty"),
         ("uno-x", "Uno-X Mobility"), ("tudor", "Tudor Pro Cycling"), ("mtn|dimension|ntt|qhubeka", "Dimension Data / NTT / Qhubeka"),
         ("bmc|ccc", "BMC / CCC"), ("movistar", "Movistar"), ("tinkoff", "Tinkoff"), ("iam cycling", "IAM Cycling")]

# Grand Départ country (the town is the start of stage 1 in the results table). Sources: the edition articles on Wikipedia.
GRAND_DEPART_COUNTRY = {2015: "Netherlands", 2016: "France", 2017: "Germany", 2018: "France", 2019: "Belgium", 2020: "France",
                        2021: "France", 2022: "Denmark", 2023: "Spain", 2024: "Italy", 2025: "France", 2026: "Spain"}

# letour.fr prints French or local exonyms; the page is in English. Exact matches only; everything else is left as published.
PLACE_EN = {"Anvers": "Antwerp", "Barcelone": "Barcelona", "Berne": "Bern", "Bologne": "Bologna", "Brussel": "Brussels", "Bruxelles": "Brussels",
            "Brussel Atomium": "Brussels Atomium", "Bruxelles Palais Royal": "Brussels Royal Palace", "Copenhague": "Copenhagen", "Andorre": "Andorra",
            "Andorre-la-Vieille": "Andorra la Vella", "Saint-Sébastien": "San Sebastián", "Tarragone": "Tarragona", "Zélande": "Zeeland",
            "Florence": "Florence", "Turin": "Turin", "Chambery": "Chambéry", "plateau_de_beille": "Plateau de Beille", "Lille Métropole": "Lille",
            "Amiens Métropole": "Amiens", "Arras Communauté Urbaine": "Arras", "Arras Citadelle": "Arras", "Paris Champs-Élysées": "Paris Champs-Élysées",
            "Mûr-de-Bretagne Guerlédan": "Mûr-de-Bretagne", "Laval Espace Mayenne": "Laval", "Nice Moyen Pays": "Nice", "Nice Haut Pays": "Nice"}


def asc(s): return K.asc(s)


def project(team):
    t = re.sub(r"\s+", " ", asc(team)).strip()
    return next((p for rx, p in RULES if re.search(rx, t)), str(team).strip())


# Title-casing breaks acronyms and brand spellings; these exact words are put back (spelling as the teams write them).
TEAM_WORDS = {"Ktm": "KTM", "Cma": "CMA", "Cgm": "CGM", "Xrg": "XRG", "Rga": "RGA", "Postnl": "PostNL", "Totalenergies": "TotalEnergies",
              "Bikeexchange": "BikeExchange", "Easypost": "EasyPost", "Mclaren": "McLaren", "Alula": "AlUla", "Nexthash": "NextHash"}


def pretty_team(t):
    s = re.sub(r"\s+", " ", str(t)).strip(); s = s.title() if (s.isupper() or s.islower() or s.istitle()) else s
    s = re.sub(r"\b(Uae|Bmc|Fdj|Ccc|Ntt|Iam|Ef|Dsm|Nsn|Mtn|Xds|Ag2R)\b", lambda m: m.group(1).upper(), s)
    s = re.sub(r"\b(" + "|".join(TEAM_WORDS) + r")\b", lambda m: TEAM_WORDS[m.group(1)], s)
    return s.replace("Lease A Bike", "Lease a Bike")


def show(n):
    """Display form of a rider name: title-case when the source is upper case, collapse a word repeated in a row, then tidy particles and 'Mc'."""
    s = re.sub(r"\s+", " ", str(n)).strip(); s = s.title() if s.replace("ß", "SS").isupper() else s
    s = re.sub(r"\b(\w+) \1\b", r"\1", s, flags=re.I)  # the source prints 'TOBIAS LUND LUND ANDRESEN': a word repeated in a row is collapsed
    s = re.sub(r"\b(Der|Den|Ten|Ter)\b", lambda m: m.group(1).lower(), s)
    return re.sub(r"\bMc([a-z])", lambda m: "Mc" + m.group(1).upper(), s)


def place(p):
    p = re.sub(r"\s+", " ", str(p)).strip()
    return PLACE_EN.get(p, p)
