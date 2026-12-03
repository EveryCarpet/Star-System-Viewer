from __future__ import annotations

from ..models import CompositionConfidence, CompositionProfile, ObjectType, WaterIceStatus

SOURCES = {
    "solar": ("NASA Solar System facts", "https://science.nasa.gov/solar-system/solar-system-facts/"),
    "sun": ("NASA Sun facts", "https://science.nasa.gov/sun/facts/"),
    "planets": ("NASA planet facts", "https://science.nasa.gov/solar-system/planets/"),
    "mercury": ("NASA Mercury facts", "https://science.nasa.gov/mercury/facts/"),
    "moon": ("NASA Moon facts", "https://science.nasa.gov/moon/facts/"),
    "moons": ("NASA moon facts", "https://science.nasa.gov/solar-system/moons/facts/"),
    "oceans": ("NASA Ocean Worlds", "https://science.nasa.gov/solar-system/ocean-worlds/"),
    "asteroids": ("NASA asteroid composition classes", "https://science.nasa.gov/solar-system/asteroids/facts/"),
    "ceres": ("NASA Dawn Ceres science", "https://science.nasa.gov/mission/dawn/science/ceres/"),
    "bennu": ("NASA Bennu facts", "https://science.nasa.gov/solar-system/asteroids/101955-bennu/facts/"),
    "psyche": ("NASA Psyche mission overview", "https://science.nasa.gov/mission/psyche/mission-overview/"),
    "exoplanets": ("NASA terrestrial exoplanet overview", "https://science.nasa.gov/exoplanets/terrestrial/"),
}

REMOTE_NOTE = "Broad composition is constrained by remote spectroscopy, density, gravity, or mission imaging; inaccessible interiors remain model-dependent."
TAXONOMY_NOTE = "This is a remote taxonomic interpretation, not sample-level confirmation. Unknown values are retained rather than inferred from display color."


def _profile(
    summary: str,
    confidence: str,
    components: str,
    water_status: str,
    water_summary: str,
    source_key: str,
    evidence_note: str = REMOTE_NOTE,
) -> CompositionProfile:
    source_name, source_url = SOURCES[source_key]
    return CompositionProfile(
        summary=summary,
        confidence=CompositionConfidence(confidence),
        principal_components=[part.strip() for part in components.split("|")],
        water_ice_status=WaterIceStatus(water_status),
        water_ice_summary=water_summary,
        evidence_note=evidence_note,
        source_name=source_name,
        source_url=source_url,
    )


