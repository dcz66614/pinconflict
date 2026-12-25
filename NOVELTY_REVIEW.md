# Novelty review — P093 PinConflict (2026-12-25)

## Claim (narrow)
First population measurement we could find of a specific declaration
inconsistency: a Modrinth mod's latest version exact-pins a required
dependency version whose declared formal game versions do not cover all
formal game versions the source declares (shared loader required).
Contribution is the measurement + auditable CLI, not dependency resolution.

## Near neighbours (read 2026-12-25)
- Modrinth API docs: version objects carry dependencies with nullable
  version_id and dependency_type in {required, optional, incompatible,
  embedded}; game_versions and loaders are separate lists.
  https://docs.modrinth.com/api/operations/getversion
- packwiz manages Modrinth mods for a pack's Minecraft version and loader
  (official documentation, read 2026-12-25) — a resolver/pack tool, not a
  population audit of exact-pin declaration conflicts.
  https://packwiz.infra.link/
- Launchers/pack tools (Modrinth App, packwiz, ServerPackCreator) handle
  pinned dependencies case-by-case; search found individual issue reports
  about pinned required dependencies and missing game-version tags, not a
  census with this headline definition.
- Empirical Minecraft-mod studies exist (dependency/conflict analyses on
  CurseForge/Modrinth corpora); targeted search on 2026-12-25 found none
  measuring exact-pin × declared-game-version coverage at population scale.
  This is a targeted search result, not proof of absence.

## Risks / mitigations
- "Just a resolver feature": CLI is deliberately an auditor (exit codes,
  missing-version list), and the paper's contribution is prevalence +
  decomposition (partial vs total, stale tags, team/dep concentration).
- Declaration ≠ runtime: stated everywhere; untagged-but-working and
  loader×version joint-tagging ambiguity disclosed as limitations.
- dot's packwiz issue #198 lead was not independently verified in this
  review and is not cited as evidence.
