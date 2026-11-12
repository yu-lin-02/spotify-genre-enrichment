"""Map fine-grained genre tags to broad families used to compare independent reviews.

The families are a comparison aid for validation only. They are not the clustering
hierarchy: Member 5 builds that from the standardised tags.
"""

import re

# Ordered (family, patterns). A tag can belong to more than one family.
FAMILY_RULES = [
    ("hiphop", r"hip hop|hip-hop|\brap\b|rapper|trap|drill|grime|crunk|phonk|plugg|\brage\b|g funk|bounce|boom bap|hyphy|dirty south|ratchet"),
    ("rnb", r"r&b|rnb|\bsoul\b|neo soul|funk\b|motown|quiet storm|new jack|urban contemporary|disco"),
    ("electronic", r"edm|house|techno|trance|dubstep|electro|electronic|\bdance\b|dance pop|dance-pop|pop dance|drum and bass|dnb|garage\b|\bbass\b|bass music|synthwave|eurodance|big room|tropical|future|chillwave|lo-fi|lofi|downtempo|ambient|idm|trip hop|hyperpop|breakbeat|hardstyle|jersey club|vaporwave|nightcore|sped up|slowed|phonk|electronica|indietronica|new rave|funktronica|chiptune|industrial|dark clubbing|french touch|ghettotech|wonky|turntablism|chillout|vapor"),
    ("rock", r"rock|punk|metal|\bemo\b|grunge|shoegaze|post-|britpop|new wave|psych|indie(?! pop| folk| soul| r&b)|alternative(?! pop| r&b| hip hop)|screamo|hardcore|stoner|surf|permanent wave|new romantic|aor|blues|melancholia|dreamo"),
    ("pop", r"\bpop\b|pop$|^pop|boy band|girl group|idol|neo mellow|mellow gold|alt z|europop|adult standards|teen|bubblegum|electropop|synthpop|synth-pop|indie pop|bedroom pop|art pop|chamber pop|dream pop|k-pop|j-pop|c-pop|viral|tiktok|poptimism|metropopolis|lilith|talent show|escape room|new romantic|permanent wave|aor|comic|comedy|christmas"),
    ("folk", r"folk|singer-songwriter|acoustic|americana|stomp|bluegrass|\bsongwriter\b|small room|shamanic|anti-folk|women's music|worship"),
    ("country", r"country|americana|bluegrass|honky|outlaw|red dirt"),
    ("latin", r"latin|reggaeton|salsa|bachata|cumbia|urbano|mexican|sertanejo|funk carioca|brazil|mpb|flamenco|tango|corrido|banda|regional|trap latino|bolero|samba|pagode|forro|axe|musica|spanish|espan|argentin|chilean|colombian|puerto"),
    ("reggae", r"reggae|dancehall|afrobeat|afropop|afro|soca|moombahton|ska\b|amapiano"),
    ("soundtrack", r"soundtrack|score|orchestral|video game|anime|cinematic|musical|show tunes|broadway|children|epicore|trailer|library|film|movie|tv|theme|game|hollywood|disney|production music|instrumental|otacore|wrestling|cinematic"),
    ("jazz", r"jazz|swing|bossa|lounge|big band|bebop"),
    ("classical", r"classical|opera|baroque|choral|neoclassical|string quartet|orchestra|modern classical|compositional|piano|crossover|classical guitar"),
    ("world", r"world|arab|celtic|flamenco|turkish|persian|indian|bollywood|j-rock|visual kei|nordic|balkan|gypsy|klezmer"),
]

ALIASES = {"soul": "rnb", "metal": "rock", "punk": "rock", "emo": "rock", "kpop": "pop"}


def families(tag):
    """Return the set of broad families for one tag."""
    tag = tag.casefold().strip()
    found = {family for family, pattern in FAMILY_RULES if re.search(pattern, tag)}
    return found


def family_set(tags):
    out = set()
    for tag in tags:
        out |= families(tag)
    return out


def normalise_family_list(text):
    return {ALIASES.get(x.strip(), x.strip()) for x in text.split(",") if x.strip()}