DATA: dict[str, tuple[str, str, str, str, str, str, str]] = {
    "sun": (
        "Hot plasma dominated by hydrogen and helium with trace heavier elements.",
        "confirmed", "hydrogen plasma|helium plasma|trace heavier elements", "not_applicable",
        "Stable liquid water or ice cannot exist in the Sun's photospheric environment.", "sun",
        "Atmospheric abundance is measured spectroscopically; interior abundance is constrained by helioseismology and stellar models.",
    ),
    "mercury": (
        "Differentiated rocky planet with an unusually large iron-rich core and silicate mantle and crust.",
        "mixed", "iron-rich metallic core|silicate mantle|silicate crust|surface volatiles", "confirmed",
        "Water ice is present in permanently shadowed polar craters.", "mercury", REMOTE_NOTE,
    ),
    "venus": (
        "Rocky planet with silicate mantle and crust, metallic core, dense carbon-dioxide atmosphere, and sulfuric-acid clouds.",
        "mixed", "silicate rock|iron-rich core|carbon dioxide atmosphere|sulfuric acid cloud droplets", "trace",
        "Trace atmospheric water vapor is present; stable surface liquid water or water ice is not established today.", "planets", REMOTE_NOTE,
    ),
    "earth": (
        "Rocky planet with iron-nickel core, silicate mantle and crust, nitrogen-oxygen atmosphere, and extensive oceans.",
        "confirmed", "iron-nickel core|silicate mantle|silicate crust|nitrogen-oxygen atmosphere", "confirmed",
        "Liquid oceans, atmospheric water, groundwater, glaciers, sea ice, and polar ice sheets are directly observed.", "planets",
        "Surface, atmospheric, seismic, and sample evidence is direct; inaccessible deep regions are geophysically inferred.",
    ),
    "moon": (
        "Silicate body with anorthositic crust, basaltic maria, mantle, and a small iron-rich core.",
        "confirmed", "silicate mantle|anorthositic crust|basalt|small iron-rich core", "confirmed",
        "Water ice and other volatiles are confirmed in permanently shadowed polar regions; hydrated material also occurs.", "moon",
        "Returned samples, spectroscopy, radar, and impact experiments constrain the composition and volatile inventory.",
    ),
    "mars": (
        "Rocky planet with basaltic crust, silicate mantle, metallic core, carbon-dioxide atmosphere, and iron-oxide-rich dust.",
        "mixed", "basaltic silicate crust|silicate mantle|iron-rich core|carbon dioxide atmosphere|iron oxide dust", "confirmed",
        "Water ice is confirmed in polar caps and the subsurface; landforms and minerals record ancient liquid water.", "oceans", REMOTE_NOTE,
    ),
    "jupiter": (
        "Gas giant dominated by hydrogen and helium with trace compounds and a compositionally graded heavy-element interior.",
        "mixed", "hydrogen|helium|trace methane and ammonia|heavy elements at depth", "confirmed",
        "Water has been measured in the atmosphere; its deep abundance and distribution remain under study.", "planets", REMOTE_NOTE,
    ),
    "saturn": (
        "Gas giant dominated by hydrogen and helium over a heavy-element-rich deep interior.",
        "mixed", "hydrogen|helium|trace methane and ammonia|heavy elements at depth", "confirmed",
        "Water compounds occur in the atmosphere and Saturn system; Saturn has no solid water-ice surface.", "planets", REMOTE_NOTE,
    ),
    "uranus": (
        "Ice giant with hydrogen-helium-methane atmosphere over hot dense water-ammonia-methane-rich fluid and a rocky core.",
        "mixed", "hydrogen|helium|methane|water-ammonia-methane-rich fluid|rocky core", "confirmed",
        "Water is a major modeled deep-interior constituent; ice denotes volatile composition, not a cold solid surface.", "planets", REMOTE_NOTE,
    ),
    "neptune": (
        "Ice giant with hydrogen-helium-methane atmosphere over hot dense water-ammonia-methane-rich fluid and a rocky core.",
        "mixed", "hydrogen|helium|methane|water-ammonia-methane-rich fluid|rocky core", "confirmed",
        "Water is a major modeled deep-interior constituent; methane ice crystals can occur in the atmosphere.", "planets", REMOTE_NOTE,
    ),
    "phobos": (
        "Dark porous rocky moon whose relation to carbonaceous asteroids and Mars impact material remains unresolved.",
        "suspected", "dark silicate-rich regolith|rock|possible carbonaceous material", "unknown",
        "No confirmed exposed water-ice inventory is represented by current measurements.", "moons", REMOTE_NOTE,
    ),
    "deimos": (
        "Dark porous rocky moon with broad spectral similarities to carbonaceous material; detailed mineralogy remains uncertain.",
        "suspected", "dark silicate-rich regolith|rock|possible carbonaceous material", "unknown",
        "No confirmed exposed water-ice inventory is represented by current measurements.", "moons", REMOTE_NOTE,
    ),
    "io": (
        "Rocky moon with silicate mantle, iron-rich core, sulfur-rich volcanic deposits, and sulfur-dioxide frost.",
        "mixed", "silicate rock|iron-rich core|sulfur compounds|sulfur dioxide frost", "not_established",
        "Io is water-depleted relative to other Galilean moons; a substantial water-ice layer is not established.", "moons", REMOTE_NOTE,
    ),
    "europa": (
        "Iron-core and rocky-mantle moon enclosed by a water-ice shell with salts and radiation-altered compounds.",
        "mixed", "iron-rich core|rocky mantle|water-ice shell|salts and sulfur-bearing compounds", "strong_evidence",
        "Surface ice is confirmed. Evidence for a global salty subsurface ocean is strong but awaits direct confirmation.", "oceans", REMOTE_NOTE,
    ),
    "ganymede": (
        "Differentiated moon with metallic core, rock, and multiple layers of water ice and probable liquid water.",
        "mixed", "metallic core|silicate rock|water ice|probable salty liquid water", "strong_evidence",
        "Water ice is confirmed and studies indicate a global underground saltwater ocean.", "oceans", REMOTE_NOTE,
    ),
    "callisto": (
        "Weakly differentiated mixture of rock and water ice under an ancient heavily cratered icy surface.",
        "mixed", "water ice|silicate rock|dark surface material", "strong_evidence",
        "Surface ice is confirmed and a subsurface ocean beneath a thick ice layer is considered likely.", "oceans", REMOTE_NOTE,
    ),
    "mimas": (
        "Low-density moon composed primarily of water ice with a smaller rocky fraction.",
        "mixed", "water ice|silicate rock", "suspected",
        "Surface water ice is established; a buried liquid-water ocean is proposed but remains under investigation.", "oceans", REMOTE_NOTE,
    ),
    "enceladus": (
        "Ice-rich moon with rocky interior, water-ice shell, global salty ocean, and plumes containing salts, silica, and organics.",
        "confirmed", "water ice|salty liquid water|silicate rock|organic and nitrogen-bearing compounds", "confirmed",
        "A global subsurface liquid-water ocean and water-rich plumes were established by Cassini observations.", "oceans",
        "Cassini sampled plume particles and gases directly; deeper structure combines observation and geophysical inference.",
    ),
    "tethys": (
        "Very low-density moon dominated by water ice with a modest rocky fraction.",
        "mixed", "water ice|silicate rock", "confirmed",
        "Water ice dominates the surface and bulk composition; no present global ocean is confirmed.", "moons", REMOTE_NOTE,
    ),
    "dione": (
        "Ice-rich moon made of water ice and rock with tectonically modified terrain.",
        "mixed", "water ice|silicate rock", "suspected",
        "Surface water ice is confirmed; a possible subsurface ocean is not confirmed.", "moons", REMOTE_NOTE,
    ),
    "rhea": (
        "Ice-rich moon composed mainly of water ice mixed with rock.",
        "mixed", "water ice|silicate rock", "confirmed",
        "Surface and bulk water ice are established; a present liquid ocean is not confirmed.", "moons", REMOTE_NOTE,
    ),
    "titan": (
        "Moon with water-ice crust, probable salty subsurface ocean, rocky interior, nitrogen atmosphere, and methane-ethane surface liquids.",
        "mixed", "water ice|silicate rock|nitrogen atmosphere|methane and ethane|organic aerosols", "strong_evidence",
        "Water ice forms the crust and a subsurface ocean is strongly suspected; surface lakes are hydrocarbons, not water.", "oceans", REMOTE_NOTE,
    ),
    "hyperion": (
        "Highly porous irregular moon dominated by water ice with rock and dark carbon-rich material.",
        "mixed", "water ice|silicate rock|dark carbon-rich material", "confirmed",
        "Water ice is observed on the surface; no liquid-water reservoir is confirmed.", "moons", REMOTE_NOTE,
    ),
    "iapetus": (
        "Ice-rich moon made of water ice and rock with bright icy terrain and a dark carbon-rich coating.",
        "mixed", "water ice|silicate rock|dark carbon-rich material", "confirmed",
        "Water ice is abundant in bright terrain; no present liquid-water ocean is confirmed.", "moons", REMOTE_NOTE,
    ),
    "ariel": (
        "Ice-rock Uranian moon with young-looking terrain and possible cryovolcanic materials.",
        "mixed", "water ice|silicate rock|dark carbon-bearing material", "confirmed",
        "Surface water ice is present; a current subsurface ocean is possible but unconfirmed.", "moons", REMOTE_NOTE,
    ),
    "umbriel": (
        "Dark Uranian moon composed broadly of water ice and rock with carbon-bearing surface material.",
        "mixed", "water ice|silicate rock|dark carbon-bearing material", "confirmed",
        "Surface water ice is present; a current liquid-water reservoir is not confirmed.", "moons", REMOTE_NOTE,
    ),
    "titania": (
        "Large Uranian moon composed of water ice and rock, probably differentiated to some degree.",
        "mixed", "water ice|silicate rock", "suspected",
        "Surface water ice is confirmed; models permit a subsurface ocean but none is confirmed.", "moons", REMOTE_NOTE,
    ),
    "oberon": (
        "Large Uranian moon made of water ice and rock with a dark heavily cratered surface.",
        "mixed", "water ice|silicate rock|dark carbon-bearing material", "suspected",
        "Surface water ice is confirmed; a possible deep ocean remains unconfirmed.", "moons", REMOTE_NOTE,
    ),
    "miranda": (
        "Small Uranian moon made of water ice and rock with highly disrupted terrain.",
        "mixed", "water ice|silicate rock", "confirmed",
        "Surface water ice is established; no present liquid-water ocean is confirmed.", "moons", REMOTE_NOTE,
    ),
    "triton": (
        "Icy moon with water-ice bedrock and a veneer rich in nitrogen, methane, and carbon-monoxide ices.",
        "mixed", "water ice|silicate rock|nitrogen ice|methane ice|carbon monoxide ice", "suspected",
        "Water ice is structural; a subsurface liquid-water ocean is possible but unconfirmed.", "oceans", REMOTE_NOTE,
    ),
    "nereid": (
        "Poorly characterized irregular moon likely composed of water ice mixed with rock.",
        "suspected", "probable water ice|probable silicate rock", "suspected",
        "Water ice is suspected but its abundance is poorly constrained.", "moons", REMOTE_NOTE,
    ),
    "ceres": (
        "Dwarf planet rich in hydrated salts, rock, clathrates, water ice, and evidence for brines.",
        "confirmed", "hydrated salts|silicate rock|water ice|clathrates|brines", "confirmed",
        "Ceres contains substantial subsurface water ice and evidence of briny material.", "ceres",
        "Dawn mapped mineralogy, gravity, morphology, and elemental composition; some deep structure remains inferred.",
    ),
    "psyche": (
        "Metal-rich asteroid probably containing a mixture of metal and rock; exact bulk composition remains a mission question.",
        "suspected", "iron-nickel-rich metal|silicate rock", "not_established",
        "A significant water-ice inventory is not established.", "psyche", TAXONOMY_NOTE,
    ),
    "bennu": (
        "Carbon-rich rubble pile with hydrated clays, carbonates, iron oxides and sulfides, phosphates, and organics.",
        "confirmed", "hydrated clay minerals|carbonates|iron oxides and sulfides|phosphates|organic material", "confirmed",
        "Returned samples show water-altered minerals; this is mineral-bound water evidence, not exposed surface ice.", "bennu",
        "OSIRIS-REx returned samples provide direct laboratory evidence.",
    ),
    "ryugu": (
        "Carbonaceous rubble pile with hydrated minerals, salts, and organic-rich primitive material in returned samples.",
        "confirmed", "carbonaceous rock|hydrated minerals|salts|organic material", "confirmed",
        "Returned samples contain water-altered and water-bearing minerals; exposed bulk surface ice is not established.", "asteroids",
        "Hayabusa2 sample analyses provide direct laboratory evidence; NASA summaries compare Ryugu and Bennu.",
    ),
}

