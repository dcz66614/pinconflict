# P093 PinConflict — results summary (2026-12-25)

All numbers from results/summary.json (single source).

- Frame: Modrinth mods by downloads, census top 15,000 of 81,288 total;
  105 formal release game versions; one latest version per project.
- Pilot: 500 projects, 26 exact pins, 19 eligible projects,
  4 conflict projects (GO gate passed).
- Eligible: 638 projects / 888 edges (953 exact pins total;
  excluded: 53 no common loader, 9 dep not mod, 1 unlisted,
  1 dep version missing, 1 no formal source version).
- **Headline: 147/638 = 23.04% conflict projects** (112 partial,
  35 total; total-only 5.49%). Edge level 180/888 = 20.27%.
  Author-cluster SE 2.24 pp (494 clusters). Unconditional 147/15000 = 0.98%.
- Decomposition: 2023 sources 52.82% (75/142); 2026 sources 13.37%
  (50/374); recent 2025+ 13.49% (58/430), recent total 6.51% (28/430);
  pre-2025 42.79% (89/208). Single-common-loader only: fabric 34.87%
  (106/304), forge 9.35% (13/139), neoforge 8.11% (12/148), 40 multi-loader
  excluded. Rank bands: 101-1000 23.81% (5/21),
  1001-5000 27.78% (40/144), 5001-15000 21.44% (101/471).
- Concentration: fabric-api in 80/180 conflict edges, cloth-config 11;
  115 conflict authors, largest 10 projects. Missing-release count:
  1 in 99/180 edges, max 27.
- Sensitivities: exclude stale-tag partials 13.32% (85/638);
  exclude fabric-api edges 14.55% (78/536); exclude both 10.82% (58/536);
  downloads-weighted 20.82%.
- Audit: 60 random eligible projects (seed 9303), per-case notes,
  60/60 agree (45 no-conflict / 10 partial / 5 total), single annotator.
- CLI live check: `pin-conflict indium` -> conflict_partial
  missing 1.20.5/1.20.6, exit 1 (matches census).
- Non-claims: declaration inconsistency only; no crash/runtime claim;
  loader x game-version joint tagging unobservable in API.

- Sensitivities (project-level, denominators explicit): one-edge-per-source
  first 21.47% (137/638); exclude stale+fabric-api 10.82% (58/536;
  stale-only partials reclassified non-conflict, not dropped from the
  denominator; keep-denominator variant 9.09% 58/638);
  exclude fabric-api keep-denominator 12.23% (78/638) vs drop-denominator
  14.55% (78/536); exclude-same-team vacuous (0 edges).
- Loader units: any-common-loader non-exclusive in summary.json
  (quilt 41.67% 15/36).
