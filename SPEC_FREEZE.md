# P093 PinConflict — SPEC_FREEZE (2026-12-25, after pilot, before census)

## Pilot (independent reproduction of dot pre-check)
Offsets 0/1000/10000/20000/30000 ×100 by downloads, project_type=mod,
total_hits=81,288 (matches dot), 105 formal release game versions (matches dot).
Found 26 exact required pins (matches dot). Eligible: 25 edges / 19 source
projects; conflict edges 5 / conflict projects 4 (dot: 24/18, 4/3 — small
definition drift: we count both liquidfuel-ultra-compat edges and keep
cosmetic-armor; direction and magnitude agree). Conflict sources span
≥3 teams and include 2025–2026 releases (indium 2025-02-25,
true-attack-indicator 2026-03-17, liquidfuel-ultra-compat 2026-09-14).
GO gate (≥3 independent teams, ≥3 recent witnesses, determinable ≥95%):
PASS. Determinable 500/500.

## Frozen definitions
- Frame: Modrinth search project_type=mod, index=downloads, census of
  top 15,000 projects on 2026-12-25. One source version per project:
  search hit `latest_version`.
- Edge: dependency_type=required AND version_id non-null (exact pin).
  Project-only, optional, incompatible, embedded excluded, counted.
- Eligible edge: source and pinned dependency version status=listed,
  dependency project_type=mod, ≥1 common loader, source declares ≥1 formal
  (version_type=release) game version.
- conflict_partial: some source formal versions absent from pinned dep's
  declared game_versions, some shared. conflict_total: none shared.
- Headline (project level): share of projects with ≥1 eligible pin that
  have ≥1 conflict edge. Partial and total reported separately; total-only
  is a co-headline sensitivity. Edge level secondary.
- Census of frame: no sampling CI. Team-cluster descriptive SE only.
- Recent subgroup: source version date_published ≥ 2025-01-01.
- Decomposition mandatory: by rank band, source year, loader (common),
  dependency project concentration, team concentration, partial vs total,
  missing-version count distribution.
- Sensitivities: total-only; exclude partial where missing versions are
  only older than all shared (stale-tag); one-edge-per-source (first);
  exclude same-team edges; downloads-weighted.
- Non-claims: declaration inconsistency only. No crash claim, no claim the
  dependency cannot run untagged, no claim no other dep version fits.
  Loader×game-version joint tagging is not in the API: a version's loaders
  and game_versions are separate lists, so a missing formal version might
  belong to a different loader variant — disclosed, mitigated by common
  loader requirement, not eliminated.
- CLI `pin-conflict <slug|id>`: checks latest_version's exact pins live;
  exit 1 conflict, 0 none/no eligible, 2 fetch/parse failure.
- Manual audit: random 60 eligible projects (seed 9303) or all if fewer,
  per-case notes reading source/dep declarations; both classes.

## R2 addendum (2026-12-25)
Frozen one-edge-per-source and exclude-same-team sensitivities now reported (latter vacuous, 0 edges); stale/fabric-api exclusions tagged independently with combined and keep-denominator variants; loader decomposition corrected from alphabetical first-loader to single-loader-only plus non-exclusive any-loader; CLI gained --version-id, pin de-duplication, not-a-mod exit 2; packwiz citation replaced with official docs. Headline unchanged.

## R3 addendum (2026-12-25)
Combined stale+fabric-api sensitivity corrected: stale-only partials are reclassified non-conflict (denominator 536 after dropping fabric-api-only projects; 10.82% 58/536, keep-denominator 9.09% 58/638), not filtered out by outcome. CLI merges dependency-version project_id when the dependency object omits it. Withdrawn first-loader grouping removed from summary/code/docs. Headline unchanged.