ASTEROID_DATA = {
    "pallas": ("B-type carbonaceous silicate asteroid with remotely inferred mineralogy.", "carbonaceous silicates|possible hydrated minerals", "suspected"),
    "juno": ("S-type stony asteroid dominated by silicates and nickel-iron.", "silicate minerals|nickel-iron metal", "not_established"),
    "vesta": ("Differentiated basaltic protoplanet with crust, mantle, and iron-rich core.", "basaltic crust|silicate mantle|iron-rich core", "trace"),
    "hygiea": ("Dark C-type asteroid likely dominated by primitive carbonaceous clay and silicate material.", "carbonaceous material|clay and silicate minerals", "suspected"),
    "lutetia": ("Heterogeneous X-complex asteroid with rock-rich and metal-bearing material.", "silicate rock|metal-bearing material|carbonaceous surface material", "not_established"),
    "ida": ("S-type stony asteroid composed mainly of silicates and nickel-iron.", "silicate minerals|nickel-iron metal", "not_established"),
    "mathilde": ("Very porous C-type asteroid of primitive carbonaceous clay and silicate material.", "carbonaceous material|clay and silicate minerals", "suspected"),
    "davida": ("Large dark C-type asteroid likely made of primitive carbonaceous clay and silicate material.", "carbonaceous material|clay and silicate minerals", "suspected"),
    "interamnia": ("Large dark asteroid with carbonaceous taxonomic characteristics and uncertain mineralogy.", "probable carbonaceous material|silicate minerals", "unknown"),
    "gaspra": ("S-type stony asteroid dominated by silicates and nickel-iron.", "silicate minerals|nickel-iron metal", "not_established"),
    "itokawa": ("Rubble-pile S-type asteroid whose returned grains match LL ordinary chondrite material.", "ordinary-chondrite silicates|nickel-iron metal", "trace"),
    "didymos": ("S-type binary-asteroid primary interpreted as silicate-rich stony material.", "silicate minerals|nickel-iron metal", "not_established"),
    "apophis": ("Stony S/Q-type asteroid made of silicates mixed with nickel-iron.", "silicate minerals|nickel-iron metal", "not_established"),
    "eros": ("S-type asteroid with ordinary-chondrite-like silicates and nickel-iron.", "silicate minerals|nickel-iron metal", "not_established"),
}

