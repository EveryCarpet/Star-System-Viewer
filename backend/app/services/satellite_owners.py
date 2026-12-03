from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SatelliteOwnerIdentity:
    code: str
    name: str
    kind: str
    flag_emoji: str | None


# Names and owner/source codes follow CelesTrak's SATCAT Sources table. The two-letter
# values are ISO 3166-1 alpha-2 codes used only to construct Unicode flag sequences.
_COUNTRY_OWNERS: dict[str, tuple[str, str]] = {
    "ALG": ("Algeria", "DZ"),
    "ANG": ("Angola", "AO"),
    "ARGN": ("Argentina", "AR"),
    "ARM": ("Republic of Armenia", "AM"),
    "ASRA": ("Austria", "AT"),
    "AUS": ("Australia", "AU"),
    "AZER": ("Azerbaijan", "AZ"),
    "BEL": ("Belgium", "BE"),
    "BELA": ("Belarus", "BY"),
    "BERM": ("Bermuda", "BM"),
    "BGD": ("People's Republic of Bangladesh", "BD"),
    "BHR": ("Kingdom of Bahrain", "BH"),
    "BHUT": ("Kingdom of Bhutan", "BT"),
    "BOL": ("Bolivia", "BO"),
    "BRAZ": ("Brazil", "BR"),
    "BUL": ("Bulgaria", "BG"),
    "BWA": ("Republic of Botswana", "BW"),
    "CA": ("Canada", "CA"),
    "CHLE": ("Chile", "CL"),
    "COL": ("Colombia", "CO"),
    "CRI": ("Republic of Costa Rica", "CR"),
    "DEN": ("Denmark", "DK"),
    "DJI": ("Republic of Djibouti", "DJ"),
    "ECU": ("Ecuador", "EC"),
    "EGYP": ("Egypt", "EG"),
    "EST": ("Estonia", "EE"),
    "ETH": ("Ethiopia", "ET"),
    "FIN": ("Finland", "FI"),
    "FR": ("France", "FR"),
    "GER": ("Germany", "DE"),
    "GHA": ("Republic of Ghana", "GH"),
    "GREC": ("Greece", "GR"),
    "GUAT": ("Guatemala", "GT"),
    "HRV": ("Republic of Croatia", "HR"),
    "HUN": ("Hungary", "HU"),
    "IND": ("India", "IN"),
    "INDO": ("Indonesia", "ID"),
    "IRAN": ("Iran", "IR"),
    "IRAQ": ("Iraq", "IQ"),
    "IRL": ("Ireland", "IE"),
    "ISRA": ("Israel", "IL"),
    "IT": ("Italy", "IT"),
    "JPN": ("Japan", "JP"),
    "KAZ": ("Kazakhstan", "KZ"),
    "KEN": ("Republic of Kenya", "KE"),
    "LAOS": ("Laos", "LA"),
    "LKA": ("Democratic Socialist Republic of Sri Lanka", "LK"),
    "LTU": ("Lithuania", "LT"),
    "LUXE": ("Luxembourg", "LU"),
    "MA": ("Morocco", "MA"),
    "MALA": ("Malaysia", "MY"),
    "MCO": ("Principality of Monaco", "MC"),
    "MDA": ("Republic of Moldova", "MD"),
    "MEX": ("Mexico", "MX"),
    "MMR": ("Republic of the Union of Myanmar", "MM"),
    "MNE": ("Montenegro", "ME"),
    "MNG": ("Mongolia", "MN"),
    "MUS": ("Mauritius", "MU"),
    "NETH": ("Netherlands", "NL"),
    "NIG": ("Nigeria", "NG"),
    "NKOR": ("Democratic People's Republic of Korea", "KP"),
    "NOR": ("Norway", "NO"),
    "NPL": ("Federal Democratic Republic of Nepal", "NP"),
    "NZ": ("New Zealand", "NZ"),
    "PAKI": ("Pakistan", "PK"),
    "PERU": ("Peru", "PE"),
    "POL": ("Poland", "PL"),
    "POR": ("Portugal", "PT"),
    "PRC": ("People's Republic of China", "CN"),
    "PRY": ("Republic of Paraguay", "PY"),
    "QAT": ("State of Qatar", "QA"),
    "ROC": ("Taiwan (Republic of China)", "TW"),
    "ROM": ("Romania", "RO"),
    "RP": ("Philippines (Republic of the Philippines)", "PH"),
    "RWA": ("Republic of Rwanda", "RW"),
    "SAFR": ("South Africa", "ZA"),
    "SAUD": ("Saudi Arabia", "SA"),
    "SDN": ("Republic of Sudan", "SD"),
    "SEN": ("Republic of Senegal", "SN"),
    "SING": ("Singapore", "SG"),
    "SKOR": ("Republic of Korea", "KR"),
    "SLB": ("Solomon Islands", "SB"),
    "SPN": ("Spain", "ES"),
    "SVN": ("Slovenia", "SI"),
    "SWED": ("Sweden", "SE"),
    "SWTZ": ("Switzerland", "CH"),
    "THAI": ("Thailand", "TH"),
    "TUN": ("Republic of Tunisia", "TN"),
    "TURK": ("Turkiye", "TR"),
    "UAE": ("United Arab Emirates", "AE"),
    "UK": ("United Kingdom", "GB"),
    "UKR": ("Ukraine", "UA"),
    "URY": ("Uruguay", "UY"),
    "US": ("United States", "US"),
    "VAT": ("Vatican City State", "VA"),
    "VENZ": ("Venezuela", "VE"),
    "VTNM": ("Vietnam", "VN"),
    "ZWE": ("Republic of Zimbabwe", "ZW"),
}

