# Star System Viewer

## Preface

This is EveryCarpet, the Human author. Everything but this has been done by Codex.

I have intended to create the precursor and proof-of-concept to a ‘Google Maps for the Universe’. I am not by any means a programmer or, I believe, truly skilled at using AI.

If any of you end up doing something significant with this, I ask that you buy me a Chipotle bowl, and continue to experience that difficult synthesis of being yourself and being moral.

I thank you for your time and wish you well in your endeavors. May we all live happy, healthy, loving, and beautiful lives.

[Editable Word edition](INTRODUCTION.docx?raw=true). The author's preface is followed by a real page break in Word; GitHub's continuous view uses the divider below.

---

## Introduction

*Project history and engineering perspective, drafted with AI assistance.*

Star System Viewer, or SSV, began with a simple wish: to put points in space, give them names, and explore the relationships between them. It has grown into a local-first application for exploring the Solar System, inspecting astronomical sources, finding lunar features, and keeping private notes about places of interest. Its purpose is to make space more understandable to people who are curious about it, not only to people already comfortable with orbital mechanics.

A useful map does more than show an object. It helps its reader ask where that position came from, what time it describes, and how much confidence to place in it. SSV is an attempt to bring those questions into the same view as the planets, moons, and spacecraft.

### From an Imagined Galaxy to the Solar System

The earliest prototype was an editable three-dimensional map. Points, labels, connecting lines, and a grid supplied the vocabulary. Experiments with a fictional galaxy and its trade routes explored how a large imagined space might be organized. Camera movement, selection, zoom, and the ability to hide distracting controls mattered even at that stage: a map that cannot be comfortably explored is difficult to understand.

The project's direction then changed. Rather than continue filling an invented galaxy, the work turned toward a star-system viewer grounded in public astronomical information. A point could no longer be just a convenient mark. It needed a source, a time, units, and a declared frame of reference. A Python backend took responsibility for obtaining and validating scientific data, while the viewer concentrated on presenting it.

The Moon became a particularly demanding test. A convincing surface needed to remain a sphere as the camera moved around it, retain readable labels, and respond quickly enough for close inspection. NASA imagery and official lunar names gave the surface a documented visual and geographic basis. Repeated work on rendering and interaction made performance a practical requirement rather than a finishing touch.

Search, simulation-time controls, satellite inspection, private pins, bookmarks, and offline reference data followed. Work also moved below the visible interface: provider adapters, caching, bounded source requests, explicit fallback behavior, tests, and packaging. The Windows application keeps the browser-based viewer inside a desktop window, so using it does not require running a development environment. That change concerns delivery, not a different astronomical model.

### The Name

SSV is the initialism of **Star System Viewer**. The name states a scope and a restraint. A star system includes relationships between objects, not merely a collection of isolated points. A viewer helps people inspect those relationships; the name does not claim the authority of a navigation service or mission-planning system.

The earlier name **Sol System Viewer** remains in some directories and technical identifiers. Sol names our Sun, and the Solar System remains the application's practical starting point. The broader name leaves room for later work on nearby systems without suggesting that a trustworthy interstellar map has already been completed.

### The Engineering Philosophy

**Make the evidence visible.** A plotted location should carry its source and epoch, meaning the time to which the data applies. Approximate calculations, cached observations, propagated satellite estimates, and fixed reference positions are different kinds of information. They should not acquire the same apparent certainty merely because the renderer draws them similarly.

**Keep scientific meaning separate from display choices.** Kilometers, timescales, coordinate frames, and the distinction between a physical body and a system's center of mass belong to the data model. Camera transformations and exaggerated display sizes belong to the presentation. A new provider should be replaceable without quietly changing what a position means.

**Prefer an honest gap to an invented answer.** If an orbit is unavailable or a source cannot support a requested time or target, the application should say so. A public catalog record need not have a point on the map. Publicly available information about restricted spacecraft is within the project's intended scope; reconstructing withheld trajectories is not.

**Treat responsiveness as part of understanding.** Smooth navigation lets a person investigate scale and shape. Lag, overlapping labels, and ambiguous selection can make correct data difficult to interpret. More detail is not automatically an improvement. Rendering changes should earn their cost through measured benefit, and working navigation should not be discarded simply because a replacement looks more elaborate.

**Respect the people and institutions behind the data.** The application should cache remote results, observe source update intervals, and degrade gracefully when a service is unavailable. Moving a camera must not generate a stream of upstream requests. Original names, scientific provenance, and required notices should survive processing and packaging.

**Keep personal exploration personal.** Notes and saved places should remain local by default. Export and import are essential: a person's work should not depend entirely on one browser profile surviving indefinitely. Sharing the program must not mean sharing the developer's or the user's private records.

**Leave understandable work behind.** Small, testable modules, explicit contracts, readable documentation, and reversible changes make the project easier to maintain. The human role has supplied direction, priorities, and acceptance of the experience; AI coding assistance has supported implementation, investigation, testing, and documentation. Neither form of contribution replaces verification.

### What the Present Viewer Does Not Claim

The default planetary provider is still an approximate model. Its temporary Earth display uses an Earth-Moon-barycenter compatibility alias, which is disclosed rather than presented as a solved physical-center calculation. A separate local DE440s development path exists, but the download does not silently activate it or include its kernel. The bundled Moon and asteroid reference positions describe fixed epochs, not their current positions.

Satellite estimates depend on the age and availability of public orbital elements. Body sizes may be exaggerated for legibility. Lunar imagery and feature labels do not by themselves supply terrain elevation. These are limits on interpretation, not details that should be hidden in order to make the scene look more complete. SSV is for exploration and learning, not operational navigation, collision avoidance, or spacecraft targeting.

### A Direction for Future Work

The long-term ambition is a civilian spatial index of the Solar System: natural bodies, publicly knowable artificial objects, surface locations, and the infrastructure of exploration, connected to evidence that people can inspect. Nearby-star views, terrain, and richer surface registries are possible extensions, not accomplishments asserted by this introduction.

The most valuable progress will not always add another object or effect. It may make installation simpler, uncertainty clearer, a saved place safer, or an existing search easier to use. A release should be judged by whether another person can open it, understand what it shows, and discover something worth returning to.

SSV-authored code uses Apache-2.0; third-party software and scientific assets retain their own terms and attribution requirements. The project depends on public scientific work, including NASA/JPL resources and the USGS/IAU lunar nomenclature authority, as well as the open-source libraries that make its implementation possible. The intention is to leave a useful starting point that others can inspect, challenge, repair, and extend.

### Further Reading

- [Project overview and setup](README.md)
- [Current provider selection and scientific boundaries](docs/astronomy/provider-selection.md)
- [Moon imagery and official feature names](docs/assets/moon-assets.md)
- [Private pins and bookmarks](docs/private-saved-places.md)
- [License scope](LICENSING.md) and [third-party notices](THIRD_PARTY_NOTICES.md)
- [Contributing](CONTRIBUTING.md) and [roadmap](docs/roadmap.md)