WATER_TEXT = {
    "suspected": "Hydrated material or retained volatiles are plausible, but a present bulk water-ice reservoir is not confirmed.",
    "trace": "Water-bearing material may occur at low abundance; a native macroscopic ice reservoir is not established.",
    "unknown": "Remote observations do not establish whether a significant water or ice inventory is present.",
    "not_established": "A significant water or ice inventory is not established by the cited taxonomic evidence.",
}

for object_id, (summary, components, water_status) in ASTEROID_DATA.items():
    DATA[object_id] = (
        summary, "suspected", components, water_status, WATER_TEXT[water_status],
        "asteroids", TAXONOMY_NOTE,
    )

for object_id, name in (
    ("alpha_centauri_a", "Alpha Centauri A"),
    ("alpha_centauri_b", "Alpha Centauri B"),
    ("proxima_centauri", "Proxima Centauri"),
):
    DATA[object_id] = (
        f"{name} is a star made primarily of hydrogen and helium plasma with trace heavier elements.",
        "mixed", "hydrogen plasma|helium plasma|trace heavier elements", "not_applicable",
        "Stable liquid water or ice is not applicable to stellar plasma.", "sun",
        "Atmospheric abundances are measured spectroscopically; interiors follow stellar models.",
    )

for object_id, name in (
    ("proxima_centauri_b", "Proxima Centauri b"),
    ("proxima_centauri_d", "Proxima Centauri d"),
):
    DATA[object_id] = (
        f"{name} is dynamically confirmed, but bulk composition, atmosphere, surface state, and volatiles are unmeasured.",
        "unknown", "unknown; rocky composition is plausible from minimum mass but unconfirmed", "unknown",
        "No confirmed water vapor, liquid water, or water ice measurement is represented.", "exoplanets",
        "Mass and orbit do not uniquely determine composition; artist concepts are not treated as data.",
    )

