# Composition metadata

The composition catalog is static backend metadata. It is deliberately separate from JPL Horizons state vectors, because an ephemeris source provides position and velocity rather than a complete mineralogical model.

## Fields

Every catalog object receives:

- `summary`
- `confidence`
- `principal_components`
- `water_ice_status`
- `water_ice_summary`
- `evidence_note`
- `source_name`
- `source_url`

## Composition confidence

- `confirmed`: direct samples or strong direct measurements establish the listed material.
- `mixed`: directly measured surface or atmospheric composition is combined with a model-based interior.
- `suspected`: remote taxonomy, spectroscopy, density, or formation models support the interpretation, but no direct sample confirms the bulk composition.
- `unknown`: current measurements do not determine bulk composition.
- `not_applicable`: the viewer record is an engineered spacecraft or a multi-object navigation marker rather than one natural body.

## Water and ice status

Water status is independent of the general composition confidence:

- `confirmed`: water, water ice, water-bearing minerals, or water vapor has direct observational or sample evidence.
- `strong_evidence`: the surface ice may be direct, while a stated subsurface ocean remains strongly inferred rather than sampled.
- `suspected`: models or remote evidence allow water or ice, but the inventory is not confirmed.
- `trace`: low-abundance vapor, hydration, or water-bearing material is reported without a macroscopic ice reservoir.
- `not_established`: the cited evidence does not establish a significant water or ice inventory.
- `unknown`: available observations do not resolve the question.
- `not_applicable`: a natural water inventory is not a meaningful field for the object record.

A `confirmed` water status does not always mean exposed ice. Bennu and Ryugu, for example, carry direct evidence for water-altered or water-bearing minerals rather than a claim of exposed surface glaciers.

## Source hierarchy

The first pass uses official NASA sources:

- [NASA Solar System facts](https://science.nasa.gov/solar-system/solar-system-facts/)
- [NASA planet facts](https://science.nasa.gov/solar-system/planets/)
- [NASA moon facts](https://science.nasa.gov/solar-system/moons/facts/)
- [NASA Ocean Worlds](https://science.nasa.gov/solar-system/ocean-worlds/)
- [NASA asteroid composition classes](https://science.nasa.gov/solar-system/asteroids/facts/)
- [NASA Mercury facts](https://science.nasa.gov/mercury/facts/)
- [NASA Moon facts](https://science.nasa.gov/moon/facts/)
- [NASA Dawn Ceres science](https://science.nasa.gov/mission/dawn/science/ceres/)
- [NASA Bennu facts](https://science.nasa.gov/solar-system/asteroids/101955-bennu/facts/)
- [NASA Psyche mission overview](https://science.nasa.gov/mission/psyche/mission-overview/)
- [NASA terrestrial exoplanet overview](https://science.nasa.gov/exoplanets/terrestrial/)

## Limitations

- Broad C-, S-, B-, Q-, and X-complex asteroid descriptions are remote taxonomic interpretations, not sample-level assays.
- Planet and moon interiors are commonly model-based even when surfaces and atmospheres are directly measured.
- Proxima Centauri b and d retain `unknown` composition and water status. Minimum mass and orbit do not prove a rocky surface, atmosphere, ocean, or ice.
- Spacecraft receive `not_applicable` natural-body profiles. The viewer does not pretend that a short engineered-material summary is a complete bill of materials.
- This catalog should be revised as mission results improve. It must not silently convert artist concepts, display colors, or orbital class into composition data.
