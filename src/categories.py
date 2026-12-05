import re

CATEGORY_PATTERNS = [
    ('Katarak', r'PHACO|ECCE|SICS|KATARAK|IOL'),
    ('Batu saluran kemih', r'RIRS|PCNL|URS|LITOTRI|LITHOTRI|LITHO|DJ STENT|\bSTENT|BATU|ESWL|NEFROLITO|NEPHROLITO|'
                            r'PYELOLITO|URETEROLITO|VESIKOLITO|CYSTOLITO|TUROPU|ECIRS|NEPHROSTOMY|NEFROSTOMI'),
    ('Prostat', r'TURP|PROSTAT'),
    ('Sesar', r'\bSC\b|SECTIO|CAESAR'),
    ('Patah tulang / pen', r'ORIF|OREF|REMOVAL|IMPLANT|K-?WIRE|PLATE|CRIF|ROI\b|NAIL'),
    ('Usus buntu', r'APPEND|APENDEK'),
    ('Hernia', r'HERNI'),
    ('Luka / debridemen', r'DEBRID'),
    ('Benjolan / tumor', r'EKSISI|EXCISI|EXCISION|EXTIRPASI|EKSTIRPASI|BIOPSI|BIOPSY|MASTEKTOMI|MASTECTOMY|'
                            r'TIROIDEK|THYROIDEC|LUMPECT|ISTHMULOBEC|\bFAM\b|MAMMA'),
    ('Amandel', r'TONSIL|^A?TE$'),
    ('Gigi bungsu', r'ODONTEK'),
    ('Kuret', r'CURET|KURET|CURRET'),
    ('Hidrosefalus (VP shunt)', r'VP SHUNT|V-P SHUNT'),
    ('Batu empedu', r'KOLESIS|CHOLECYS'),
    ('Selang cuci darah', r'\bCDL\b|\bCVC\b|DOUBLE LUMEN|AV SHUNT|CIMINO|\bAVF\b'),
    ('Bedah kepala', r'CRANI|KRANI|BURR|INTRACEREBRAL'),
    ('Bibir / langit sumbing', r'PALATO|LABIO'),
    ('Ambeien', r'HEMOROID|HAEMOROID|HEMORRHOID'),
]
OTHER_CATEGORY = 'Lainnya'
STENT_REMOVAL_PATTERN = r'\bAFF\b|LEPAS'
SEX_BY_TITLE = {'TN': 'Pria', 'NY': 'Wanita', 'AN': 'Anak (tidak dicatat)'}
UNKNOWN_SEX = 'Tidak diketahui'

_COMPILED_PATTERNS = [(name, re.compile(pattern)) for name, pattern in CATEGORY_PATTERNS]


def procedure_category(procedure):
    text = str(procedure).upper()
    for name, pattern in _COMPILED_PATTERNS:
        if pattern.search(text):
            return name
    return OTHER_CATEGORY


def sex_from_title(title):
    return SEX_BY_TITLE.get(str(title).strip().upper(), UNKNOWN_SEX)