DATA["alpha_centauri_system"] = (
    "Navigation marker for a multi-object stellar system, not one physical body with a bulk composition.",
    "not_applicable", "not applicable to a system reference", "not_applicable",
    "Water or ice must be described for individual bodies, not the system marker.", "solar",
    "The viewer stores this object only as a coordinate reference.",
)

PROFILES = {object_id: _profile(*values) for object_id, values in DATA.items()}


def composition_for_object(object_id: str, object_type: ObjectType | str) -> CompositionProfile:
    profile = PROFILES.get(object_id)
    if profile is not None:
        return profile.model_copy(deep=True)

    normalized_type = ObjectType(object_type)
    if normalized_type == ObjectType.spacecraft:
        return _profile(
            "Manufactured spacecraft; natural-body bulk composition categories do not apply.",
            "not_applicable", "engineered metals|electronics|scientific instruments|power and propulsion systems",
            "not_applicable", "No natural water or ice inventory is assigned to a spacecraft marker.",
            "solar", "This is a classification note, not a detailed spacecraft bill of materials.",
        )
    return _profile(
        "No sufficiently specific curated composition profile is available.",
        "unknown", "unknown", "unknown",
        "The presence or absence of water and ice is not established in this catalog.",
        "solar", "Unknown values are retained explicitly rather than inferred from display color or orbital class.",
    )