_JOINT_OWNERS: dict[str, tuple[str, tuple[str, ...]]] = {
    "CHBZ": ("China/Brazil", ("CN", "BR")),
    "CHTU": ("China/Turkiye", ("CN", "TR")),
    "FGER": ("France/Germany", ("FR", "DE")),
    "FRIT": ("France/Italy", ("FR", "IT")),
    "GRSA": ("Greece/Saudi Arabia", ("GR", "SA")),
    "SGJP": ("Singapore/Japan", ("SG", "JP")),
    "STCT": ("Singapore/Taiwan", ("SG", "TW")),
    "TMMC": ("Turkmenistan/Monaco", ("TM", "MC")),
    "USBZ": ("United States/Brazil", ("US", "BR")),
}

_ORGANIZATION_OWNERS: dict[str, str] = {
    "AB": "Arab Satellite Communications Organization",
    "ABS": "Asia Broadcast Satellite",
    "AC": "Asia Satellite Telecommunications Company (ASIASAT)",
    "ESA": "European Space Agency",
    "ESRO": "European Space Research Organization",
    "EUME": "European Organisation for the Exploitation of Meteorological Satellites (EUMETSAT)",
    "EUTE": "European Telecommunications Satellite Organization (EUTELSAT)",
    "GLOB": "Globalstar",
    "IM": "International Mobile Satellite Organization (INMARSAT)",
    "IRID": "Iridium",
    "ISRO": "Indian Space Research Organisation",
    "ISS": "International Space Station",
    "ITSO": "International Telecommunications Satellite Organization (INTELSAT)",
    "NATO": "North Atlantic Treaty Organization",
    "NICO": "New ICO",
    "O3B": "O3b Networks",
    "ORB": "ORBCOMM",
    "PRES": "People's Republic of China/European Space Agency",
    "RASC": "RascomStar-QAF",
    "SEAL": "Sea Launch",
    "SES": "SES",
}

_HISTORICAL_OWNERS: dict[str, str] = {
    "CIS": "Commonwealth of Independent States (former USSR)",
    "CZCH": "Czech Republic (former Czechoslovakia)",
}


def satcat_owner_identity(owner_code: str | None) -> SatelliteOwnerIdentity:
    code = (owner_code or "").strip().upper()
    if code in _COUNTRY_OWNERS:
        name, country_code = _COUNTRY_OWNERS[code]
        return SatelliteOwnerIdentity(code=code, name=name, kind="country", flag_emoji=_flag_emoji(country_code))
    if code in _JOINT_OWNERS:
        name, country_codes = _JOINT_OWNERS[code]
        return SatelliteOwnerIdentity(
            code=code,
            name=name,
            kind="joint_program",
            flag_emoji="".join(_flag_emoji(country_code) for country_code in country_codes),
        )
    if code in _ORGANIZATION_OWNERS:
        return SatelliteOwnerIdentity(code=code, name=_ORGANIZATION_OWNERS[code], kind="organization", flag_emoji=None)
    if code in _HISTORICAL_OWNERS:
        return SatelliteOwnerIdentity(code=code, name=_HISTORICAL_OWNERS[code], kind="historical_region", flag_emoji=None)
    if code in {"", "TBD", "UNK"}:
        return SatelliteOwnerIdentity(
            code=code or "UNK",
            name="To be determined" if code == "TBD" else "Unknown",
            kind="unknown",
            flag_emoji=None,
        )
    return SatelliteOwnerIdentity(code=code, name=f"Unmapped CelesTrak owner/source code {code}", kind="unknown", flag_emoji=None)


def _flag_emoji(country_code: str) -> str:
    if len(country_code) != 2 or not country_code.isalpha():
        raise ValueError(f"Flag country code must contain two letters: {country_code!r}")
    regional_indicator_a = 0x1F1E6
    return "".join(chr(regional_indicator_a + ord(letter) - ord("A")) for letter in country_code.upper())
