# Changelog

## [0.18.5](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.18.4...v0.18.5) (2027-01-02)


### Bug Fixes

* **deps:** update dependency boto3 to v1.45.11 ([#794](https://github.com/rknightion/grafana-cloud-org-insights/issues/794)) ([7e974c1](https://github.com/rknightion/grafana-cloud-org-insights/commit/7e974c1ff39f2f223f6664c006926be37ec68cba))


### Build and CI

* combine small PR checks via rknightion/.github v1.72.0 ([#796](https://github.com/rknightion/grafana-cloud-org-insights/issues/796)) ([1f63161](https://github.com/rknightion/grafana-cloud-org-insights/commit/1f63161a74ab7525e29b4f8a8b3fd6356c2b00e6))
* keep release candidates in draft until image publication succeeds ([#790](https://github.com/rknightion/grafana-cloud-org-insights/issues/790)) ([7606bc1](https://github.com/rknightion/grafana-cloud-org-insights/commit/7606bc10e128ae7a77b23c470ff8d15a4ecc45b7))


### Miscellaneous

* **ci:** retire the trigger-docs-sync workflow ([#808](https://github.com/rknightion/grafana-cloud-org-insights/issues/808)) ([7da8a09](https://github.com/rknightion/grafana-cloud-org-insights/commit/7da8a0930ffa479f6827653e41b8dacb31c9f1c9))
* **deps:** update cgr.dev/chainguard/python docker digest to 07df561 ([#806](https://github.com/rknightion/grafana-cloud-org-insights/issues/806)) ([d07d879](https://github.com/rknightion/grafana-cloud-org-insights/commit/d07d879eb42aa900b0a00e51d1c3188a1c87a1c5))
* **deps:** update cgr.dev/chainguard/python docker digest to 174707d ([#801](https://github.com/rknightion/grafana-cloud-org-insights/issues/801)) ([c9379b7](https://github.com/rknightion/grafana-cloud-org-insights/commit/c9379b7d07c94d5efba5c1d0fc501e31e2dd5a28))
* **deps:** update cgr.dev/chainguard/python docker digest to 6a6c98d ([#804](https://github.com/rknightion/grafana-cloud-org-insights/issues/804)) ([6500ab6](https://github.com/rknightion/grafana-cloud-org-insights/commit/6500ab648efa559755c3a79b52cf55df34517aba))
* **deps:** update cgr.dev/chainguard/python docker digest to eab23ed ([#799](https://github.com/rknightion/grafana-cloud-org-insights/issues/799)) ([7e1f44a](https://github.com/rknightion/grafana-cloud-org-insights/commit/7e1f44ac872fd361343d2e4c1cb3d47762e6ef78))
* **deps:** update peter-evans/repository-dispatch action to v4.0.2 ([#791](https://github.com/rknightion/grafana-cloud-org-insights/issues/791)) ([79cfc29](https://github.com/rknightion/grafana-cloud-org-insights/commit/79cfc29a0cf42b4ca15bd0ac60700f84aab3f08b))
* **deps:** update rknightion/.github action to v1.70.0 ([#779](https://github.com/rknightion/grafana-cloud-org-insights/issues/779)) ([a0d2a5d](https://github.com/rknightion/grafana-cloud-org-insights/commit/a0d2a5d29fb03d33a06ed5754bdd07abc2cdfb07))
* **deps:** update rknightion/.github action to v1.71.0 ([#792](https://github.com/rknightion/grafana-cloud-org-insights/issues/792)) ([9ece796](https://github.com/rknightion/grafana-cloud-org-insights/commit/9ece79619725a9da96e2b020bda28bda3e5348eb))
* **deps:** update rknightion/.github action to v1.72.0 ([#793](https://github.com/rknightion/grafana-cloud-org-insights/issues/793)) ([6805d80](https://github.com/rknightion/grafana-cloud-org-insights/commit/6805d80ed978d0bb0bd9177fdc0115087e6f7edf))
* **deps:** update rknightion/.github action to v1.72.1 ([#805](https://github.com/rknightion/grafana-cloud-org-insights/issues/805)) ([6a5a0d4](https://github.com/rknightion/grafana-cloud-org-insights/commit/6a5a0d40fdac832d73aeb150e347ebdd73c706c3))
* **vended:** sync from rknightion/.github main ([#807](https://github.com/rknightion/grafana-cloud-org-insights/issues/807)) ([35c0968](https://github.com/rknightion/grafana-cloud-org-insights/commit/35c096878eee4313316771cb2b8938010bb1247b))
* **vended:** sync from rknightion/.github main ([#810](https://github.com/rknightion/grafana-cloud-org-insights/issues/810)) ([9102465](https://github.com/rknightion/grafana-cloud-org-insights/commit/91024654807f572dae3670bc9e9104f694b60689))

## [0.18.4](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.18.3...v0.18.4) (2026-12-30)


### Bug Fixes

* distinguish paused stack gaps and normalise provisioning settings ([#785](https://github.com/rknightion/grafana-cloud-org-insights/issues/785)) ([3532132](https://github.com/rknightion/grafana-cloud-org-insights/commit/35321324473943972a44300b5af4157785e03acc))


### Miscellaneous

* **deps:** update cgr.dev/chainguard/python docker digest to 0760442 ([#789](https://github.com/rknightion/grafana-cloud-org-insights/issues/789)) ([b067519](https://github.com/rknightion/grafana-cloud-org-insights/commit/b067519b973b14b463d9d0a09b268d8e331ad4db))

## [0.18.3](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.18.2...v0.18.3) (2026-12-29)


### Bug Fixes

* apply signal-specific usage thresholds to stack counts ([#759](https://github.com/rknightion/grafana-cloud-org-insights/issues/759)) ([dc45bac](https://github.com/rknightion/grafana-cloud-org-insights/commit/dc45baceb7f658e3adcd4c01db4c184bf6b4cb8a))
* clear recovery alerts on the latest healthy scan ([#760](https://github.com/rknightion/grafana-cloud-org-insights/issues/760)) ([a4699d0](https://github.com/rknightion/grafana-cloud-org-insights/commit/a4699d065ba26503dfa4384bbd94052dc1712b5e))
* **deps:** update dependency boto3 to v1.45.10 ([#769](https://github.com/rknightion/grafana-cloud-org-insights/issues/769)) ([f448143](https://github.com/rknightion/grafana-cloud-org-insights/commit/f448143d641c30e56805f1b3ebf286039b22a96e))
* **deps:** update dependency boto3 to v1.45.9 ([#501](https://github.com/rknightion/grafana-cloud-org-insights/issues/501)) ([d4c4e63](https://github.com/rknightion/grafana-cloud-org-insights/commit/d4c4e63043ede1f1ee933fe7e40b050841e1c804))
* exclude stale paused-stack observations from cost calculations ([#776](https://github.com/rknightion/grafana-cloud-org-insights/issues/776)) ([cb37bf7](https://github.com/rknightion/grafana-cloud-org-insights/commit/cb37bf77672f5bc911e060cd87613d5bb9fc4593))
* filter carried token values at the selected UTC month boundary ([#764](https://github.com/rknightion/grafana-cloud-org-insights/issues/764)) ([8fab1f4](https://github.com/rknightion/grafana-cloud-org-insights/commit/8fab1f4a61acc9dd4caf9cedd5bf1c51973bec52))
* ignore stale credential ages after recovery ([#770](https://github.com/rknightion/grafana-cloud-org-insights/issues/770)) ([47437b2](https://github.com/rknightion/grafana-cloud-org-insights/commit/47437b2a49c7ff6134b1fffb51706f6b96eafe35))
* keep paused and deliberately omitted stack series out of hourly carry ([#763](https://github.com/rknightion/grafana-cloud-org-insights/issues/763)) ([f7ffcb7](https://github.com/rknightion/grafana-cloud-org-insights/commit/f7ffcb778aa69acba087144e0f9a1dbf285d2868))
* reject unsupported stack filters and report unknown slugs ([#765](https://github.com/rknightion/grafana-cloud-org-insights/issues/765)) ([a780445](https://github.com/rknightion/grafana-cloud-org-insights/commit/a780445fe9b304bddbe48ffe4d95fad490bf63ef))
* reject unsupported subset flags before full-estate comparisons ([#777](https://github.com/rknightion/grafana-cloud-org-insights/issues/777)) ([0ea2268](https://github.com/rknightion/grafana-cloud-org-insights/commit/0ea22688b47d94b58e537dd0fd2eb7c0ca7f76cc))
* separate maturity rubrics and report the lowest score as worst ([#773](https://github.com/rknightion/grafana-cloud-org-insights/issues/773)) ([b5f8740](https://github.com/rknightion/grafana-cloud-org-insights/commit/b5f87401a230fd8903901e7e114a993172d01aec))


### Refactoring

* build Usage tabs from the ordered inventory readers ([#768](https://github.com/rknightion/grafana-cloud-org-insights/issues/768)) ([5b4de83](https://github.com/rknightion/grafana-cloud-org-insights/commit/5b4de83f06ecbd2e170c985cb0b3b6384056695b))


### Build and CI

* scope CodeQL triggers to relevant paths ([#756](https://github.com/rknightion/grafana-cloud-org-insights/issues/756)) ([9a99d11](https://github.com/rknightion/grafana-cloud-org-insights/commit/9a99d117986b94ed3d53f29059ed3c6e270c4b46))


### Documentation

* put dashboard and deployment guides upfront ([#742](https://github.com/rknightion/grafana-cloud-org-insights/issues/742)) ([aa8dba5](https://github.com/rknightion/grafana-cloud-org-insights/commit/aa8dba51add18c2beddf6b6ec10280bf479ddc72))
* refresh documentation for changes since 3ce97e7ff11f ([#778](https://github.com/rknightion/grafana-cloud-org-insights/issues/778)) ([422b056](https://github.com/rknightion/grafana-cloud-org-insights/commit/422b05629b822a0fd5e405750d29fe41bb838922))
* refresh documentation for changes since e1b227129bbf ([#771](https://github.com/rknightion/grafana-cloud-org-insights/issues/771)) ([3ce97e7](https://github.com/rknightion/grafana-cloud-org-insights/commit/3ce97e7ff11f63bfe868b396446afabc41793d31))
* refresh documentation for changes since v0.18.2 ([#767](https://github.com/rknightion/grafana-cloud-org-insights/issues/767)) ([e1b2271](https://github.com/rknightion/grafana-cloud-org-insights/commit/e1b227129bbfa7fedc8f030ccd275876d9dc2318))


### Miscellaneous

* **deps:** lock file maintenance ([#743](https://github.com/rknightion/grafana-cloud-org-insights/issues/743)) ([0101f2f](https://github.com/rknightion/grafana-cloud-org-insights/commit/0101f2f423a960794d090ba62406dd1edc2468ef))
* **deps:** update cgr.dev/chainguard/python docker digest to 1ccdc81 ([#757](https://github.com/rknightion/grafana-cloud-org-insights/issues/757)) ([7fed4af](https://github.com/rknightion/grafana-cloud-org-insights/commit/7fed4afa1c7d9682c7e32a9af2e33ec80f7679c9))
* **deps:** update cgr.dev/chainguard/python docker digest to 5e04c14 ([#740](https://github.com/rknightion/grafana-cloud-org-insights/issues/740)) ([7c24e42](https://github.com/rknightion/grafana-cloud-org-insights/commit/7c24e421b590814ba7098dfa36008c44a3662920))
* **deps:** update rknightion/.github action to v1.69.10 ([#744](https://github.com/rknightion/grafana-cloud-org-insights/issues/744)) ([31bbda8](https://github.com/rknightion/grafana-cloud-org-insights/commit/31bbda88db6f28673e2c2f5392f1fe0994793bfb))
* **deps:** update rknightion/.github action to v1.69.11 ([#745](https://github.com/rknightion/grafana-cloud-org-insights/issues/745)) ([9c89653](https://github.com/rknightion/grafana-cloud-org-insights/commit/9c896535ab3e54efe17ea5a91590e0bacd9c61d4))
* **deps:** update rknightion/.github action to v1.69.12 ([#747](https://github.com/rknightion/grafana-cloud-org-insights/issues/747)) ([fec2de5](https://github.com/rknightion/grafana-cloud-org-insights/commit/fec2de55474a12def84ad617e0b89523608538e6))
* **deps:** update rknightion/.github action to v1.69.13 ([#751](https://github.com/rknightion/grafana-cloud-org-insights/issues/751)) ([ec10554](https://github.com/rknightion/grafana-cloud-org-insights/commit/ec10554bc9296dba36ac7c5396606d7dd58a39d2))
* **deps:** update rknightion/.github action to v1.69.7 ([#738](https://github.com/rknightion/grafana-cloud-org-insights/issues/738)) ([7e3b35a](https://github.com/rknightion/grafana-cloud-org-insights/commit/7e3b35a49da13a3babc5c91cfd04fd19e64dfb7e))
* **deps:** update rknightion/.github action to v1.69.8 ([#739](https://github.com/rknightion/grafana-cloud-org-insights/issues/739)) ([09116c2](https://github.com/rknightion/grafana-cloud-org-insights/commit/09116c21453d51ae337a5df6036ea4ed54257def))
* **vended:** sync from rknightion/.github main ([#746](https://github.com/rknightion/grafana-cloud-org-insights/issues/746)) ([6372284](https://github.com/rknightion/grafana-cloud-org-insights/commit/6372284f6b9be32c737f943000fce4be0322ac2f))
* **vended:** sync from rknightion/.github main ([#758](https://github.com/rknightion/grafana-cloud-org-insights/issues/758)) ([eba1729](https://github.com/rknightion/grafana-cloud-org-insights/commit/eba1729fbb8f7e37dc4ff4bef8a6fb9810139408))
* **vended:** sync from rknightion/.github main ([#772](https://github.com/rknightion/grafana-cloud-org-insights/issues/772)) ([5b6d0cb](https://github.com/rknightion/grafana-cloud-org-insights/commit/5b6d0cbb9a7253333dbb60a8233b329000910d15))

## [0.18.2](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.18.1...v0.18.2) (2026-12-27)


### Bug Fixes

* **carry:** stop republishing omitted and stale estate metrics ([#736](https://github.com/rknightion/grafana-cloud-org-insights/issues/736)) ([8161f2a](https://github.com/rknightion/grafana-cloud-org-insights/commit/8161f2aa4aa5070bad249224d8a27e97766192a4))

## [0.18.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.18.0...v0.18.1) (2026-12-27)


### Miscellaneous

* **deps:** update rknightion/.github action to v1.69.1 ([#728](https://github.com/rknightion/grafana-cloud-org-insights/issues/728)) ([3ac0480](https://github.com/rknightion/grafana-cloud-org-insights/commit/3ac0480098a8e857cced3995b822d647bf7d0ee2))
* **vended:** sync from rknightion/.github main ([#729](https://github.com/rknightion/grafana-cloud-org-insights/issues/729)) ([a4e11e5](https://github.com/rknightion/grafana-cloud-org-insights/commit/a4e11e5735157e945c79882cb18d1b15dfbe9ad3))

## [0.18.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.17.2...v0.18.0) (2026-12-27)


### Features

* add an optional paused active-series surge alert ([#711](https://github.com/rknightion/grafana-cloud-org-insights/issues/711)) ([19a6894](https://github.com/rknightion/grafana-cloud-org-insights/commit/19a689489a3d3dd55836621c2eb13c30f99eee0d))
* **alerts:** notify on task failures and link recovery steps ([#675](https://github.com/rknightion/grafana-cloud-org-insights/issues/675)) ([dc7321a](https://github.com/rknightion/grafana-cloud-org-insights/commit/dc7321a207fb70208ed1625886f408a17dcb8185))
* **cost:** group measured usage and savings by stack policy ([#676](https://github.com/rknightion/grafana-cloud-org-insights/issues/676)) ([8765e85](https://github.com/rknightion/grafana-cloud-org-insights/commit/8765e85ad7c0dcb6de593a1d4f4788dbca1035a6))


### Bug Fixes

* **dashboards:** align link labels, time ranges and stack controls ([#683](https://github.com/rknightion/grafana-cloud-org-insights/issues/683)) ([62810c8](https://github.com/rknightion/grafana-cloud-org-insights/commit/62810c892f674f47e30c9ab31033548ee213adeb))
* **dashboards:** clarify unfiltered estate-wide view tables and verify stack skipUrlSync ([#721](https://github.com/rknightion/grafana-cloud-org-insights/issues/721)) ([beb36b9](https://github.com/rknightion/grafana-cloud-org-insights/commit/beb36b991eb726a701caf99bebc13b7af96aada0))
* **dashboards:** set cadence-appropriate default windows for remaining dashboards ([#719](https://github.com/rknightion/grafana-cloud-org-insights/issues/719)) ([11328e5](https://github.com/rknightion/grafana-cloud-org-insights/commit/11328e52c5fab004fd9d6f7447584371d91e0fc8))
* **deps:** update boto3 to v1.45.8 and drop the botocore constraint ([#674](https://github.com/rknightion/grafana-cloud-org-insights/issues/674)) ([2d30914](https://github.com/rknightion/grafana-cloud-org-insights/commit/2d309142e2febc61ffcad4cf8e67ff5ed0e87ac6))
* load each foreign scan once per hydration ([#684](https://github.com/rknightion/grafana-cloud-org-insights/issues/684)) ([c4c9025](https://github.com/rknightion/grafana-cloud-org-insights/commit/c4c9025d199a1d1a0bcb74e9ca7cf9994bd7ec56))
* remove absolute home-directory paths and filter departed stacks from pillar reports ([#716](https://github.com/rknightion/grafana-cloud-org-insights/issues/716)) ([184ba76](https://github.com/rknightion/grafana-cloud-org-insights/commit/184ba768756c29419612758af719875ee9a09390))
* **scan:** exclude detail_totals from T3 carry-forward for departed stacks ([#726](https://github.com/rknightion/grafana-cloud-org-insights/issues/726)) ([77462e0](https://github.com/rknightion/grafana-cloud-org-insights/commit/77462e02da1a5473e5d6a9f03c5b9b6249d1b1df))
* **scan:** share one successful credential read and support offline validation ([#681](https://github.com/rknightion/grafana-cloud-org-insights/issues/681)) ([11bddc8](https://github.com/rknightion/grafana-cloud-org-insights/commit/11bddc8727a66fd9b6412eddae6a99c0a5d363c3))
* show view provenance once on a dedicated dashboard tab ([#698](https://github.com/rknightion/grafana-cloud-org-insights/issues/698)) ([cf05a66](https://github.com/rknightion/grafana-cloud-org-insights/commit/cf05a66ee69f44babd1c2122ec778511d649fd22))


### Performance

* batch history checks without narrowing revision coverage ([#693](https://github.com/rknightion/grafana-cloud-org-insights/issues/693)) ([2285c10](https://github.com/rknightion/grafana-cloud-org-insights/commit/2285c1041aa44635c62b7189723aabfe4fba8f1d))
* bound per-stack reads and share inventory scheduling ([#690](https://github.com/rknightion/grafana-cloud-org-insights/issues/690)) ([af20092](https://github.com/rknightion/grafana-cloud-org-insights/commit/af20092de5f96bc335b1f2015d3d47cafe2513d7))
* index dashboard coverage and reuse datasource query results ([#692](https://github.com/rknightion/grafana-cloud-org-insights/issues/692)) ([94d9820](https://github.com/rknightion/grafana-cloud-org-insights/commit/94d9820eb98f5c1423e8a418387ca0c8e3013596))
* reuse label probe connections per backend ([#707](https://github.com/rknightion/grafana-cloud-org-insights/issues/707)) ([ab5ba78](https://github.com/rknightion/grafana-cloud-org-insights/commit/ab5ba78a9328ac05db5ea0f38ba7689bcdbb2547))


### Refactoring

* share the collector gate and dispatch path ([#704](https://github.com/rknightion/grafana-cloud-org-insights/issues/704)) ([0816ca8](https://github.com/rknightion/grafana-cloud-org-insights/commit/0816ca89d5aa4d3af15f623762d5832f4b34f9ae))


### Build and CI

* install missing local hooks and add fast offline checks ([#710](https://github.com/rknightion/grafana-cloud-org-insights/issues/710)) ([bb7a9a0](https://github.com/rknightion/grafana-cloud-org-insights/commit/bb7a9a08bde13e9f0c54df2bb90d9901e4b05d26))
* publish edge after successful main CI for image changes ([#678](https://github.com/rknightion/grafana-cloud-org-insights/issues/678)) ([a20c6f9](https://github.com/rknightion/grafana-cloud-org-insights/commit/a20c6f99a94c66421eda59e7d1e481e860224f02))
* remove expired image scan waivers ([#701](https://github.com/rknightion/grafana-cloud-org-insights/issues/701)) ([0e630ec](https://github.com/rknightion/grafana-cloud-org-insights/commit/0e630ece15c0746168985a096c51d94cb9c4d187))
* require checks for image inputs and pull request dependencies ([#695](https://github.com/rknightion/grafana-cloud-org-insights/issues/695)) ([e623626](https://github.com/rknightion/grafana-cloud-org-insights/commit/e623626562acfec9985e0605aeebdaa18ab14c56))


### Documentation

* explain the optional cost dashboard treemap plugin ([#706](https://github.com/rknightion/grafana-cloud-org-insights/issues/706)) ([c11f9e8](https://github.com/rknightion/grafana-cloud-org-insights/commit/c11f9e812d2838a9fdd434bf7cbdd659c2dd8cb5))
* refresh documentation for changes since 21f9c6d91d34 ([#713](https://github.com/rknightion/grafana-cloud-org-insights/issues/713)) ([b6a8447](https://github.com/rknightion/grafana-cloud-org-insights/commit/b6a8447bd4579c2f70c630a6e232255843ed30ad))
* refresh documentation for changes since 405c1fcb71e1 ([#705](https://github.com/rknightion/grafana-cloud-org-insights/issues/705)) ([21f9c6d](https://github.com/rknightion/grafana-cloud-org-insights/commit/21f9c6d91d34a13e62105a2f494f451e56431599))
* refresh documentation for changes since b6a8447bd457 ([#727](https://github.com/rknightion/grafana-cloud-org-insights/issues/727)) ([2ae1909](https://github.com/rknightion/grafana-cloud-org-insights/commit/2ae190955a725e2306cbe2064819a7bdb4a80088))
* refresh documentation for changes since v0.17.2 ([#689](https://github.com/rknightion/grafana-cloud-org-insights/issues/689)) ([405c1fc](https://github.com/rknightion/grafana-cloud-org-insights/commit/405c1fcb71e165a43c95ee3898f14f0a17b0fc51))


### Miscellaneous

* **deps:** update cgr.dev/chainguard/python docker digest to 7a4e243 ([#671](https://github.com/rknightion/grafana-cloud-org-insights/issues/671)) ([9620778](https://github.com/rknightion/grafana-cloud-org-insights/commit/96207787e03a236b7b8e7ce6eafbdc107d364cf1))
* **deps:** update rknightion/.github action to v1.64.3 ([#666](https://github.com/rknightion/grafana-cloud-org-insights/issues/666)) ([d5ca303](https://github.com/rknightion/grafana-cloud-org-insights/commit/d5ca303a47a44d08ed59797a4089f387a0f560e1))
* **deps:** update rknightion/.github action to v1.64.4 ([#667](https://github.com/rknightion/grafana-cloud-org-insights/issues/667)) ([8cbff91](https://github.com/rknightion/grafana-cloud-org-insights/commit/8cbff919dba810de0ec45f0a9a5d060e2b9e61ca))
* **deps:** update rknightion/.github action to v1.65.0 ([#668](https://github.com/rknightion/grafana-cloud-org-insights/issues/668)) ([026e970](https://github.com/rknightion/grafana-cloud-org-insights/commit/026e97040d02f45bd33613ef4022b1086ca67c45))
* **deps:** update rknightion/.github action to v1.65.1 ([#670](https://github.com/rknightion/grafana-cloud-org-insights/issues/670)) ([ab119db](https://github.com/rknightion/grafana-cloud-org-insights/commit/ab119dba631b710b04932a24ccb86f04af2d8eed))
* **deps:** update rknightion/.github action to v1.65.3 ([#688](https://github.com/rknightion/grafana-cloud-org-insights/issues/688)) ([d528f16](https://github.com/rknightion/grafana-cloud-org-insights/commit/d528f1680518cc29f0f27d3fe61477775ea38b9c))
* **deps:** update rknightion/.github action to v1.67.1 ([#709](https://github.com/rknightion/grafana-cloud-org-insights/issues/709)) ([4b55ea3](https://github.com/rknightion/grafana-cloud-org-insights/commit/4b55ea3e50237db131bbabbb0c740f011e5da4bb))
* **deps:** update rknightion/.github action to v1.68.0 ([#718](https://github.com/rknightion/grafana-cloud-org-insights/issues/718)) ([288a4b3](https://github.com/rknightion/grafana-cloud-org-insights/commit/288a4b3efa634ddadb7fe482159751d81e82d02c))
* **deps:** update rknightion/.github action to v1.68.1 ([#724](https://github.com/rknightion/grafana-cloud-org-insights/issues/724)) ([1a629eb](https://github.com/rknightion/grafana-cloud-org-insights/commit/1a629eb7e2e6d5942537008a0e78f3c46d7449bd))
* **vended:** sync from rknightion/.github main ([#700](https://github.com/rknightion/grafana-cloud-org-insights/issues/700)) ([920c0f2](https://github.com/rknightion/grafana-cloud-org-insights/commit/920c0f2d0312de6ab9e0896eab4359bc837ef3cf))

## [0.17.2](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.17.1...v0.17.2) (2026-12-23)


### Bug Fixes

* **deps:** update dependency boto3 to v1.45.6 ([#627](https://github.com/rknightion/grafana-cloud-org-insights/issues/627)) ([38f35f2](https://github.com/rknightion/grafana-cloud-org-insights/commit/38f35f2407a20ce726579b12c4e4b5ea82072dc0))


### Build and CI

* check the docs and give every page a kind and a reader ([#656](https://github.com/rknightion/grafana-cloud-org-insights/issues/656)) ([62f3788](https://github.com/rknightion/grafana-cloud-org-insights/commit/62f3788e56f3cb3afc96c6041f0040f20de61dd0))


### Documentation

* name the service account, plugin drift and public dashboard views as they are published ([#661](https://github.com/rknightion/grafana-cloud-org-insights/issues/661)) ([44bd86e](https://github.com/rknightion/grafana-cloud-org-insights/commit/44bd86e158bdd5ba472b95bc2bae987c21d1a1cd))


### Miscellaneous

* **deps:** update cgr.dev/chainguard/python docker digest to e4f5806 ([#653](https://github.com/rknightion/grafana-cloud-org-insights/issues/653)) ([ebf8fb5](https://github.com/rknightion/grafana-cloud-org-insights/commit/ebf8fb574e9cf8d590bb1c17c00bdd38591f8fee))
* **deps:** update rknightion/.github action to v1.54.0 ([#624](https://github.com/rknightion/grafana-cloud-org-insights/issues/624)) ([c4a5142](https://github.com/rknightion/grafana-cloud-org-insights/commit/c4a51429ce3c5edb481d7f298ac3aac3757decc2))
* **deps:** update rknightion/.github action to v1.54.1 ([#639](https://github.com/rknightion/grafana-cloud-org-insights/issues/639)) ([7375465](https://github.com/rknightion/grafana-cloud-org-insights/commit/73754652c9347e754e224be197e8f5e4e93681f3))
* **deps:** update rknightion/.github action to v1.54.2 ([#640](https://github.com/rknightion/grafana-cloud-org-insights/issues/640)) ([b835da2](https://github.com/rknightion/grafana-cloud-org-insights/commit/b835da265bfe7166978b4cde5a6109a5231a4526))
* **deps:** update rknightion/.github action to v1.56.0 ([#644](https://github.com/rknightion/grafana-cloud-org-insights/issues/644)) ([e12f3bd](https://github.com/rknightion/grafana-cloud-org-insights/commit/e12f3bdb9720edaeb2dbb1e356d21cd802b83997))
* **deps:** update rknightion/.github action to v1.58.0 ([#649](https://github.com/rknightion/grafana-cloud-org-insights/issues/649)) ([b6ee1f0](https://github.com/rknightion/grafana-cloud-org-insights/commit/b6ee1f0557f9847629e4c095417574aca3f672e6))
* **deps:** update rknightion/.github action to v1.60.0 ([#650](https://github.com/rknightion/grafana-cloud-org-insights/issues/650)) ([c5e7b81](https://github.com/rknightion/grafana-cloud-org-insights/commit/c5e7b816947aea970f0b6238db5c134d0238a361))
* **deps:** update rknightion/.github action to v1.61.0 ([#652](https://github.com/rknightion/grafana-cloud-org-insights/issues/652)) ([e396c6f](https://github.com/rknightion/grafana-cloud-org-insights/commit/e396c6f3ef0a8cf8d14d3c93c1b41a1671ddb77b))
* **deps:** update rknightion/.github action to v1.63.0 ([#654](https://github.com/rknightion/grafana-cloud-org-insights/issues/654)) ([117267e](https://github.com/rknightion/grafana-cloud-org-insights/commit/117267e2e12df71fb327c778b805d3a88eac31a6))
* **deps:** update rknightion/.github action to v1.64.0 ([#657](https://github.com/rknightion/grafana-cloud-org-insights/issues/657)) ([e839cff](https://github.com/rknightion/grafana-cloud-org-insights/commit/e839cff0a842678bb22a204e53488e4bc8e8a9e7))
* **vended:** sync from rknightion/.github main ([#625](https://github.com/rknightion/grafana-cloud-org-insights/issues/625)) ([3177c03](https://github.com/rknightion/grafana-cloud-org-insights/commit/3177c037d45f0e770dbefdac547b35e48f57bb89))
* **vended:** sync from rknightion/.github main ([#643](https://github.com/rknightion/grafana-cloud-org-insights/issues/643)) ([a0e2c40](https://github.com/rknightion/grafana-cloud-org-insights/commit/a0e2c4016dd5bc3a3851a6cc06f7c1808f7e8261))
* **vended:** sync from rknightion/.github main ([#645](https://github.com/rknightion/grafana-cloud-org-insights/issues/645)) ([75eda57](https://github.com/rknightion/grafana-cloud-org-insights/commit/75eda570d8ad44a04e4afa199a9bbb7e3cbb17c9))
* **vended:** sync from rknightion/.github main ([#647](https://github.com/rknightion/grafana-cloud-org-insights/issues/647)) ([3d96f36](https://github.com/rknightion/grafana-cloud-org-insights/commit/3d96f3679f5c0fb03d99c8f1214f79ffc58148a5))
* **vended:** sync from rknightion/.github main ([#648](https://github.com/rknightion/grafana-cloud-org-insights/issues/648)) ([1e7950d](https://github.com/rknightion/grafana-cloud-org-insights/commit/1e7950d05c70213f1b883c7983b7aa835b13083a))
* **vended:** sync from rknightion/.github main ([#651](https://github.com/rknightion/grafana-cloud-org-insights/issues/651)) ([4d5e69b](https://github.com/rknightion/grafana-cloud-org-insights/commit/4d5e69b40ac1e57c6d253edf547b83d707b9e0f4))
* **vended:** sync from rknightion/.github main ([#655](https://github.com/rknightion/grafana-cloud-org-insights/issues/655)) ([6f7bc77](https://github.com/rknightion/grafana-cloud-org-insights/commit/6f7bc770c20489de2592d25518e1578349e8e00b))

## [0.17.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.17.0...v0.17.1) (2026-12-21)


### Bug Fixes

* **deps:** update boto to v1.44.19 ([#503](https://github.com/rknightion/grafana-cloud-org-insights/issues/503)) ([54d1445](https://github.com/rknightion/grafana-cloud-org-insights/commit/54d14456c754bd748a6567e22d1aaec471d677e6))
* **deps:** update dependency boto3 to v1.44.20 ([#522](https://github.com/rknightion/grafana-cloud-org-insights/issues/522)) ([1058596](https://github.com/rknightion/grafana-cloud-org-insights/commit/105859635f12433f0f66f5423d471769d1d56fca))
* **deps:** update dependency boto3 to v1.44.21 ([#528](https://github.com/rknightion/grafana-cloud-org-insights/issues/528)) ([203bc74](https://github.com/rknightion/grafana-cloud-org-insights/commit/203bc74af7ab052854550a93c0f238f1b38ef40f))
* **deps:** update dependency boto3 to v1.44.22 ([#537](https://github.com/rknightion/grafana-cloud-org-insights/issues/537)) ([dd9a530](https://github.com/rknightion/grafana-cloud-org-insights/commit/dd9a53092f577b137ff430abbb06ee9f733162af))
* **deps:** update dependency boto3 to v1.44.23 ([#547](https://github.com/rknightion/grafana-cloud-org-insights/issues/547)) ([643ec11](https://github.com/rknightion/grafana-cloud-org-insights/commit/643ec11495735ccc942c1505dc4b37c0223cfe66))
* **deps:** update dependency boto3 to v1.45.0 ([#568](https://github.com/rknightion/grafana-cloud-org-insights/issues/568)) ([423ee11](https://github.com/rknightion/grafana-cloud-org-insights/commit/423ee110a38eb1ca63e44fb243d8f3fa16760002))
* **deps:** update dependency boto3 to v1.45.1 ([#582](https://github.com/rknightion/grafana-cloud-org-insights/issues/582)) ([be453d9](https://github.com/rknightion/grafana-cloud-org-insights/commit/be453d90caec8f099b54bbf475087ce0a840928a))
* **deps:** update dependency boto3 to v1.45.2 ([#587](https://github.com/rknightion/grafana-cloud-org-insights/issues/587)) ([00619aa](https://github.com/rknightion/grafana-cloud-org-insights/commit/00619aac67b2ded37432a75098ae85d4060a13ef))
* **deps:** update dependency boto3 to v1.45.3 ([#597](https://github.com/rknightion/grafana-cloud-org-insights/issues/597)) ([f8a3ba4](https://github.com/rknightion/grafana-cloud-org-insights/commit/f8a3ba4fc29de3182d14569fa6791c0fe886b777))
* **deps:** update dependency boto3 to v1.45.5 ([#603](https://github.com/rknightion/grafana-cloud-org-insights/issues/603)) ([818259b](https://github.com/rknightion/grafana-cloud-org-insights/commit/818259b59f2e55503a39eb5eb149abb342a8a372))
* **deps:** update dependency ty to v1.3.0 ([#521](https://github.com/rknightion/grafana-cloud-org-insights/issues/521)) ([93d9bb1](https://github.com/rknightion/grafana-cloud-org-insights/commit/93d9bb171136b318ed4cb9d53f3fecd611c2dbe9))
* **http:** keep authenticated requests on their HTTPS origin ([#623](https://github.com/rknightion/grafana-cloud-org-insights/issues/623)) ([98f5ae5](https://github.com/rknightion/grafana-cloud-org-insights/commit/98f5ae59c1f9387d2f2be8b571480c244afcbd73))


### Build and CI

* drop ready_for_review workflow trigger ([#496](https://github.com/rknightion/grafana-cloud-org-insights/issues/496)) ([1d1ad08](https://github.com/rknightion/grafana-cloud-org-insights/commit/1d1ad082a191a759f79cf93a5ca14f4f71a01349))


### Documentation

* add the Task interface heading to AGENTS.md ([#539](https://github.com/rknightion/grafana-cloud-org-insights/issues/539)) ([ad99a14](https://github.com/rknightion/grafana-cloud-org-insights/commit/ad99a14a1c5a113f5b3b98d715e1ff15173e7a15))
* keep project-specific checks and remove repeated instructions ([#573](https://github.com/rknightion/grafana-cloud-org-insights/issues/573)) ([2d1fa30](https://github.com/rknightion/grafana-cloud-org-insights/commit/2d1fa301cc4c82d05cb34fd33046e0e5e70078c8))
* optimise README and visuals for GitHub discoverability ([#608](https://github.com/rknightion/grafana-cloud-org-insights/issues/608)) ([9b0f753](https://github.com/rknightion/grafana-cloud-org-insights/commit/9b0f753e6c901dc3493ce32650f9f8d37d40e03c))


### Miscellaneous

* **deps:** update cgr.dev/chainguard/python docker digest to 132d5a4 ([#520](https://github.com/rknightion/grafana-cloud-org-insights/issues/520)) ([84eb371](https://github.com/rknightion/grafana-cloud-org-insights/commit/84eb371ea72af8fa1163d901022f7022393bf3db))
* **deps:** update cgr.dev/chainguard/python docker digest to 13cbd50 ([#593](https://github.com/rknightion/grafana-cloud-org-insights/issues/593)) ([11d18f9](https://github.com/rknightion/grafana-cloud-org-insights/commit/11d18f9277efa2c6f71bcaf7aa232be6fd2d2901))
* **deps:** update cgr.dev/chainguard/python docker digest to 1b04591 ([#548](https://github.com/rknightion/grafana-cloud-org-insights/issues/548)) ([515b6f8](https://github.com/rknightion/grafana-cloud-org-insights/commit/515b6f8ad24ec0d628aa91d5c6162d4abff5fe13))
* **deps:** update cgr.dev/chainguard/python docker digest to 1dca187 ([#604](https://github.com/rknightion/grafana-cloud-org-insights/issues/604)) ([ef0a6d9](https://github.com/rknightion/grafana-cloud-org-insights/commit/ef0a6d96ed6ace0bce427bf5d693420c141c8b35))
* **deps:** update cgr.dev/chainguard/python docker digest to 239da26 ([#596](https://github.com/rknightion/grafana-cloud-org-insights/issues/596)) ([57fe0c1](https://github.com/rknightion/grafana-cloud-org-insights/commit/57fe0c1bf0fd93d10b16f52d5004eb84a3115e77))
* **deps:** update cgr.dev/chainguard/python docker digest to 79e8f77 ([#529](https://github.com/rknightion/grafana-cloud-org-insights/issues/529)) ([3bd029a](https://github.com/rknightion/grafana-cloud-org-insights/commit/3bd029a666a4a8088a9ef4343c4e51dbfa3e9692))
* **deps:** update cgr.dev/chainguard/python docker digest to 7eb1dd3 ([#612](https://github.com/rknightion/grafana-cloud-org-insights/issues/612)) ([45746bd](https://github.com/rknightion/grafana-cloud-org-insights/commit/45746bdee4ba84e2b92fd670105fd05af28e2390))
* **deps:** update cgr.dev/chainguard/python docker digest to 9e1ced6 ([#500](https://github.com/rknightion/grafana-cloud-org-insights/issues/500)) ([bf8f6c2](https://github.com/rknightion/grafana-cloud-org-insights/commit/bf8f6c232299c01f4f8b6063f37835339b8ddcef))
* **deps:** update cgr.dev/chainguard/python docker digest to a60f60d ([#502](https://github.com/rknightion/grafana-cloud-org-insights/issues/502)) ([eb580bd](https://github.com/rknightion/grafana-cloud-org-insights/commit/eb580bd8d7608f3c0840339413b23b784f3028aa))
* **deps:** update cgr.dev/chainguard/python docker digest to b91f343 ([#564](https://github.com/rknightion/grafana-cloud-org-insights/issues/564)) ([c51210e](https://github.com/rknightion/grafana-cloud-org-insights/commit/c51210e28b29cb08167df4a19734496d1e669995))
* **deps:** update cgr.dev/chainguard/python docker digest to c6da663 ([#494](https://github.com/rknightion/grafana-cloud-org-insights/issues/494)) ([e6a9cbc](https://github.com/rknightion/grafana-cloud-org-insights/commit/e6a9cbc220b068d04b1fad916ede12b7de60c2f8))
* **deps:** update cgr.dev/chainguard/python docker digest to d490e5f ([#622](https://github.com/rknightion/grafana-cloud-org-insights/issues/622)) ([efe3b35](https://github.com/rknightion/grafana-cloud-org-insights/commit/efe3b3586c3fb09e9ab1b40b454bc8a79270b4ed))
* **deps:** update cgr.dev/chainguard/python docker digest to d6c3224 ([#561](https://github.com/rknightion/grafana-cloud-org-insights/issues/561)) ([d903296](https://github.com/rknightion/grafana-cloud-org-insights/commit/d903296770ae661af09bf430efcc73d05f28739d))
* **deps:** update cgr.dev/chainguard/python docker digest to d8ff1d4 ([#543](https://github.com/rknightion/grafana-cloud-org-insights/issues/543)) ([2b53bb0](https://github.com/rknightion/grafana-cloud-org-insights/commit/2b53bb0ea1779308c595d0c3bf934deef7320048))
* **deps:** update cgr.dev/chainguard/python docker digest to dbf4eef ([#514](https://github.com/rknightion/grafana-cloud-org-insights/issues/514)) ([0f81850](https://github.com/rknightion/grafana-cloud-org-insights/commit/0f8185049ced722cdfbc7b35338e090415d6fbd8))
* **deps:** update cgr.dev/chainguard/python docker digest to e236d0b ([#583](https://github.com/rknightion/grafana-cloud-org-insights/issues/583)) ([eec179c](https://github.com/rknightion/grafana-cloud-org-insights/commit/eec179ca5af037af3112bbf448009475b6b0efb8))
* **deps:** update cgr.dev/chainguard/python docker digest to e2b394f ([#563](https://github.com/rknightion/grafana-cloud-org-insights/issues/563)) ([4472ab7](https://github.com/rknightion/grafana-cloud-org-insights/commit/4472ab7f3683a7d18010569fddba24694fa5202a))
* **deps:** update cgr.dev/chainguard/python docker digest to ea8da0e ([#551](https://github.com/rknightion/grafana-cloud-org-insights/issues/551)) ([dd3cecc](https://github.com/rknightion/grafana-cloud-org-insights/commit/dd3cecc09f0bdd434bb8ac5257c4d3813e677e81))
* **deps:** update cgr.dev/chainguard/python docker digest to f683db2 ([#562](https://github.com/rknightion/grafana-cloud-org-insights/issues/562)) ([e3b07c9](https://github.com/rknightion/grafana-cloud-org-insights/commit/e3b07c93ca8270284a7672d3ccfcb446147c1937))
* **deps:** update cgr.dev/chainguard/python docker digest to f6d8571 ([#538](https://github.com/rknightion/grafana-cloud-org-insights/issues/538)) ([cee9009](https://github.com/rknightion/grafana-cloud-org-insights/commit/cee90099d9641c8c85dbaaaced1585f3810449e6))
* **deps:** update dependency ast-grep-cli to v0.51.4 ([#560](https://github.com/rknightion/grafana-cloud-org-insights/issues/560)) ([7460b85](https://github.com/rknightion/grafana-cloud-org-insights/commit/7460b85146b1a173d74e2e30307a1e03716789f2))
* **deps:** update dependency just to v1.60.0 ([#607](https://github.com/rknightion/grafana-cloud-org-insights/issues/607)) ([4cb782e](https://github.com/rknightion/grafana-cloud-org-insights/commit/4cb782e07c3d610f16581fa2d401e201d1c3fdb8))
* **deps:** update dependency ruff to v0.17.7 ([#544](https://github.com/rknightion/grafana-cloud-org-insights/issues/544)) ([869bc2c](https://github.com/rknightion/grafana-cloud-org-insights/commit/869bc2c59ecb3d321deb9dee6f034b07ebce38f3))
* **deps:** update dependency ruff to v0.17.8 ([#592](https://github.com/rknightion/grafana-cloud-org-insights/issues/592)) ([8b6f58b](https://github.com/rknightion/grafana-cloud-org-insights/commit/8b6f58b72020252e5822f4c53fd55694143c0a79))
* **deps:** update dependency ty to v1.2.0 ([#504](https://github.com/rknightion/grafana-cloud-org-insights/issues/504)) ([d4eb69e](https://github.com/rknightion/grafana-cloud-org-insights/commit/d4eb69e00528cb14609c199832420481cfd58c49))
* **deps:** update dependency ty to v1.4.0 ([#517](https://github.com/rknightion/grafana-cloud-org-insights/issues/517)) ([79ec8ca](https://github.com/rknightion/grafana-cloud-org-insights/commit/79ec8ca79c895ada4df3dfa9c2f1b3362cf29079))
* **deps:** update dependency ty to v1.5.0 ([#588](https://github.com/rknightion/grafana-cloud-org-insights/issues/588)) ([293c633](https://github.com/rknightion/grafana-cloud-org-insights/commit/293c633afadc398b347d5c53af2f0aadadfcee54))
* **deps:** update ghcr.io/astral-sh/uv docker tag to v0.13.13 ([#497](https://github.com/rknightion/grafana-cloud-org-insights/issues/497)) ([a611867](https://github.com/rknightion/grafana-cloud-org-insights/commit/a611867ce5b8bde926a755063e7a3eccb6b4e447))
* **deps:** update ghcr.io/astral-sh/uv docker tag to v0.13.14 ([#542](https://github.com/rknightion/grafana-cloud-org-insights/issues/542)) ([35926bf](https://github.com/rknightion/grafana-cloud-org-insights/commit/35926bf45a4d607ceb2c7ddfb94b9e32be159f06))
* **deps:** update ghcr.io/astral-sh/uv docker tag to v0.13.15 ([#553](https://github.com/rknightion/grafana-cloud-org-insights/issues/553)) ([13a7333](https://github.com/rknightion/grafana-cloud-org-insights/commit/13a73334236103421f24a2a6f5087b5696e09109))
* **deps:** update ghcr.io/astral-sh/uv docker tag to v0.13.16 ([#576](https://github.com/rknightion/grafana-cloud-org-insights/issues/576)) ([f285d82](https://github.com/rknightion/grafana-cloud-org-insights/commit/f285d82611d79a0180477efa1fc826bca7c1dc55))
* **deps:** update ghcr.io/astral-sh/uv docker tag to v0.13.17 ([#585](https://github.com/rknightion/grafana-cloud-org-insights/issues/585)) ([6f282f1](https://github.com/rknightion/grafana-cloud-org-insights/commit/6f282f151585c299f1a22dde374b22214d78e816))
* **deps:** update ghcr.io/astral-sh/uv docker tag to v0.14.0 ([#594](https://github.com/rknightion/grafana-cloud-org-insights/issues/594)) ([dc17bdb](https://github.com/rknightion/grafana-cloud-org-insights/commit/dc17bdb43a0d40be818e23518d14a393c410592b))
* **deps:** update googleapis/release-please-action action to v5.0.1 ([#526](https://github.com/rknightion/grafana-cloud-org-insights/issues/526)) ([7433f40](https://github.com/rknightion/grafana-cloud-org-insights/commit/7433f4018a47ab6184e46fb3712b1f6b55634044))
* **deps:** update googleapis/release-please-action action to v5.0.2 ([#536](https://github.com/rknightion/grafana-cloud-org-insights/issues/536)) ([878c620](https://github.com/rknightion/grafana-cloud-org-insights/commit/878c6207c13e60b175cabf61e266881ab40d284f))
* **deps:** update googleapis/release-please-action action to v5.0.3 ([#565](https://github.com/rknightion/grafana-cloud-org-insights/issues/565)) ([5bc4769](https://github.com/rknightion/grafana-cloud-org-insights/commit/5bc47698d8250f8406fce8e14394eaab6ce76873))
* **deps:** update googleapis/release-please-action action to v5.0.4 ([#598](https://github.com/rknightion/grafana-cloud-org-insights/issues/598)) ([96d4336](https://github.com/rknightion/grafana-cloud-org-insights/commit/96d43369823a5def8d22105b82f454e295986779))
* **deps:** update rknightion/.github action to v1.42.4 ([#498](https://github.com/rknightion/grafana-cloud-org-insights/issues/498)) ([d324024](https://github.com/rknightion/grafana-cloud-org-insights/commit/d3240242f1c4c2cbdb09b40ac26f9794831f11f3))
* **deps:** update rknightion/.github action to v1.42.4 ([#499](https://github.com/rknightion/grafana-cloud-org-insights/issues/499)) ([fd2c7d5](https://github.com/rknightion/grafana-cloud-org-insights/commit/fd2c7d5d53116079d7e7f4aa51ab4ba9a65dd723))
* **deps:** update rknightion/.github action to v1.42.5 ([#506](https://github.com/rknightion/grafana-cloud-org-insights/issues/506)) ([76f18e9](https://github.com/rknightion/grafana-cloud-org-insights/commit/76f18e99b3613417b99d0d18bfcfa8969ff106a3))
* **deps:** update rknightion/.github action to v1.42.5 ([#507](https://github.com/rknightion/grafana-cloud-org-insights/issues/507)) ([9f3d4ee](https://github.com/rknightion/grafana-cloud-org-insights/commit/9f3d4eec688e72c487e27665001c28e60a9fb332))
* **deps:** update rknightion/.github action to v1.43.0 ([#508](https://github.com/rknightion/grafana-cloud-org-insights/issues/508)) ([187f2a9](https://github.com/rknightion/grafana-cloud-org-insights/commit/187f2a99e67c7d80552233c079bc17bb7b08f527))
* **deps:** update rknightion/.github action to v1.43.0 ([#509](https://github.com/rknightion/grafana-cloud-org-insights/issues/509)) ([27b9a2b](https://github.com/rknightion/grafana-cloud-org-insights/commit/27b9a2bbf3d3bef5b2f89534c5197652e7871d6b))
* **deps:** update rknightion/.github action to v1.44.0 ([#510](https://github.com/rknightion/grafana-cloud-org-insights/issues/510)) ([21b5e9c](https://github.com/rknightion/grafana-cloud-org-insights/commit/21b5e9c155e97e7eb614c73cb9ddd6e1d05d8f3f))
* **deps:** update rknightion/.github action to v1.44.0 ([#511](https://github.com/rknightion/grafana-cloud-org-insights/issues/511)) ([413910b](https://github.com/rknightion/grafana-cloud-org-insights/commit/413910b06953bfce4b14571ea6619a2ceeca37d6))
* **deps:** update rknightion/.github action to v1.45.0 ([#512](https://github.com/rknightion/grafana-cloud-org-insights/issues/512)) ([5356084](https://github.com/rknightion/grafana-cloud-org-insights/commit/53560842f0d19428daea4cbedaabe7a9b3727164))
* **deps:** update rknightion/.github action to v1.45.0 ([#513](https://github.com/rknightion/grafana-cloud-org-insights/issues/513)) ([88ccf2b](https://github.com/rknightion/grafana-cloud-org-insights/commit/88ccf2bb72a3557724df20f74ed0dc49f7f75305))
* **deps:** update rknightion/.github action to v1.45.1 ([#515](https://github.com/rknightion/grafana-cloud-org-insights/issues/515)) ([3b8341a](https://github.com/rknightion/grafana-cloud-org-insights/commit/3b8341a49e49be7d331bf41bea724e5f79aeaaf3))
* **deps:** update rknightion/.github action to v1.45.1 ([#516](https://github.com/rknightion/grafana-cloud-org-insights/issues/516)) ([5b371f8](https://github.com/rknightion/grafana-cloud-org-insights/commit/5b371f896e8e4c9327b8916c9569d4eeb2ae8426))
* **deps:** update rknightion/.github action to v1.45.2 ([#518](https://github.com/rknightion/grafana-cloud-org-insights/issues/518)) ([1650964](https://github.com/rknightion/grafana-cloud-org-insights/commit/16509641bc4992bb6e87e02505b6e48c8abb52f0))
* **deps:** update rknightion/.github action to v1.45.2 ([#519](https://github.com/rknightion/grafana-cloud-org-insights/issues/519)) ([c0b8427](https://github.com/rknightion/grafana-cloud-org-insights/commit/c0b842765dcf7b2189a57d9b1077e9a813c9c554))
* **deps:** update rknightion/.github action to v1.47.0 ([#524](https://github.com/rknightion/grafana-cloud-org-insights/issues/524)) ([d80ef10](https://github.com/rknightion/grafana-cloud-org-insights/commit/d80ef10db9f3479dc0f60346a8b4615c87c70946))
* **deps:** update rknightion/.github action to v1.47.0 ([#525](https://github.com/rknightion/grafana-cloud-org-insights/issues/525)) ([9dbbbda](https://github.com/rknightion/grafana-cloud-org-insights/commit/9dbbbda8bae10c6e619620db3a2c5dc867e0e1f3))
* **deps:** update rknightion/.github action to v1.47.1 ([#531](https://github.com/rknightion/grafana-cloud-org-insights/issues/531)) ([51c152f](https://github.com/rknightion/grafana-cloud-org-insights/commit/51c152f17a6fb201ce779b13f5999974be61ca71))
* **deps:** update rknightion/.github action to v1.47.1 ([#532](https://github.com/rknightion/grafana-cloud-org-insights/issues/532)) ([baf81e3](https://github.com/rknightion/grafana-cloud-org-insights/commit/baf81e38944a1a59517e5cdc9b38b3436c738b32))
* **deps:** update rknightion/.github action to v1.48.0 ([#534](https://github.com/rknightion/grafana-cloud-org-insights/issues/534)) ([477920c](https://github.com/rknightion/grafana-cloud-org-insights/commit/477920ca511ab89907011b20e84f20a379493d51))
* **deps:** update rknightion/.github action to v1.48.0 ([#535](https://github.com/rknightion/grafana-cloud-org-insights/issues/535)) ([a100fb0](https://github.com/rknightion/grafana-cloud-org-insights/commit/a100fb0c1e6f36a920e453620d846e30d18b9f7b))
* **deps:** update rknightion/.github action to v1.48.1 ([#540](https://github.com/rknightion/grafana-cloud-org-insights/issues/540)) ([736c82f](https://github.com/rknightion/grafana-cloud-org-insights/commit/736c82f3c82fc6813b81c2df45faf33045483c05))
* **deps:** update rknightion/.github action to v1.48.1 ([#541](https://github.com/rknightion/grafana-cloud-org-insights/issues/541)) ([a50be45](https://github.com/rknightion/grafana-cloud-org-insights/commit/a50be45f289a963d37839fc10ef7fb43c9ea69e3))
* **deps:** update rknightion/.github action to v1.48.2 ([#545](https://github.com/rknightion/grafana-cloud-org-insights/issues/545)) ([cc0def9](https://github.com/rknightion/grafana-cloud-org-insights/commit/cc0def9e454a835b27499673de7c65cae9941afc))
* **deps:** update rknightion/.github action to v1.48.2 ([#546](https://github.com/rknightion/grafana-cloud-org-insights/issues/546)) ([0332b18](https://github.com/rknightion/grafana-cloud-org-insights/commit/0332b18fbe0afec626643fdbe03f115d4f543d68))
* **deps:** update rknightion/.github action to v1.48.3 ([#549](https://github.com/rknightion/grafana-cloud-org-insights/issues/549)) ([1a8aa98](https://github.com/rknightion/grafana-cloud-org-insights/commit/1a8aa980214a33d0747bec62e1f31735095ff346))
* **deps:** update rknightion/.github action to v1.48.3 ([#550](https://github.com/rknightion/grafana-cloud-org-insights/issues/550)) ([2b5f7f0](https://github.com/rknightion/grafana-cloud-org-insights/commit/2b5f7f01461aee4a8ce39691b8d884c6f7eb948f))
* **deps:** update rknightion/.github action to v1.49.0 ([#554](https://github.com/rknightion/grafana-cloud-org-insights/issues/554)) ([9a5c9bd](https://github.com/rknightion/grafana-cloud-org-insights/commit/9a5c9bdd9c6a3ef5d788599873acae0d20c4af08))
* **deps:** update rknightion/.github action to v1.49.0 ([#555](https://github.com/rknightion/grafana-cloud-org-insights/issues/555)) ([0f8cb07](https://github.com/rknightion/grafana-cloud-org-insights/commit/0f8cb077f5dfbb7da713a181d7b04b10f8f9665e))
* **deps:** update rknightion/.github action to v1.49.1 ([#556](https://github.com/rknightion/grafana-cloud-org-insights/issues/556)) ([7b67636](https://github.com/rknightion/grafana-cloud-org-insights/commit/7b676360c1d964fbd1ae2571dc36423cb70ff1c7))
* **deps:** update rknightion/.github action to v1.49.1 ([#557](https://github.com/rknightion/grafana-cloud-org-insights/issues/557)) ([20a67a8](https://github.com/rknightion/grafana-cloud-org-insights/commit/20a67a81a3d80cf50ff9a8bdd564ae58f27afb46))
* **deps:** update rknightion/.github action to v1.50.0 ([#558](https://github.com/rknightion/grafana-cloud-org-insights/issues/558)) ([270045d](https://github.com/rknightion/grafana-cloud-org-insights/commit/270045dcf379656c6ced3506954941c70bf2b5ed))
* **deps:** update rknightion/.github action to v1.50.0 ([#559](https://github.com/rknightion/grafana-cloud-org-insights/issues/559)) ([bdc11b2](https://github.com/rknightion/grafana-cloud-org-insights/commit/bdc11b2a0747a591fe4d992e2690800ae508585a))
* **deps:** update rknightion/.github action to v1.50.1 ([#566](https://github.com/rknightion/grafana-cloud-org-insights/issues/566)) ([1817f9b](https://github.com/rknightion/grafana-cloud-org-insights/commit/1817f9bbc07bf24f3dbe17a87515130b196b56f2))
* **deps:** update rknightion/.github action to v1.50.1 ([#567](https://github.com/rknightion/grafana-cloud-org-insights/issues/567)) ([0fdcedc](https://github.com/rknightion/grafana-cloud-org-insights/commit/0fdcedc9c4e00a037381ba24745a5c8654b0d224))
* **deps:** update rknightion/.github action to v1.50.2 ([#570](https://github.com/rknightion/grafana-cloud-org-insights/issues/570)) ([3a7d6ce](https://github.com/rknightion/grafana-cloud-org-insights/commit/3a7d6ce18a0cbd1092edf08d99d4c6ca3f064287))
* **deps:** update rknightion/.github action to v1.50.2 ([#571](https://github.com/rknightion/grafana-cloud-org-insights/issues/571)) ([22d42fb](https://github.com/rknightion/grafana-cloud-org-insights/commit/22d42fb2f83d5d3e3252b47a39590cb25618dd85))
* **deps:** update rknightion/.github action to v1.50.3 ([#574](https://github.com/rknightion/grafana-cloud-org-insights/issues/574)) ([f43011a](https://github.com/rknightion/grafana-cloud-org-insights/commit/f43011a95b6886dae4bdebdff2a550cad456983c))
* **deps:** update rknightion/.github action to v1.50.3 ([#575](https://github.com/rknightion/grafana-cloud-org-insights/issues/575)) ([4f81346](https://github.com/rknightion/grafana-cloud-org-insights/commit/4f813465d25580346aa38c15623135e71d77857a))
* **deps:** update rknightion/.github action to v1.50.4 ([#579](https://github.com/rknightion/grafana-cloud-org-insights/issues/579)) ([7aa4584](https://github.com/rknightion/grafana-cloud-org-insights/commit/7aa458449fc477be7bf087269c2c587db2e4250c))
* **deps:** update rknightion/.github action to v1.50.4 ([#580](https://github.com/rknightion/grafana-cloud-org-insights/issues/580)) ([fd2ce99](https://github.com/rknightion/grafana-cloud-org-insights/commit/fd2ce99a36387111e92e7c2c0deb1fd34e00fd58))
* **deps:** update rknightion/.github action to v1.50.5 ([#589](https://github.com/rknightion/grafana-cloud-org-insights/issues/589)) ([68107ae](https://github.com/rknightion/grafana-cloud-org-insights/commit/68107ae7126dd581e70cbe0d2d2fbb85b8832b47))
* **deps:** update rknightion/.github action to v1.50.5 ([#590](https://github.com/rknightion/grafana-cloud-org-insights/issues/590)) ([b942205](https://github.com/rknightion/grafana-cloud-org-insights/commit/b94220550a887a4c340fcf672a5500bebe446aac))
* **deps:** update rknightion/.github action to v1.50.6 ([#599](https://github.com/rknightion/grafana-cloud-org-insights/issues/599)) ([90805fa](https://github.com/rknightion/grafana-cloud-org-insights/commit/90805fa16f98a6705594616ed428992479521d1b))
* **deps:** update rknightion/.github action to v1.50.6 ([#600](https://github.com/rknightion/grafana-cloud-org-insights/issues/600)) ([aec999e](https://github.com/rknightion/grafana-cloud-org-insights/commit/aec999ea51a1f5a45eb068cb0720c378febfa420))
* **deps:** update rknightion/.github action to v1.51.0 ([#601](https://github.com/rknightion/grafana-cloud-org-insights/issues/601)) ([8a7253e](https://github.com/rknightion/grafana-cloud-org-insights/commit/8a7253eb242e0207f122b5893521b988a6dd97df))
* **deps:** update rknightion/.github action to v1.51.0 ([#602](https://github.com/rknightion/grafana-cloud-org-insights/issues/602)) ([9d94793](https://github.com/rknightion/grafana-cloud-org-insights/commit/9d947933462dca2e242b1f2b6b016353421a5b61))
* **deps:** update rknightion/.github action to v1.52.0 ([#605](https://github.com/rknightion/grafana-cloud-org-insights/issues/605)) ([7ac8d90](https://github.com/rknightion/grafana-cloud-org-insights/commit/7ac8d9052498e669dc88534e8a83db9178f4bece))
* **deps:** update rknightion/.github action to v1.52.0 ([#606](https://github.com/rknightion/grafana-cloud-org-insights/issues/606)) ([7914ce3](https://github.com/rknightion/grafana-cloud-org-insights/commit/7914ce37f3afb21e501fd88149af5081617297c7))
* **deps:** update rknightion/.github action to v1.52.2 ([#609](https://github.com/rknightion/grafana-cloud-org-insights/issues/609)) ([c082d26](https://github.com/rknightion/grafana-cloud-org-insights/commit/c082d26b03436029a2153e8cc312e9512751faf7))
* **deps:** update rknightion/.github action to v1.52.2 ([#610](https://github.com/rknightion/grafana-cloud-org-insights/issues/610)) ([7ae74f3](https://github.com/rknightion/grafana-cloud-org-insights/commit/7ae74f3dc4eaf05fc65f50fb4c5ab413984e5422))
* **deps:** update rknightion/.github action to v1.52.3 ([#611](https://github.com/rknightion/grafana-cloud-org-insights/issues/611)) ([1e7313e](https://github.com/rknightion/grafana-cloud-org-insights/commit/1e7313e830bba8aed82a8f89ff6f8d46ed9544d1))
* **deps:** update rknightion/.github action to v1.53.0 ([#618](https://github.com/rknightion/grafana-cloud-org-insights/issues/618)) ([6882ce4](https://github.com/rknightion/grafana-cloud-org-insights/commit/6882ce49bf0713bf1f5c32317de5f970c1f71b14))
* **vended:** sync from rknightion/.github main ([#505](https://github.com/rknightion/grafana-cloud-org-insights/issues/505)) ([91814e3](https://github.com/rknightion/grafana-cloud-org-insights/commit/91814e3230b116ceb1034ff837ab0756a51dc969))
* **vended:** sync from rknightion/.github main ([#530](https://github.com/rknightion/grafana-cloud-org-insights/issues/530)) ([f4a050a](https://github.com/rknightion/grafana-cloud-org-insights/commit/f4a050aede5b752b47f8aa661f9fc0d46ccc6b80))
* **vended:** sync from rknightion/.github main ([#533](https://github.com/rknightion/grafana-cloud-org-insights/issues/533)) ([1af46a1](https://github.com/rknightion/grafana-cloud-org-insights/commit/1af46a180de5a0cb9527c9151e27931282ba1fec))
* **vended:** sync from rknightion/.github main ([#552](https://github.com/rknightion/grafana-cloud-org-insights/issues/552)) ([a5bd0f0](https://github.com/rknightion/grafana-cloud-org-insights/commit/a5bd0f0781d7d5e3362cb5d8844c7130bcaeeae6))
* **vended:** sync from rknightion/.github main ([#569](https://github.com/rknightion/grafana-cloud-org-insights/issues/569)) ([ab10261](https://github.com/rknightion/grafana-cloud-org-insights/commit/ab1026118e3a32e2e8e88567a786923c143911df))
* **vended:** sync from rknightion/.github main ([#572](https://github.com/rknightion/grafana-cloud-org-insights/issues/572)) ([98384f8](https://github.com/rknightion/grafana-cloud-org-insights/commit/98384f8cea2a45c04d7e08cb3c092a163917874f))
* **vended:** sync from rknightion/.github main ([#577](https://github.com/rknightion/grafana-cloud-org-insights/issues/577)) ([3429744](https://github.com/rknightion/grafana-cloud-org-insights/commit/3429744bc797521718275cc937dfe8063eda2ef7))
* **vended:** sync from rknightion/.github main ([#578](https://github.com/rknightion/grafana-cloud-org-insights/issues/578)) ([b06464a](https://github.com/rknightion/grafana-cloud-org-insights/commit/b06464a8c4194b13e5e0911677accf7db4480d37))
* **vended:** sync from rknightion/.github main ([#581](https://github.com/rknightion/grafana-cloud-org-insights/issues/581)) ([8c8b369](https://github.com/rknightion/grafana-cloud-org-insights/commit/8c8b3691c472d431d8535c9c197da6efee9e3ee4))
* **vended:** sync from rknightion/.github main ([#584](https://github.com/rknightion/grafana-cloud-org-insights/issues/584)) ([831abe3](https://github.com/rknightion/grafana-cloud-org-insights/commit/831abe3e8ae38f0b4e4aefcadc1536b01c7cc919))
* **vended:** sync from rknightion/.github main ([#586](https://github.com/rknightion/grafana-cloud-org-insights/issues/586)) ([cf5b9b0](https://github.com/rknightion/grafana-cloud-org-insights/commit/cf5b9b02f61ac19072f6cff0076cadae2d43d017))
* **vended:** sync from rknightion/.github main ([#591](https://github.com/rknightion/grafana-cloud-org-insights/issues/591)) ([575ee8d](https://github.com/rknightion/grafana-cloud-org-insights/commit/575ee8ddb786b2c78401470295254b6e1b1096fb))
* **vended:** sync from rknightion/.github main ([#595](https://github.com/rknightion/grafana-cloud-org-insights/issues/595)) ([7c4eb7b](https://github.com/rknightion/grafana-cloud-org-insights/commit/7c4eb7b6252f41936de774116d52fc71784e7040))

## [0.17.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.16.1...v0.17.0) (2026-12-03)


### Features

* **dashboards:** let GCINSIGHT_VIEWS_BASE_URL replace the bucket URL in Infinity queries ([#481](https://github.com/rknightion/grafana-cloud-org-insights/issues/481)) ([d072cfe](https://github.com/rknightion/grafana-cloud-org-insights/commit/d072cfe3185cb8fef064c74acd77df8f277c93c6))


### Bug Fixes

* **emit:** read the carry-forward and diff region from GCINSIGHT_S3_REGION ([#480](https://github.com/rknightion/grafana-cloud-org-insights/issues/480)) ([17f5ab8](https://github.com/rknightion/grafana-cloud-org-insights/commit/17f5ab86cd3c7e866aff248e19f44b51e5e8183d))


### Build and CI

* **python:** lock the runtime installer and operator toolchain ([#490](https://github.com/rknightion/grafana-cloud-org-insights/issues/490)) ([81d3f22](https://github.com/rknightion/grafana-cloud-org-insights/commit/81d3f22cf8a827e5183a72e3004b8ae17795c330))


### Documentation

* link to the published org insights reference files ([#492](https://github.com/rknightion/grafana-cloud-org-insights/issues/492)) ([0030bd4](https://github.com/rknightion/grafana-cloud-org-insights/commit/0030bd417a198aa9f15ed691b4afc99449d528d0))
* use open issues labelled ready as the queue ([#472](https://github.com/rknightion/grafana-cloud-org-insights/issues/472)) ([7666a58](https://github.com/rknightion/grafana-cloud-org-insights/commit/7666a581046ee4319293bd7eeef4e863f4d79248))


### Miscellaneous

* **deps:** update boto to v1.44.17 ([#455](https://github.com/rknightion/grafana-cloud-org-insights/issues/455)) ([b2f8b45](https://github.com/rknightion/grafana-cloud-org-insights/commit/b2f8b458777ddf119bde790d877dd0e1a7780205))
* **deps:** update boto to v1.44.18 ([#471](https://github.com/rknightion/grafana-cloud-org-insights/issues/471)) ([08e090b](https://github.com/rknightion/grafana-cloud-org-insights/commit/08e090b801d3a2eccf0b8ee03c775eb6a150e70f))
* **deps:** update cgr.dev/chainguard/python docker digest to 54479ac ([#467](https://github.com/rknightion/grafana-cloud-org-insights/issues/467)) ([2630798](https://github.com/rknightion/grafana-cloud-org-insights/commit/263079835ae562f713ed6ef92a4b15c0fe52005c))
* **deps:** update cgr.dev/chainguard/python docker digest to 5ead6b6 ([#459](https://github.com/rknightion/grafana-cloud-org-insights/issues/459)) ([68705f4](https://github.com/rknightion/grafana-cloud-org-insights/commit/68705f41b20a78e92f59305a714b5939ae13cc1e))
* **deps:** update cgr.dev/chainguard/python docker digest to ef6eef1 ([#493](https://github.com/rknightion/grafana-cloud-org-insights/issues/493)) ([874a5f7](https://github.com/rknightion/grafana-cloud-org-insights/commit/874a5f79e79b946e4284ea4f84342a9e5aba8540))
* **deps:** update dependency pytest to v9.2.0 ([#477](https://github.com/rknightion/grafana-cloud-org-insights/issues/477)) ([e265ed7](https://github.com/rknightion/grafana-cloud-org-insights/commit/e265ed7ab340b864768abe85003f8fe9a7ec026c))
* **deps:** update dependency ty to v1.1.0 ([#491](https://github.com/rknightion/grafana-cloud-org-insights/issues/491)) ([a9936bf](https://github.com/rknightion/grafana-cloud-org-insights/commit/a9936bf5e517fe16fcde087db65f69f8f0d59895))
* **deps:** update rknightion/.github action to v1.40.1 ([#461](https://github.com/rknightion/grafana-cloud-org-insights/issues/461)) ([66090c4](https://github.com/rknightion/grafana-cloud-org-insights/commit/66090c49849051b74fdf89945e55cfac1f0463a4))
* **deps:** update rknightion/.github action to v1.40.1 ([#462](https://github.com/rknightion/grafana-cloud-org-insights/issues/462)) ([e9b42d4](https://github.com/rknightion/grafana-cloud-org-insights/commit/e9b42d4203425df90b8d195e7d25144a9245ee23))
* **deps:** update rknightion/.github action to v1.41.0 ([#463](https://github.com/rknightion/grafana-cloud-org-insights/issues/463)) ([ed58967](https://github.com/rknightion/grafana-cloud-org-insights/commit/ed58967b1de2d411974e0559a64758eca9e8a7b8))
* **deps:** update rknightion/.github action to v1.41.0 ([#464](https://github.com/rknightion/grafana-cloud-org-insights/issues/464)) ([3aec552](https://github.com/rknightion/grafana-cloud-org-insights/commit/3aec552bedc1b0a66f64df0d1014289a42bdc6ed))
* **deps:** update rknightion/.github action to v1.41.2 ([#469](https://github.com/rknightion/grafana-cloud-org-insights/issues/469)) ([8ea0cc7](https://github.com/rknightion/grafana-cloud-org-insights/commit/8ea0cc701f50941bb1a85cdff302479d4cfd5630))
* **deps:** update rknightion/.github action to v1.41.2 ([#470](https://github.com/rknightion/grafana-cloud-org-insights/issues/470)) ([66c664d](https://github.com/rknightion/grafana-cloud-org-insights/commit/66c664d93711d2e5900eb4d0d9de7d2ecfe20727))
* **deps:** update rknightion/.github action to v1.42.0 ([#473](https://github.com/rknightion/grafana-cloud-org-insights/issues/473)) ([42a7dd2](https://github.com/rknightion/grafana-cloud-org-insights/commit/42a7dd269b45dd29972dc78325deda84104e2556))
* **deps:** update rknightion/.github action to v1.42.0 ([#474](https://github.com/rknightion/grafana-cloud-org-insights/issues/474)) ([f8b5928](https://github.com/rknightion/grafana-cloud-org-insights/commit/f8b5928ba827027d716b7df25298a6e966fd3ae1))
* **deps:** update rknightion/.github action to v1.42.1 ([#486](https://github.com/rknightion/grafana-cloud-org-insights/issues/486)) ([f77a329](https://github.com/rknightion/grafana-cloud-org-insights/commit/f77a3290310e588341b366b2153d2627ae1f171e))
* **deps:** update rknightion/.github action to v1.42.1 ([#487](https://github.com/rknightion/grafana-cloud-org-insights/issues/487)) ([cb2e092](https://github.com/rknightion/grafana-cloud-org-insights/commit/cb2e0929b5bc4dd60a9b3b5df51b32401b06c12b))
* **deps:** update rknightion/.github action to v1.42.2 ([#488](https://github.com/rknightion/grafana-cloud-org-insights/issues/488)) ([93f42bf](https://github.com/rknightion/grafana-cloud-org-insights/commit/93f42bfcd436788dee6ac43003038a995e3f6945))
* **deps:** update rknightion/.github action to v1.42.2 ([#489](https://github.com/rknightion/grafana-cloud-org-insights/issues/489)) ([4ff6f56](https://github.com/rknightion/grafana-cloud-org-insights/commit/4ff6f56d6c08e4ced231b2378273efecee440147))
* **python:** format operator and collector sources ([#476](https://github.com/rknightion/grafana-cloud-org-insights/issues/476)) ([5d0796e](https://github.com/rknightion/grafana-cloud-org-insights/commit/5d0796e55dbab271047f18827606b974a901a3b9))
* **python:** format source readers and pillars ([#478](https://github.com/rknightion/grafana-cloud-org-insights/issues/478)) ([4481f23](https://github.com/rknightion/grafana-cloud-org-insights/commit/4481f23dc941104385889780382f440355508fcc))
* **python:** format the first batch of remaining tests ([#482](https://github.com/rknightion/grafana-cloud-org-insights/issues/482)) ([111e104](https://github.com/rknightion/grafana-cloud-org-insights/commit/111e104949b3ba238d310690cd92b838bce682f6))
* **python:** format the remaining tests ([#483](https://github.com/rknightion/grafana-cloud-org-insights/issues/483)) ([de43532](https://github.com/rknightion/grafana-cloud-org-insights/commit/de43532dd7cb461b18007d6d8c352f4c6c85bcab))
* **python:** seed locked tooling and format dashboards ([#475](https://github.com/rknightion/grafana-cloud-org-insights/issues/475)) ([fdbce8e](https://github.com/rknightion/grafana-cloud-org-insights/commit/fdbce8e54545dfc9166adf2eb6d9043588a81761))
* **vended:** sync from rknightion/.github main ([#456](https://github.com/rknightion/grafana-cloud-org-insights/issues/456)) ([db3efb7](https://github.com/rknightion/grafana-cloud-org-insights/commit/db3efb76d21a183ce71a61d5423c1fc724054d69))
* **vended:** sync from rknightion/.github main ([#458](https://github.com/rknightion/grafana-cloud-org-insights/issues/458)) ([e2bc2aa](https://github.com/rknightion/grafana-cloud-org-insights/commit/e2bc2aac347e45ee292ed5c02f169738cfdaabe4))
* **vended:** sync from rknightion/.github main ([#460](https://github.com/rknightion/grafana-cloud-org-insights/issues/460)) ([b90c17d](https://github.com/rknightion/grafana-cloud-org-insights/commit/b90c17d764e59e5695d3ae4e25813edbf4f41d7a))
* **vended:** sync from rknightion/.github main ([#465](https://github.com/rknightion/grafana-cloud-org-insights/issues/465)) ([574ece4](https://github.com/rknightion/grafana-cloud-org-insights/commit/574ece4f122e0a808c8aaeacbca17f0cd2cbe415))
* **vended:** sync from rknightion/.github main ([#466](https://github.com/rknightion/grafana-cloud-org-insights/issues/466)) ([995524c](https://github.com/rknightion/grafana-cloud-org-insights/commit/995524cf284d5343e19e7b68fb919c4a1207dd76))
* **vended:** sync from rknightion/.github main ([#468](https://github.com/rknightion/grafana-cloud-org-insights/issues/468)) ([40b785f](https://github.com/rknightion/grafana-cloud-org-insights/commit/40b785fdc98c98a012e388d5e50fb4ca1f5f3bf6))
* **vended:** sync from rknightion/.github main ([#484](https://github.com/rknightion/grafana-cloud-org-insights/issues/484)) ([71f1093](https://github.com/rknightion/grafana-cloud-org-insights/commit/71f1093ad10db1629ef589d9e71ba8deaf51a46e))

## [0.16.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.16.0...v0.16.1) (2026-12-01)


### Bug Fixes

* **build:** prove the consumer image has no AWS CLI ([#453](https://github.com/rknightion/grafana-cloud-org-insights/issues/453)) ([04b9b1a](https://github.com/rknightion/grafana-cloud-org-insights/commit/04b9b1afee28b8b0c04a3ba56c80afc49a16a45d))


### Refactoring

* **runtime:** replace the AWS CLI with boto3 ([#450](https://github.com/rknightion/grafana-cloud-org-insights/issues/450)) ([9542d7d](https://github.com/rknightion/grafana-cloud-org-insights/commit/9542d7db5b6de41e866d79cd4942f2bbb7dc35f5))


### Build and CI

* align security workflows with the fleet standard ([34f4478](https://github.com/rknightion/grafana-cloud-org-insights/commit/34f4478e455e83769fba3cabd32877b1b2aa81a6))
* fail pull requests on zizmor findings through ci-success ([#340](https://github.com/rknightion/grafana-cloud-org-insights/issues/340)) ([8621eda](https://github.com/rknightion/grafana-cloud-org-insights/commit/8621edab4a2042df2d53cb0fc7735de6a433d0e6))
* limit redundant security scans ([4f03db8](https://github.com/rknightion/grafana-cloud-org-insights/commit/4f03db8bd3e392dd724d6c75a75d8a4efa1551a3))
* run PR metadata checks in their own workflow so body edits do not restart CI ([#407](https://github.com/rknightion/grafana-cloud-org-insights/issues/407)) ([6320077](https://github.com/rknightion/grafana-cloud-org-insights/commit/632007730ae1b68cf4b07dacd6343e4ab32771a1))
* trim repeated CI work (fleet CI review) ([#433](https://github.com/rknightion/grafana-cloud-org-insights/issues/433)) ([35de751](https://github.com/rknightion/grafana-cloud-org-insights/commit/35de751ffea55911945b9a3fa5a3daf43459dfd8))
* wire GitHub issue tracker tools, acceptance-evidence and privacy-sweep checks ([e2dfa79](https://github.com/rknightion/grafana-cloud-org-insights/commit/e2dfa79d41fdfd18458724f7ee925bae3e140dc1))


### Documentation

* document the fork pull request identifier scan skip ([#332](https://github.com/rknightion/grafana-cloud-org-insights/issues/332)) ([c99dfa7](https://github.com/rknightion/grafana-cloud-org-insights/commit/c99dfa73a4dad6a5f4358d694f0cf17d7015386f))
* remove absolute home paths from agent guidance ([#403](https://github.com/rknightion/grafana-cloud-org-insights/issues/403)) ([c2aa00f](https://github.com/rknightion/grafana-cloud-org-insights/commit/c2aa00f4017b1c00cd2f5237679346c883dc4a1b))
* state python 3.15 as the ci and container version ([#391](https://github.com/rknightion/grafana-cloud-org-insights/issues/391)) ([b2e4ae0](https://github.com/rknightion/grafana-cloud-org-insights/commit/b2e4ae0a7415c52f56e7a06ae015612408f084ef))


### Miscellaneous

* add Cursor Cloud environment ([#349](https://github.com/rknightion/grafana-cloud-org-insights/issues/349)) ([cbdb039](https://github.com/rknightion/grafana-cloud-org-insights/commit/cbdb039dbad5860e6f2b375b684b5eaf5bf56f65))
* configure Cursor review for organization insights ([#348](https://github.com/rknightion/grafana-cloud-org-insights/issues/348)) ([259927d](https://github.com/rknightion/grafana-cloud-org-insights/commit/259927d2663151afa782ec23f0d44f4f9e8e3b8c))
* **deps:** update cgr.dev/chainguard/python docker digest to 1664d9b ([#408](https://github.com/rknightion/grafana-cloud-org-insights/issues/408)) ([213d902](https://github.com/rknightion/grafana-cloud-org-insights/commit/213d90208333a79c88db108cdeccacf993d64d62))
* **deps:** update cgr.dev/chainguard/python docker digest to 2f72bd2 ([#396](https://github.com/rknightion/grafana-cloud-org-insights/issues/396)) ([6847156](https://github.com/rknightion/grafana-cloud-org-insights/commit/6847156be95adab752418d0eb58ebc05e94655da))
* **deps:** update cgr.dev/chainguard/python docker digest to 3a89a90 ([#405](https://github.com/rknightion/grafana-cloud-org-insights/issues/405)) ([eaf48c1](https://github.com/rknightion/grafana-cloud-org-insights/commit/eaf48c13d29f798c54f9839427c937b29b008348))
* **deps:** update cgr.dev/chainguard/python docker digest to 4b2cec0 ([#350](https://github.com/rknightion/grafana-cloud-org-insights/issues/350)) ([89bd23e](https://github.com/rknightion/grafana-cloud-org-insights/commit/89bd23e1038dc88279e8bd331f27ca7915431f53))
* **deps:** update cgr.dev/chainguard/python docker digest to 4ba1897 ([#418](https://github.com/rknightion/grafana-cloud-org-insights/issues/418)) ([93ab031](https://github.com/rknightion/grafana-cloud-org-insights/commit/93ab0312c8d75e696b18e639641f214f9246eac8))
* **deps:** update cgr.dev/chainguard/python docker digest to 884deb8 ([#429](https://github.com/rknightion/grafana-cloud-org-insights/issues/429)) ([4308805](https://github.com/rknightion/grafana-cloud-org-insights/commit/4308805e2f99efb320167d934484c9970efc855a))
* **deps:** update cgr.dev/chainguard/python docker digest to 8ee621c ([#414](https://github.com/rknightion/grafana-cloud-org-insights/issues/414)) ([466882d](https://github.com/rknightion/grafana-cloud-org-insights/commit/466882df4e854e9438ca6cd9da5e33d0724fe588))
* **deps:** update cgr.dev/chainguard/python docker digest to 996acbc ([#440](https://github.com/rknightion/grafana-cloud-org-insights/issues/440)) ([79552e2](https://github.com/rknightion/grafana-cloud-org-insights/commit/79552e28c66ed20e435b8af45aeb8bf32674059e))
* **deps:** update cgr.dev/chainguard/python docker digest to 9c4bfa8 ([#426](https://github.com/rknightion/grafana-cloud-org-insights/issues/426)) ([72ba26e](https://github.com/rknightion/grafana-cloud-org-insights/commit/72ba26e96d769cf37f9351cb46fa13b961ab6f33))
* **deps:** update cgr.dev/chainguard/python docker digest to a76d3a2 ([#400](https://github.com/rknightion/grafana-cloud-org-insights/issues/400)) ([4bebb33](https://github.com/rknightion/grafana-cloud-org-insights/commit/4bebb33d40cd122afa2613c05f0e883ad3125194))
* **deps:** update cgr.dev/chainguard/python docker digest to f166d50 ([#431](https://github.com/rknightion/grafana-cloud-org-insights/issues/431)) ([8e52b4e](https://github.com/rknightion/grafana-cloud-org-insights/commit/8e52b4e7a6e4527032622a97147928d30f70efed))
* **deps:** update cgr.dev/chainguard/python docker digest to f33049a ([#382](https://github.com/rknightion/grafana-cloud-org-insights/issues/382)) ([9d6bb2c](https://github.com/rknightion/grafana-cloud-org-insights/commit/9d6bb2c5fe9b81ee5280f7af83abe21d438557a1))
* **deps:** update cgr.dev/chainguard/python docker digest to f522a16 ([#409](https://github.com/rknightion/grafana-cloud-org-insights/issues/409)) ([be583dd](https://github.com/rknightion/grafana-cloud-org-insights/commit/be583dde8fffc0c149a143f6ac1d36b3d066be8e))
* **deps:** update cgr.dev/chainguard/python docker digest to f6e5c2e ([#354](https://github.com/rknightion/grafana-cloud-org-insights/issues/354)) ([895cf76](https://github.com/rknightion/grafana-cloud-org-insights/commit/895cf76296a68a27c83e7ac0bea9a2964eb265c3))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 28c39be ([#410](https://github.com/rknightion/grafana-cloud-org-insights/issues/410)) ([20bf2ee](https://github.com/rknightion/grafana-cloud-org-insights/commit/20bf2ee3b26ed0aba13a3619cd511327f335cd2f))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 43f53fe ([#421](https://github.com/rknightion/grafana-cloud-org-insights/issues/421)) ([015d292](https://github.com/rknightion/grafana-cloud-org-insights/commit/015d292b997801f70de8b53ae7451ad815f3d929))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 4cf5932 ([#428](https://github.com/rknightion/grafana-cloud-org-insights/issues/428)) ([2ae37f3](https://github.com/rknightion/grafana-cloud-org-insights/commit/2ae37f36fba013f2738a90e3050409a835feb465))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 5172a21 ([#430](https://github.com/rknightion/grafana-cloud-org-insights/issues/430)) ([b874546](https://github.com/rknightion/grafana-cloud-org-insights/commit/b874546a1a85b334f7ac50e69ac435e56e57862c))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 6ab86c5 ([#398](https://github.com/rknightion/grafana-cloud-org-insights/issues/398)) ([3ee070f](https://github.com/rknightion/grafana-cloud-org-insights/commit/3ee070f2a1a5e034fc4b522f256a604f5bbeb574))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 7974283 ([#406](https://github.com/rknightion/grafana-cloud-org-insights/issues/406)) ([5403c60](https://github.com/rknightion/grafana-cloud-org-insights/commit/5403c60a5fcdd76b4a6c667516f39a2b6e11c59e))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to b711975 ([#395](https://github.com/rknightion/grafana-cloud-org-insights/issues/395)) ([45c2a37](https://github.com/rknightion/grafana-cloud-org-insights/commit/45c2a371943f9642a3f43ef976213e32c8a5c723))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to be019c1 ([#351](https://github.com/rknightion/grafana-cloud-org-insights/issues/351)) ([94e4397](https://github.com/rknightion/grafana-cloud-org-insights/commit/94e4397ccca05540fff35f9ec0ae4d459a283c99))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to c902a86 ([#416](https://github.com/rknightion/grafana-cloud-org-insights/issues/416)) ([79e6369](https://github.com/rknightion/grafana-cloud-org-insights/commit/79e6369e85e370840d6e6ef8137ef710b90a5aa6))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to f451ed0 ([#439](https://github.com/rknightion/grafana-cloud-org-insights/issues/439)) ([f052e0e](https://github.com/rknightion/grafana-cloud-org-insights/commit/f052e0e26fd1428d3f6a9d4d5ed2d722d085a22e))
* **deps:** update ghcr.io/rknightion/cursor-cloud-base:1 docker digest to 57dcc7d ([#353](https://github.com/rknightion/grafana-cloud-org-insights/issues/353)) ([99d1264](https://github.com/rknightion/grafana-cloud-org-insights/commit/99d126495addb96e8224857830553d3900c37a55))
* **deps:** update rknightion/.github action to v1.30.11 ([#352](https://github.com/rknightion/grafana-cloud-org-insights/issues/352)) ([792413b](https://github.com/rknightion/grafana-cloud-org-insights/commit/792413b7a0c2eed7d07e1c3136b494e7dd9cab91))
* **deps:** update rknightion/.github action to v1.30.12 ([#355](https://github.com/rknightion/grafana-cloud-org-insights/issues/355)) ([c435893](https://github.com/rknightion/grafana-cloud-org-insights/commit/c435893c9b3cfff3abb399e1aed4528279072fe4))
* **deps:** update rknightion/.github action to v1.30.14 ([#356](https://github.com/rknightion/grafana-cloud-org-insights/issues/356)) ([fe9e9da](https://github.com/rknightion/grafana-cloud-org-insights/commit/fe9e9dafb3b79785f32f697ee04dba6f97de588e))
* **deps:** update rknightion/.github action to v1.30.15 ([#357](https://github.com/rknightion/grafana-cloud-org-insights/issues/357)) ([0582fa8](https://github.com/rknightion/grafana-cloud-org-insights/commit/0582fa819ace83efd454a65d7ffbebf7648210fc))
* **deps:** update rknightion/.github action to v1.30.16 ([#359](https://github.com/rknightion/grafana-cloud-org-insights/issues/359)) ([1a0fcf3](https://github.com/rknightion/grafana-cloud-org-insights/commit/1a0fcf3f5d6767674ce0e3be0c3d479406b01691))
* **deps:** update rknightion/.github action to v1.30.17 ([#360](https://github.com/rknightion/grafana-cloud-org-insights/issues/360)) ([192c509](https://github.com/rknightion/grafana-cloud-org-insights/commit/192c5094e21cc0b9755e48ea6a4986725e79f603))
* **deps:** update rknightion/.github action to v1.30.18 ([#361](https://github.com/rknightion/grafana-cloud-org-insights/issues/361)) ([6ffd61e](https://github.com/rknightion/grafana-cloud-org-insights/commit/6ffd61ed296d178f85d1ebb9961b7c0e0152c214))
* **deps:** update rknightion/.github action to v1.30.19 ([#363](https://github.com/rknightion/grafana-cloud-org-insights/issues/363)) ([fd183c2](https://github.com/rknightion/grafana-cloud-org-insights/commit/fd183c2d29ad230fde52fa5616046ec52a9eea03))
* **deps:** update rknightion/.github action to v1.30.20 ([#364](https://github.com/rknightion/grafana-cloud-org-insights/issues/364)) ([125e1d6](https://github.com/rknightion/grafana-cloud-org-insights/commit/125e1d6b02e6839cdb0734c3f2d3b8179073ab7f))
* **deps:** update rknightion/.github action to v1.30.21 ([#365](https://github.com/rknightion/grafana-cloud-org-insights/issues/365)) ([45ab2b2](https://github.com/rknightion/grafana-cloud-org-insights/commit/45ab2b2c43dce7444ad860f126d6094b06bc6aaa))
* **deps:** update rknightion/.github action to v1.30.22 ([#366](https://github.com/rknightion/grafana-cloud-org-insights/issues/366)) ([44bc005](https://github.com/rknightion/grafana-cloud-org-insights/commit/44bc0056131b905040a31a3fb68842e31da44631))
* **deps:** update rknightion/.github action to v1.30.23 ([#367](https://github.com/rknightion/grafana-cloud-org-insights/issues/367)) ([2e31031](https://github.com/rknightion/grafana-cloud-org-insights/commit/2e3103195eeaa40f72d1146d0b40d86c170b5d7b))
* **deps:** update rknightion/.github action to v1.30.24 ([#368](https://github.com/rknightion/grafana-cloud-org-insights/issues/368)) ([f6afbbe](https://github.com/rknightion/grafana-cloud-org-insights/commit/f6afbbe1da2a109166daa7fa5aec8e100db5225f))
* **deps:** update rknightion/.github action to v1.30.25 ([#369](https://github.com/rknightion/grafana-cloud-org-insights/issues/369)) ([c4a2e97](https://github.com/rknightion/grafana-cloud-org-insights/commit/c4a2e9728f8a566e0193debf998acd209173050e))
* **deps:** update rknightion/.github action to v1.30.26 ([#370](https://github.com/rknightion/grafana-cloud-org-insights/issues/370)) ([44bd699](https://github.com/rknightion/grafana-cloud-org-insights/commit/44bd6993df2b2cb229795f83a592def95e06bde9))
* **deps:** update rknightion/.github action to v1.30.27 ([#371](https://github.com/rknightion/grafana-cloud-org-insights/issues/371)) ([491e2b5](https://github.com/rknightion/grafana-cloud-org-insights/commit/491e2b51863a46d142aca539748e3d2fa076cb25))
* **deps:** update rknightion/.github action to v1.30.28 ([#372](https://github.com/rknightion/grafana-cloud-org-insights/issues/372)) ([90dc2e5](https://github.com/rknightion/grafana-cloud-org-insights/commit/90dc2e5232efe51902f62ff738cc74af1ac04827))
* **deps:** update rknightion/.github action to v1.30.29 ([#373](https://github.com/rknightion/grafana-cloud-org-insights/issues/373)) ([4e05dad](https://github.com/rknightion/grafana-cloud-org-insights/commit/4e05dad695aa8711f8f731cfe6a26a81195e6bbf))
* **deps:** update rknightion/.github action to v1.30.30 ([#374](https://github.com/rknightion/grafana-cloud-org-insights/issues/374)) ([d9b79e0](https://github.com/rknightion/grafana-cloud-org-insights/commit/d9b79e0b00a6787f4a0ca4d65da3752863d6648a))
* **deps:** update rknightion/.github action to v1.30.31 ([#375](https://github.com/rknightion/grafana-cloud-org-insights/issues/375)) ([9e3e9bd](https://github.com/rknightion/grafana-cloud-org-insights/commit/9e3e9bddff0fab1844f0d1cb12d54e9a4c74927e))
* **deps:** update rknightion/.github action to v1.30.32 ([#376](https://github.com/rknightion/grafana-cloud-org-insights/issues/376)) ([8f9845b](https://github.com/rknightion/grafana-cloud-org-insights/commit/8f9845b12c3a48e37382e7c77d12c78c7fd542b2))
* **deps:** update rknightion/.github action to v1.30.33 ([#377](https://github.com/rknightion/grafana-cloud-org-insights/issues/377)) ([225d337](https://github.com/rknightion/grafana-cloud-org-insights/commit/225d33785d7f7fc1c1b0d05e2531906b535631ac))
* **deps:** update rknightion/.github action to v1.30.34 ([#378](https://github.com/rknightion/grafana-cloud-org-insights/issues/378)) ([872b4e4](https://github.com/rknightion/grafana-cloud-org-insights/commit/872b4e4ec9228243c56d62df3ae0abb2a762d8ec))
* **deps:** update rknightion/.github action to v1.30.35 ([#379](https://github.com/rknightion/grafana-cloud-org-insights/issues/379)) ([048989b](https://github.com/rknightion/grafana-cloud-org-insights/commit/048989b8b8de9f54927e858e301e233434ab499f))
* **deps:** update rknightion/.github action to v1.30.36 ([#380](https://github.com/rknightion/grafana-cloud-org-insights/issues/380)) ([e70eb2f](https://github.com/rknightion/grafana-cloud-org-insights/commit/e70eb2fddfddd66791936d4ca1bbe66b2ecc3203))
* **deps:** update rknightion/.github action to v1.31.1 ([#381](https://github.com/rknightion/grafana-cloud-org-insights/issues/381)) ([a07f622](https://github.com/rknightion/grafana-cloud-org-insights/commit/a07f6228df487f6bdca7bb539883d68cb56fc35b))
* **deps:** update rknightion/.github action to v1.31.10 ([#389](https://github.com/rknightion/grafana-cloud-org-insights/issues/389)) ([a3ad0a8](https://github.com/rknightion/grafana-cloud-org-insights/commit/a3ad0a8a4a076be73fee0a8a51a226ef49578de3))
* **deps:** update rknightion/.github action to v1.31.11 ([#397](https://github.com/rknightion/grafana-cloud-org-insights/issues/397)) ([5ae9f83](https://github.com/rknightion/grafana-cloud-org-insights/commit/5ae9f831822b50f577d526f2c8b100333390ec56))
* **deps:** update rknightion/.github action to v1.31.3 ([#383](https://github.com/rknightion/grafana-cloud-org-insights/issues/383)) ([d53e5f3](https://github.com/rknightion/grafana-cloud-org-insights/commit/d53e5f3e28564058bc9dc33e29ae02c924239b5d))
* **deps:** update rknightion/.github action to v1.31.5 ([#384](https://github.com/rknightion/grafana-cloud-org-insights/issues/384)) ([5a3df86](https://github.com/rknightion/grafana-cloud-org-insights/commit/5a3df86b69ff83d33686f5792973796ea510c2b5))
* **deps:** update rknightion/.github action to v1.31.6 ([#385](https://github.com/rknightion/grafana-cloud-org-insights/issues/385)) ([59decbd](https://github.com/rknightion/grafana-cloud-org-insights/commit/59decbdc3a3088875c0459e3c15da16391d10064))
* **deps:** update rknightion/.github action to v1.31.7 ([#386](https://github.com/rknightion/grafana-cloud-org-insights/issues/386)) ([0bc4550](https://github.com/rknightion/grafana-cloud-org-insights/commit/0bc4550d30a9f6b1b9e1bdbc75ea39da5fec9926))
* **deps:** update rknightion/.github action to v1.31.8 ([#387](https://github.com/rknightion/grafana-cloud-org-insights/issues/387)) ([f37019c](https://github.com/rknightion/grafana-cloud-org-insights/commit/f37019c5e540f0a03ade8a4c8aa697b5af18855e))
* **deps:** update rknightion/.github action to v1.31.9 ([#388](https://github.com/rknightion/grafana-cloud-org-insights/issues/388)) ([81fabaa](https://github.com/rknightion/grafana-cloud-org-insights/commit/81fabaa7a388229ace3e43f4d2901484cc7ad8d5))
* **deps:** update rknightion/.github action to v1.32.0 ([#399](https://github.com/rknightion/grafana-cloud-org-insights/issues/399)) ([4124ebc](https://github.com/rknightion/grafana-cloud-org-insights/commit/4124ebc39b9488a3a939ad46aa4d19e2d732204f))
* **deps:** update rknightion/.github action to v1.32.1 ([#401](https://github.com/rknightion/grafana-cloud-org-insights/issues/401)) ([653bca2](https://github.com/rknightion/grafana-cloud-org-insights/commit/653bca26be6b2d936c18cc1295686688c2417553))
* **deps:** update rknightion/.github action to v1.32.2 ([#402](https://github.com/rknightion/grafana-cloud-org-insights/issues/402)) ([e806c78](https://github.com/rknightion/grafana-cloud-org-insights/commit/e806c78a246351a85d2697c6bbb503f943172e1d))
* **deps:** update rknightion/.github action to v1.32.3 ([#404](https://github.com/rknightion/grafana-cloud-org-insights/issues/404)) ([d1c8858](https://github.com/rknightion/grafana-cloud-org-insights/commit/d1c8858a841e4d156ba83abfae2175345ecab443))
* **deps:** update rknightion/.github action to v1.32.4 ([#411](https://github.com/rknightion/grafana-cloud-org-insights/issues/411)) ([db34035](https://github.com/rknightion/grafana-cloud-org-insights/commit/db3403585bd3746bac7122ae498cc01abc08750f))
* **deps:** update rknightion/.github action to v1.32.5 ([#412](https://github.com/rknightion/grafana-cloud-org-insights/issues/412)) ([da739ec](https://github.com/rknightion/grafana-cloud-org-insights/commit/da739ece44229da96416cce3fe90d005e87679bc))
* **deps:** update rknightion/.github action to v1.32.7 ([#417](https://github.com/rknightion/grafana-cloud-org-insights/issues/417)) ([3363be3](https://github.com/rknightion/grafana-cloud-org-insights/commit/3363be36645f7706b1bad60541b84f87d47c72ce))
* **deps:** update rknightion/.github action to v1.32.8 ([#420](https://github.com/rknightion/grafana-cloud-org-insights/issues/420)) ([3892e42](https://github.com/rknightion/grafana-cloud-org-insights/commit/3892e42035b51cdac4f9fbba858062cb24aabfc9))
* **deps:** update rknightion/.github action to v1.33.0 ([#422](https://github.com/rknightion/grafana-cloud-org-insights/issues/422)) ([3c50124](https://github.com/rknightion/grafana-cloud-org-insights/commit/3c50124f6cb62ce47c04f2d2c1270bd1b9d14677))
* **deps:** update rknightion/.github action to v1.34.0 ([#423](https://github.com/rknightion/grafana-cloud-org-insights/issues/423)) ([16796eb](https://github.com/rknightion/grafana-cloud-org-insights/commit/16796eb9899bc568c7895307418d044826fd4cde))
* **deps:** update rknightion/.github action to v1.34.1 ([#425](https://github.com/rknightion/grafana-cloud-org-insights/issues/425)) ([47eecc8](https://github.com/rknightion/grafana-cloud-org-insights/commit/47eecc8fa1a945e4156b92368939c3b25b267b72))
* **deps:** update rknightion/.github action to v1.35.0 ([#427](https://github.com/rknightion/grafana-cloud-org-insights/issues/427)) ([87d74e1](https://github.com/rknightion/grafana-cloud-org-insights/commit/87d74e1515d5d352b53f6e1e30519dc9d1d93847))
* **deps:** update rknightion/.github action to v1.36.0 ([#435](https://github.com/rknightion/grafana-cloud-org-insights/issues/435)) ([0a7f17f](https://github.com/rknightion/grafana-cloud-org-insights/commit/0a7f17f67a0be9d0f2503b30103c878db113129b))
* **deps:** update rknightion/.github action to v1.36.0 ([#436](https://github.com/rknightion/grafana-cloud-org-insights/issues/436)) ([fe33f08](https://github.com/rknightion/grafana-cloud-org-insights/commit/fe33f0882ada60741943b52eeabda7bb7f2f72a1))
* **deps:** update rknightion/.github action to v1.37.0 ([#437](https://github.com/rknightion/grafana-cloud-org-insights/issues/437)) ([948e1db](https://github.com/rknightion/grafana-cloud-org-insights/commit/948e1db478f25f0ed0543584a63bafc67bfb128e))
* **deps:** update rknightion/.github action to v1.37.0 ([#438](https://github.com/rknightion/grafana-cloud-org-insights/issues/438)) ([dd10f69](https://github.com/rknightion/grafana-cloud-org-insights/commit/dd10f693aa655596ba5d13220b35d604b878b58b))
* **deps:** update rknightion/.github action to v1.38.0 ([#442](https://github.com/rknightion/grafana-cloud-org-insights/issues/442)) ([2441de2](https://github.com/rknightion/grafana-cloud-org-insights/commit/2441de2a02eb98b95f17aa846d1e79cb523af30d))
* **deps:** update rknightion/.github action to v1.38.0 ([#443](https://github.com/rknightion/grafana-cloud-org-insights/issues/443)) ([e0b7981](https://github.com/rknightion/grafana-cloud-org-insights/commit/e0b7981acb3bd7b1da85e7b5cd7942b4971a5dac))
* **deps:** update rknightion/.github action to v1.39.0 ([#444](https://github.com/rknightion/grafana-cloud-org-insights/issues/444)) ([ccfc61b](https://github.com/rknightion/grafana-cloud-org-insights/commit/ccfc61bb0ab4277c7d8491c2c26d2f59a9d9e250))
* **deps:** update rknightion/.github action to v1.39.0 ([#445](https://github.com/rknightion/grafana-cloud-org-insights/issues/445)) ([30908a4](https://github.com/rknightion/grafana-cloud-org-insights/commit/30908a47d42a8098d1daf1b58ca8d0f868e53ef8))
* **deps:** update rknightion/.github action to v1.40.0 ([#447](https://github.com/rknightion/grafana-cloud-org-insights/issues/447)) ([862925c](https://github.com/rknightion/grafana-cloud-org-insights/commit/862925c2942e894b4355a39523992f9de9f657a3))
* **deps:** update rknightion/.github action to v1.40.0 ([#448](https://github.com/rknightion/grafana-cloud-org-insights/issues/448)) ([782a874](https://github.com/rknightion/grafana-cloud-org-insights/commit/782a8743f864976d7b76363535b629cdf2d6d565))
* **just:** the em-dash check skips agent skill files ([#338](https://github.com/rknightion/grafana-cloud-org-insights/issues/338)) ([20807b3](https://github.com/rknightion/grafana-cloud-org-insights/commit/20807b30822982b74ce1f4287c23699194935c52))
* LOOP.md leaves the gate to hosted CI ([#452](https://github.com/rknightion/grafana-cloud-org-insights/issues/452)) ([65397c5](https://github.com/rknightion/grafana-cloud-org-insights/commit/65397c5d2c69b507249cc028f4e926dbe7307a08))
* remove Bugbot config ([#413](https://github.com/rknightion/grafana-cloud-org-insights/issues/413)) ([9906cca](https://github.com/rknightion/grafana-cloud-org-insights/commit/9906cca16721bc2df5707420bd3e50cc2afa7e1e))
* remove the .cursor folder ([#415](https://github.com/rknightion/grafana-cloud-org-insights/issues/415)) ([3444290](https://github.com/rknightion/grafana-cloud-org-insights/commit/34442906ae7758c023518c18c8fc6981d01bdb2e))
* retire migrated CodeRabbit configuration ([1354443](https://github.com/rknightion/grafana-cloud-org-insights/commit/135444356e2e9013aae30449baad67d76d18ff59))
* tidy leftovers from the boto3 move ([#451](https://github.com/rknightion/grafana-cloud-org-insights/issues/451)) ([648571b](https://github.com/rknightion/grafana-cloud-org-insights/commit/648571bb5a5a71cfcad4b0dd74255ab0c5365b22))
* **tracker:** commit the legacy id map ([#329](https://github.com/rknightion/grafana-cloud-org-insights/issues/329)) ([767da8c](https://github.com/rknightion/grafana-cloud-org-insights/commit/767da8cb2f2216efc86e5f1ba5ea53a449e6f10e))
* **tracker:** cut over to GitHub issues ([#330](https://github.com/rknightion/grafana-cloud-org-insights/issues/330)) ([4b3d07b](https://github.com/rknightion/grafana-cloud-org-insights/commit/4b3d07b303229a6ec9756e959ec6470023621855))
* **tracker:** move board documents to history and remove the frozen board ([#335](https://github.com/rknightion/grafana-cloud-org-insights/issues/335)) ([0493d50](https://github.com/rknightion/grafana-cloud-org-insights/commit/0493d50fff52f64ed75c275cb452afdde566d42c))
* **vended:** sync from rknightion/.github main ([#333](https://github.com/rknightion/grafana-cloud-org-insights/issues/333)) ([c156ded](https://github.com/rknightion/grafana-cloud-org-insights/commit/c156ded914b336643a7f0371ea5099556d17ebff))
* **vended:** sync from rknightion/.github main ([#341](https://github.com/rknightion/grafana-cloud-org-insights/issues/341)) ([25ab50c](https://github.com/rknightion/grafana-cloud-org-insights/commit/25ab50cada90619789f5b21778387551a0a53317))
* **vended:** sync from rknightion/.github main ([#358](https://github.com/rknightion/grafana-cloud-org-insights/issues/358)) ([cd66c08](https://github.com/rknightion/grafana-cloud-org-insights/commit/cd66c08f0919099c22df5f9e59a4fd7aaaaee264))
* **vended:** sync from rknightion/.github main ([#362](https://github.com/rknightion/grafana-cloud-org-insights/issues/362)) ([6a70b3d](https://github.com/rknightion/grafana-cloud-org-insights/commit/6a70b3d51134b00f4a5e4fc566d86c0ad969c0f9))
* **vended:** sync from rknightion/.github main ([#392](https://github.com/rknightion/grafana-cloud-org-insights/issues/392)) ([9d38282](https://github.com/rknightion/grafana-cloud-org-insights/commit/9d38282a66680936969840039c5c193502e238dd))
* **vended:** sync from rknightion/.github main ([#394](https://github.com/rknightion/grafana-cloud-org-insights/issues/394)) ([4f0f30d](https://github.com/rknightion/grafana-cloud-org-insights/commit/4f0f30ded4a4ab9eed0d085d4995c155745c5822))
* **vended:** sync from rknightion/.github main ([#419](https://github.com/rknightion/grafana-cloud-org-insights/issues/419)) ([d8a1b98](https://github.com/rknightion/grafana-cloud-org-insights/commit/d8a1b98852cee86e09c455eeed25e3bd9782d605))
* **vended:** sync from rknightion/.github main ([#424](https://github.com/rknightion/grafana-cloud-org-insights/issues/424)) ([03535b5](https://github.com/rknightion/grafana-cloud-org-insights/commit/03535b5d9c02a1bcea0fda5aa2af73c17b2a40cc))
* **vended:** sync from rknightion/.github main ([#432](https://github.com/rknightion/grafana-cloud-org-insights/issues/432)) ([4e37f0c](https://github.com/rknightion/grafana-cloud-org-insights/commit/4e37f0c95ae7863fdee83913928e543f8177a5ea))
* **vended:** sync from rknightion/.github main ([#434](https://github.com/rknightion/grafana-cloud-org-insights/issues/434)) ([bdead82](https://github.com/rknightion/grafana-cloud-org-insights/commit/bdead82604f08820d492f3f5aa68eaf2b19dffbd))
* **vended:** sync from rknightion/.github main ([#441](https://github.com/rknightion/grafana-cloud-org-insights/issues/441)) ([1d84f70](https://github.com/rknightion/grafana-cloud-org-insights/commit/1d84f706de2487a0cee62a9d494e603650224dfa))
* **vended:** sync from rknightion/.github main ([#446](https://github.com/rknightion/grafana-cloud-org-insights/issues/446)) ([b3a57ea](https://github.com/rknightion/grafana-cloud-org-insights/commit/b3a57eaabb80dc7f871e91cf24801da0f3c1cbfb))
* **vended:** sync the contributor kit ([#334](https://github.com/rknightion/grafana-cloud-org-insights/issues/334)) ([e71804e](https://github.com/rknightion/grafana-cloud-org-insights/commit/e71804e23d9c9c03b8e4bdc9d29898ea55162287))

## [0.16.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.15.5...v0.16.0) (2026-11-06)


### Features

* **retention:** separate selectors with no matching streams from policy gaps ([1647905](https://github.com/rknightion/grafana-cloud-org-insights/commit/16479056eb3f9b0003e742d6dfe366c51fdfb3e0))


### Bug Fixes

* **provision:** accept a 2xx transient Admin delete ([94deebc](https://github.com/rknightion/grafana-cloud-org-insights/commit/94deebc06387d84b2a075aad34eb2b93f53ff8aa))


### Miscellaneous

* **backlog:** note GCI-0146 live result and the delete-status follow-up ([6b7a0bc](https://github.com/rknightion/grafana-cloud-org-insights/commit/6b7a0bc10ae927e7eb559ec6707e5c193109382c))

## [0.15.5](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.15.4...v0.15.5) (2026-11-05)


### Bug Fixes

* **provision:** accept a successful non-201 service-account create ([719a58e](https://github.com/rknightion/grafana-cloud-org-insights/commit/719a58ea3a32816609fbaa05cec29b7258409993))


### Miscellaneous

* **backlog:** track the provisioner non-201 Admin create failure ([33eedf9](https://github.com/rknightion/grafana-cloud-org-insights/commit/33eedf9f82f1b93df8d5494a39e70ead273264d4))

## [0.15.4](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.15.3...v0.15.4) (2026-11-05)


### Bug Fixes

* **retention:** count tenant defaults and stop flagging default stacks ([40a65bb](https://github.com/rknightion/grafana-cloud-org-insights/commit/40a65bbf3057282325d3a1837110ab13f8863968))


### Miscellaneous

* **backlog:** track the setup-trivy install script break ([5b5e59f](https://github.com/rknightion/grafana-cloud-org-insights/commit/5b5e59fc4f30ae144b97f7bfad5ebccd033180ca))

## [0.15.3](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.15.2...v0.15.3) (2026-11-03)


### Bug Fixes

* **ai_billing:** scope usage gauges to the calendar month and make the input non-blocking on T2 ([6abac4e](https://github.com/rknightion/grafana-cloud-org-insights/commit/6abac4e3cd6856db53a5dc1e9bd5a02a7552d2ad))


### Build and CI

* **auto-rc:** only cut RCs for pushes from this repository ([cee225b](https://github.com/rknightion/grafana-cloud-org-insights/commit/cee225b92e17fa7931de43bff80afd8a04b4e41a))
* clear the zizmor findings that fail fork pull requests ([1930ecd](https://github.com/rknightion/grafana-cloud-org-insights/commit/1930ecd0170961c7f9699f159c80469781526ef1))


### Documentation

* publish canonical agent documents ([57d5391](https://github.com/rknightion/grafana-cloud-org-insights/commit/57d5391fe2accde8205dfd4af7e65ac34a8412c8))
* publish canonical agent documents ([929b257](https://github.com/rknightion/grafana-cloud-org-insights/commit/929b257d1e583d6b1a393b0283c65dc75b8cb63e))
* record validated Loki header rollout and remaining metadata gap ([789d991](https://github.com/rknightion/grafana-cloud-org-insights/commit/789d991d0b7a31f7377f57d08a4f28852d784b56))


### Miscellaneous

* **deps:** update actions/setup-python action to v7.1.0 ([#103](https://github.com/rknightion/grafana-cloud-org-insights/issues/103)) ([e08c536](https://github.com/rknightion/grafana-cloud-org-insights/commit/e08c536307e4c8cbc56dd6f4609343f09ecf64c3))
* **deps:** update cgr.dev/chainguard/python docker digest to 0121063 ([#118](https://github.com/rknightion/grafana-cloud-org-insights/issues/118)) ([54fa51f](https://github.com/rknightion/grafana-cloud-org-insights/commit/54fa51f77eb380b177e74ec191f2441170183b4b))
* **deps:** update cgr.dev/chainguard/python docker digest to 0f47468 ([#124](https://github.com/rknightion/grafana-cloud-org-insights/issues/124)) ([33f71e7](https://github.com/rknightion/grafana-cloud-org-insights/commit/33f71e74fd238f74b73c6ea86bc6418e065918cc))
* **deps:** update cgr.dev/chainguard/python docker digest to 165fe44 ([#83](https://github.com/rknightion/grafana-cloud-org-insights/issues/83)) ([307f777](https://github.com/rknightion/grafana-cloud-org-insights/commit/307f7771fa5963a33b8a897f5243cfc9e521bede))
* **deps:** update cgr.dev/chainguard/python docker digest to 1cd5d9e ([#138](https://github.com/rknightion/grafana-cloud-org-insights/issues/138)) ([f40e457](https://github.com/rknightion/grafana-cloud-org-insights/commit/f40e457c678e2b82972f15a79d468c1c0fd57d94))
* **deps:** update cgr.dev/chainguard/python docker digest to 1fa5b8d ([#122](https://github.com/rknightion/grafana-cloud-org-insights/issues/122)) ([14f9278](https://github.com/rknightion/grafana-cloud-org-insights/commit/14f927893871637c3ba2dc3ddd5c81beee4310d9))
* **deps:** update cgr.dev/chainguard/python docker digest to 26a608c ([#81](https://github.com/rknightion/grafana-cloud-org-insights/issues/81)) ([810b766](https://github.com/rknightion/grafana-cloud-org-insights/commit/810b7669304556ab78ef76fe66880f7521b5554b))
* **deps:** update cgr.dev/chainguard/python docker digest to 294a4d9 ([#104](https://github.com/rknightion/grafana-cloud-org-insights/issues/104)) ([3098479](https://github.com/rknightion/grafana-cloud-org-insights/commit/30984798b4180caff1f1764cf32f89ac692688e5))
* **deps:** update cgr.dev/chainguard/python docker digest to 35d6025 ([#135](https://github.com/rknightion/grafana-cloud-org-insights/issues/135)) ([b1eb504](https://github.com/rknightion/grafana-cloud-org-insights/commit/b1eb5044f0583911eec8591aa14290f1e51d9495))
* **deps:** update cgr.dev/chainguard/python docker digest to 49fd266 ([#116](https://github.com/rknightion/grafana-cloud-org-insights/issues/116)) ([6786d5c](https://github.com/rknightion/grafana-cloud-org-insights/commit/6786d5cbbc58bb9b715adbd4471f3a9d8f644b02))
* **deps:** update cgr.dev/chainguard/python docker digest to 54406d2 ([#130](https://github.com/rknightion/grafana-cloud-org-insights/issues/130)) ([0fc5b1a](https://github.com/rknightion/grafana-cloud-org-insights/commit/0fc5b1a0fef9483bf0b3811fe4f8e27b215d6d2a))
* **deps:** update cgr.dev/chainguard/python docker digest to 549f3ba ([#128](https://github.com/rknightion/grafana-cloud-org-insights/issues/128)) ([a3e22e3](https://github.com/rknightion/grafana-cloud-org-insights/commit/a3e22e30f7cc2aa9711444ca47846b5c0f3075d2))
* **deps:** update cgr.dev/chainguard/python docker digest to 60e3c0d ([#136](https://github.com/rknightion/grafana-cloud-org-insights/issues/136)) ([73a9b9b](https://github.com/rknightion/grafana-cloud-org-insights/commit/73a9b9b4b9bad4017f54dbad141b3871ceff932a))
* **deps:** update cgr.dev/chainguard/python docker digest to 65099df ([#86](https://github.com/rknightion/grafana-cloud-org-insights/issues/86)) ([0fd8b01](https://github.com/rknightion/grafana-cloud-org-insights/commit/0fd8b013815273955e0c0b2d269d99f7c6752d8e))
* **deps:** update cgr.dev/chainguard/python docker digest to 702c7df ([#85](https://github.com/rknightion/grafana-cloud-org-insights/issues/85)) ([a7f6c2b](https://github.com/rknightion/grafana-cloud-org-insights/commit/a7f6c2b1a9605e8a3fc8c0fad8d843ed52a1544e))
* **deps:** update cgr.dev/chainguard/python docker digest to 8d518c3 ([#110](https://github.com/rknightion/grafana-cloud-org-insights/issues/110)) ([02d0cc7](https://github.com/rknightion/grafana-cloud-org-insights/commit/02d0cc74114799e9b042f0c37813abf1e3f63fb7))
* **deps:** update cgr.dev/chainguard/python docker digest to 8ed5fe9 ([#119](https://github.com/rknightion/grafana-cloud-org-insights/issues/119)) ([ab22967](https://github.com/rknightion/grafana-cloud-org-insights/commit/ab22967bf2756b343cfcf76edc3390e4f4854123))
* **deps:** update cgr.dev/chainguard/python docker digest to 93c92d4 ([#105](https://github.com/rknightion/grafana-cloud-org-insights/issues/105)) ([3c54517](https://github.com/rknightion/grafana-cloud-org-insights/commit/3c54517f9e245fa78cd3a91c0701aa26f255d2c7))
* **deps:** update cgr.dev/chainguard/python docker digest to b21d678 ([#132](https://github.com/rknightion/grafana-cloud-org-insights/issues/132)) ([e00bcd1](https://github.com/rknightion/grafana-cloud-org-insights/commit/e00bcd1832623c6dbd5e060ea724cef599c18a1e))
* **deps:** update cgr.dev/chainguard/python docker digest to bf06e09 ([#134](https://github.com/rknightion/grafana-cloud-org-insights/issues/134)) ([5c2e985](https://github.com/rknightion/grafana-cloud-org-insights/commit/5c2e985776283c4ceca311e147c9a486900bf961))
* **deps:** update cgr.dev/chainguard/python docker digest to d0a0ef8 ([#80](https://github.com/rknightion/grafana-cloud-org-insights/issues/80)) ([68a1ce0](https://github.com/rknightion/grafana-cloud-org-insights/commit/68a1ce04c5fb37f05ec1b4f0fc701483ebccd62a))
* **deps:** update cgr.dev/chainguard/python docker digest to e2ade44 ([#88](https://github.com/rknightion/grafana-cloud-org-insights/issues/88)) ([17cb875](https://github.com/rknightion/grafana-cloud-org-insights/commit/17cb875a38076775df1d4b073c9a0db4ca0c2861))
* **deps:** update cgr.dev/chainguard/python docker digest to e503cdb ([#115](https://github.com/rknightion/grafana-cloud-org-insights/issues/115)) ([8625699](https://github.com/rknightion/grafana-cloud-org-insights/commit/8625699086f229d6cb1c37bae457b276d60969b2))
* **deps:** update cgr.dev/chainguard/python docker digest to f6b8842 ([#108](https://github.com/rknightion/grafana-cloud-org-insights/issues/108)) ([c8812ef](https://github.com/rknightion/grafana-cloud-org-insights/commit/c8812ef09031d65d8f80521b8b757b8ee0743fac))
* **deps:** update cgr.dev/chainguard/python docker digest to fd6d077 ([#113](https://github.com/rknightion/grafana-cloud-org-insights/issues/113)) ([54316ca](https://github.com/rknightion/grafana-cloud-org-insights/commit/54316ca6034f8cd1ac281c4d9678166ebc4413f7))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 0b17920 ([#120](https://github.com/rknightion/grafana-cloud-org-insights/issues/120)) ([4bf4bc2](https://github.com/rknightion/grafana-cloud-org-insights/commit/4bf4bc20fa6f6f01848bce3819a8550069e600ff))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 0feab53 ([#117](https://github.com/rknightion/grafana-cloud-org-insights/issues/117)) ([1567f46](https://github.com/rknightion/grafana-cloud-org-insights/commit/1567f46823090cc956dfb809d3f0e12c8ce85d6c))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 31cfe08 ([#121](https://github.com/rknightion/grafana-cloud-org-insights/issues/121)) ([7f5f663](https://github.com/rknightion/grafana-cloud-org-insights/commit/7f5f663373f7408ec785dfb9224126c8477a4717))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 360896e ([#114](https://github.com/rknightion/grafana-cloud-org-insights/issues/114)) ([6028d8a](https://github.com/rknightion/grafana-cloud-org-insights/commit/6028d8a9218d44a7c32bf1aab2c9f568198edd84))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 6edbe6c ([#129](https://github.com/rknightion/grafana-cloud-org-insights/issues/129)) ([c952739](https://github.com/rknightion/grafana-cloud-org-insights/commit/c952739f68a6934cc6039bd5b277e48533056c3f))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 81211e1 ([#87](https://github.com/rknightion/grafana-cloud-org-insights/issues/87)) ([e9a48b3](https://github.com/rknightion/grafana-cloud-org-insights/commit/e9a48b348d679ba8a779bd9b5318bb5614d15fe1))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to 88a20e2 ([#131](https://github.com/rknightion/grafana-cloud-org-insights/issues/131)) ([47e9647](https://github.com/rknightion/grafana-cloud-org-insights/commit/47e964779cd5de45b8d375b641cc95c58b3dad7b))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to bc76fa3 ([#100](https://github.com/rknightion/grafana-cloud-org-insights/issues/100)) ([646b8b9](https://github.com/rknightion/grafana-cloud-org-insights/commit/646b8b97d34906f977b206149f51feec6fb520d9))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to c2a4815 ([#82](https://github.com/rknightion/grafana-cloud-org-insights/issues/82)) ([5ec8578](https://github.com/rknightion/grafana-cloud-org-insights/commit/5ec85785e366573a7a6f02495411fc43a191b94f))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to d68b2b1 ([#84](https://github.com/rknightion/grafana-cloud-org-insights/issues/84)) ([e259e88](https://github.com/rknightion/grafana-cloud-org-insights/commit/e259e88bd97f926e1eb4bf599711185d586fa59b))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to d69a74a ([#111](https://github.com/rknightion/grafana-cloud-org-insights/issues/111)) ([52700cd](https://github.com/rknightion/grafana-cloud-org-insights/commit/52700cd360ff1da2cf4b91f95585679f7f0e967e))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to dbcc3a4 ([#125](https://github.com/rknightion/grafana-cloud-org-insights/issues/125)) ([3472a68](https://github.com/rknightion/grafana-cloud-org-insights/commit/3472a6879766fe60abeded1bf39b848c61062671))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to f15fea2 ([#107](https://github.com/rknightion/grafana-cloud-org-insights/issues/107)) ([e075e93](https://github.com/rknightion/grafana-cloud-org-insights/commit/e075e936c74d103a3a2e7dd6ed105050252147f6))
* **deps:** update cgr.dev/chainguard/wolfi-base docker digest to fd50bd0 ([#137](https://github.com/rknightion/grafana-cloud-org-insights/issues/137)) ([6a804f2](https://github.com/rknightion/grafana-cloud-org-insights/commit/6a804f2ae4d103866bad0d949b7cfe00f955333e))
* **deps:** update rknightion/.github action to v1.25.11 ([#89](https://github.com/rknightion/grafana-cloud-org-insights/issues/89)) ([f2d16f2](https://github.com/rknightion/grafana-cloud-org-insights/commit/f2d16f260c5f7804e76a05a5e498b40a82ed0118))
* **deps:** update rknightion/.github action to v1.25.12 ([#90](https://github.com/rknightion/grafana-cloud-org-insights/issues/90)) ([191bc17](https://github.com/rknightion/grafana-cloud-org-insights/commit/191bc176e305308a1d8a3a199578a25cc9cc3df5))
* **deps:** update rknightion/.github action to v1.25.13 ([#91](https://github.com/rknightion/grafana-cloud-org-insights/issues/91)) ([b98f0a5](https://github.com/rknightion/grafana-cloud-org-insights/commit/b98f0a5cb0d8758da2657187f48a0d18c825a056))
* **deps:** update rknightion/.github action to v1.25.14 ([#92](https://github.com/rknightion/grafana-cloud-org-insights/issues/92)) ([f9c5af7](https://github.com/rknightion/grafana-cloud-org-insights/commit/f9c5af700f823aca9078bb23c0bdc2aed0e64684))
* **deps:** update rknightion/.github action to v1.25.15 ([#93](https://github.com/rknightion/grafana-cloud-org-insights/issues/93)) ([82eef58](https://github.com/rknightion/grafana-cloud-org-insights/commit/82eef582b92a2b3d1b1417dadff8d1ce7ed7141b))
* **deps:** update rknightion/.github action to v1.25.16 ([#94](https://github.com/rknightion/grafana-cloud-org-insights/issues/94)) ([2131e28](https://github.com/rknightion/grafana-cloud-org-insights/commit/2131e281095576fda60a2c77412fc144dd4e8181))
* **deps:** update rknightion/.github action to v1.25.17 ([#95](https://github.com/rknightion/grafana-cloud-org-insights/issues/95)) ([013541c](https://github.com/rknightion/grafana-cloud-org-insights/commit/013541c08dc0bad7600b19a67a281791a6238298))
* **deps:** update rknightion/.github action to v1.25.18 ([#96](https://github.com/rknightion/grafana-cloud-org-insights/issues/96)) ([781a5f8](https://github.com/rknightion/grafana-cloud-org-insights/commit/781a5f801c0d1205b376be20af733fc257ce947b))
* **deps:** update rknightion/.github action to v1.25.19 ([#97](https://github.com/rknightion/grafana-cloud-org-insights/issues/97)) ([21c32ff](https://github.com/rknightion/grafana-cloud-org-insights/commit/21c32ff2c91eee7f79b36349c30c519e08296321))
* **deps:** update rknightion/.github action to v1.25.20 ([#98](https://github.com/rknightion/grafana-cloud-org-insights/issues/98)) ([f4fc791](https://github.com/rknightion/grafana-cloud-org-insights/commit/f4fc791f4d4e3c5a4c1150fc46f6301203d077b5))
* **deps:** update rknightion/.github action to v1.25.21 ([#99](https://github.com/rknightion/grafana-cloud-org-insights/issues/99)) ([0ee4f7d](https://github.com/rknightion/grafana-cloud-org-insights/commit/0ee4f7d2bd84b2beda8644da65bfe0202d6aee42))
* **deps:** update rknightion/.github action to v1.25.22 ([#101](https://github.com/rknightion/grafana-cloud-org-insights/issues/101)) ([35cc92a](https://github.com/rknightion/grafana-cloud-org-insights/commit/35cc92a28390b4ec97a61d9dd8c19c6fc49f6352))
* **deps:** update rknightion/.github action to v1.25.24 ([#102](https://github.com/rknightion/grafana-cloud-org-insights/issues/102)) ([78adcd3](https://github.com/rknightion/grafana-cloud-org-insights/commit/78adcd3f6c6ab637c344e540b714e8029dd0fb3b))
* **deps:** update rknightion/.github action to v1.25.25 ([#106](https://github.com/rknightion/grafana-cloud-org-insights/issues/106)) ([5ea21c1](https://github.com/rknightion/grafana-cloud-org-insights/commit/5ea21c1d23714b337b4dbcc8aa24c6f088c6f0a7))
* **deps:** update rknightion/.github action to v1.25.26 ([#109](https://github.com/rknightion/grafana-cloud-org-insights/issues/109)) ([6644376](https://github.com/rknightion/grafana-cloud-org-insights/commit/6644376e1607d5b4de2fed320851a96464f9b352))
* **deps:** update rknightion/.github action to v1.25.27 ([#112](https://github.com/rknightion/grafana-cloud-org-insights/issues/112)) ([9d57239](https://github.com/rknightion/grafana-cloud-org-insights/commit/9d5723981f9e7dfc8ef296c250c61733aad99f47))
* **deps:** update rknightion/.github action to v1.25.28 ([#123](https://github.com/rknightion/grafana-cloud-org-insights/issues/123)) ([8b1f19a](https://github.com/rknightion/grafana-cloud-org-insights/commit/8b1f19afe035804e2ba27fcf87a12ff3aae8a0ff))
* **deps:** update rknightion/.github action to v1.25.29 ([#126](https://github.com/rknightion/grafana-cloud-org-insights/issues/126)) ([ecb217e](https://github.com/rknightion/grafana-cloud-org-insights/commit/ecb217ec6c63fd32aa86928866e29cfd7bba39df))
* **deps:** update rknightion/.github action to v1.25.30 ([#127](https://github.com/rknightion/grafana-cloud-org-insights/issues/127)) ([fe3bc3a](https://github.com/rknightion/grafana-cloud-org-insights/commit/fe3bc3ac0e9bb69092cb7e1360d6982fbb7547da))
* **deps:** update rknightion/.github action to v1.25.31 ([#133](https://github.com/rknightion/grafana-cloud-org-insights/issues/133)) ([2aa2afe](https://github.com/rknightion/grafana-cloud-org-insights/commit/2aa2afe942751544d56c93b076eccf67c9f98b0f))
* remove the retired fan-out/wave loop protocol ([50e0f88](https://github.com/rknightion/grafana-cloud-org-insights/commit/50e0f888d5de21fa647b352e5e8999bf683fdf03))

## [0.15.2](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.15.1...v0.15.2) (2026-10-15)

### Bug Fixes

* Send the owner-approved Loki pipeline-wrapper bypass header on explicit collector Loki reads while preserving authentication, instance guards and other signal requests.
* Reconcile AI model seat populations, retain declared nullable numeric column types, and improve dashboard interpretation, legends, navigation and collection context.

### Documentation

* Distinguish source-level Adaptive query suppression evidence from deployed Cloud forwarding and usage-recording proof.


## [0.15.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.15.0...v0.15.1) (2026-10-15)


### Bug Fixes

* build AI dashboards without unpublished optional history ([5ff4fb3](https://github.com/rknightion/grafana-cloud-org-insights/commit/5ff4fb3e124cdf2d4c7a03f3f659db5d7429551d))

## [0.15.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.14.0...v0.15.0) (2026-10-14)


### Features

* add aggregate AI cost model and observed monthly history ([041c9e7](https://github.com/rknightion/grafana-cloud-org-insights/commit/041c9e74cfece16337e0461e46b62fd57b5d78e7))


### Documentation

* close v0.14.0 rollout and retain exact remaining source gaps ([12a7d65](https://github.com/rknightion/grafana-cloud-org-insights/commit/12a7d6575e40661141f1e6f1b5d1a56c1363d71b))
* verify customer Operations visuals and accept prospective AI history ([c6cd02b](https://github.com/rknightion/grafana-cloud-org-insights/commit/c6cd02bf6b3031ec6221056f1e88cfc87fa81cc6))

## [0.14.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.13.6...v0.14.0) (2026-10-14)


### Features

* add witnessed Grafana ruler and Cloud Logs Export observations ([cb809db](https://github.com/rknightion/grafana-cloud-org-insights/commit/cb809db122aef9730910416a650770fe82ffd2a8))


### Bug Fixes

* batch healthy reader role verification after Admin cleanup ([7dbdf5f](https://github.com/rknightion/grafana-cloud-org-insights/commit/7dbdf5fb1875be6ec3fd4233324c4dc3dd431208))


### Documentation

* accept single dev labelling proof and resume customer rollout ([5387649](https://github.com/rknightion/grafana-cloud-org-insights/commit/5387649d9994b00e59cb9921dd742418838e51b1))
* close deployed Tempo empty-string compatibility repair ([bdfa8b7](https://github.com/rknightion/grafana-cloud-org-insights/commit/bdfa8b76fe7f47bba04164d03b175deec9227538))
* close validated customer rollout and dev capture shutdown ([ecdf7d0](https://github.com/rknightion/grafana-cloud-org-insights/commit/ecdf7d0819f4e2ca397706d1f2bdc3c42bade6d0))
* close verified labelling pillar and record revised capture acceptance ([d74292a](https://github.com/rknightion/grafana-cloud-org-insights/commit/d74292a57b5ff55888548a0825a8fcce8729303a))
* record applied customer library rollout and pending validation ([46c232b](https://github.com/rknightion/grafana-cloud-org-insights/commit/46c232b31723393e532c87352a135af09f4d4aba))
* record owner withdrawals and fresh feature-source research ([99f14bf](https://github.com/rknightion/grafana-cloud-org-insights/commit/99f14bf5697530aa35015db5045b70996f4f1e9b))
* record verified reader repairs and paused customer validation ([f286387](https://github.com/rknightion/grafana-cloud-org-insights/commit/f286387cba01afeab4a82489ec67b98dee4d3b6a))
* track large-estate reader propagation latency ([1c79d20](https://github.com/rknightion/grafana-cloud-org-insights/commit/1c79d2096c45f41ad70769aa886c4849812ec2c7))

## [0.13.6](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.13.5...v0.13.6) (2026-10-14)


### Bug Fixes

* accept omitted empty-string Tempo service names ([b8a2f95](https://github.com/rknightion/grafana-cloud-org-insights/commit/b8a2f95a0a3f2e3f4cca1369c931ff0a39005f58))


### Documentation

* record verified observer rollouts and natural capture hold ([23f7e22](https://github.com/rknightion/grafana-cloud-org-insights/commit/23f7e220ac31cb0f3e74f905f9fbb3f071b2aa2b))
* replace labelling stability wait with one fresh dev proof ([7dcf9ac](https://github.com/rknightion/grafana-cloud-org-insights/commit/7dcf9ac9c688e877b4545fd5f4caf7c42d25e6f9))


### Miscellaneous

* **deps:** update rknightion/.github action to v1.25.8 ([#74](https://github.com/rknightion/grafana-cloud-org-insights/issues/74)) ([bd44bff](https://github.com/rknightion/grafana-cloud-org-insights/commit/bd44bff26ba364e7ffb53e4cb4d4b22da5ed143e))

## [0.13.5](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.13.4...v0.13.5) (2026-10-14)


### Bug Fixes

* **dashboards:** preserve nullable evidence and UTC ages on Infinity ([9265365](https://github.com/rknightion/grafana-cloud-org-insights/commit/92653650ddf4eed555251bec7e8a7fcdd9f36982))

## [0.13.4](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.13.3...v0.13.4) (2026-10-14)


### Bug Fixes

* **observer:** bound acquisition to witnessed recording lifetime ([8e9afa3](https://github.com/rknightion/grafana-cloud-org-insights/commit/8e9afa30d63202ff538c1c4c9b358f68bf3d2e58))

## [0.13.3](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.13.2...v0.13.3) (2026-10-13)


### Bug Fixes

* parse bounded AWS CLI retry annotations in observer errors ([2019bdc](https://github.com/rknightion/grafana-cloud-org-insights/commit/2019bdc8e4bbfaee05ce029855262bc351649c63))


### Documentation

* **backlog:** align outcome acceptance with owner scope withdrawal ([637ecb0](https://github.com/rknightion/grafana-cloud-org-insights/commit/637ecb04d962f1f91aa352244e8f427c0699eebd))
* **backlog:** describe final bounded provenance scope ([a60b8ff](https://github.com/rknightion/grafana-cloud-org-insights/commit/a60b8ffac3f074d128867f5fcd439b9d1e64b403))
* **backlog:** record observer release and authentication resume point ([38b9758](https://github.com/rknightion/grafana-cloud-org-insights/commit/38b97582ec161ced293b3fa1f96d59ccf61c7307))
* **backlog:** retire owner-withdrawn membership proof requirement ([0f2ad3e](https://github.com/rknightion/grafana-cloud-org-insights/commit/0f2ad3ed903dd421776b6cc17312dd8827f3cda5))
* record owner scope for bounded outcome observation ([21d1b6f](https://github.com/rknightion/grafana-cloud-org-insights/commit/21d1b6f83598a87bddc983f2bf5f03105149f1e9))

## [0.13.2](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.13.1...v0.13.2) (2026-10-13)


### Bug Fixes

* exclude private observer records before log forwarding ([dbfff48](https://github.com/rknightion/grafana-cloud-org-insights/commit/dbfff4847ac9605fb8c01ba59dc6939d6c5a3c7b))


### Documentation

* **backlog:** close verified Container Insights preservation ([1405951](https://github.com/rknightion/grafana-cloud-org-insights/commit/1405951e32e32383c9fa4fa88a64a06f2c8bffd2))
* **backlog:** record verified Adaptive rollout and preserved prerequisite ([c8e554b](https://github.com/rknightion/grafana-cloud-org-insights/commit/c8e554b962d7b32594357b593a87682dd807ad31))

## [0.13.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.13.0...v0.13.1) (2026-10-13)


### Bug Fixes

* **terraform:** preserve explicit Container Insights capture policy ([6394c19](https://github.com/rknightion/grafana-cloud-org-insights/commit/6394c19f5cb69bf82b9362284f69398b19cbaaa6))

## [0.13.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.12.1...v0.13.0) (2026-10-13)


### Features

* add default-off outcome evidence and suppress Adaptive query usage ([778dcd4](https://github.com/rknightion/grafana-cloud-org-insights/commit/778dcd4794802cf63763ae07d6d31d8694069207))


### Documentation

* reconcile billing evidence and remaining backlog contracts ([d4f2e0e](https://github.com/rknightion/grafana-cloud-org-insights/commit/d4f2e0ef0f20f4dcf31c93fa7889a16f96728931))


### Miscellaneous

* **backlog:** record reviewed outcome observer design boundary ([f81a0bc](https://github.com/rknightion/grafana-cloud-org-insights/commit/f81a0bc940a700b3190944744b881cb5f950b77f))
* **backlog:** retain Adaptive Telemetry source leads ([f8ca54f](https://github.com/rknightion/grafana-cloud-org-insights/commit/f8ca54f44ee3b7a33188719fec0b01e547839d31))
* **backlog:** track Adaptive Telemetry read suppression ([9ab0246](https://github.com/rknightion/grafana-cloud-org-insights/commit/9ab024620227016697b351b8b396ff9f8b8ddda8))

## [0.12.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.12.0...v0.12.1) (2026-10-13)


### Bug Fixes

* **dashboards:** add identity-safe finding drilldowns ([70c1c43](https://github.com/rknightion/grafana-cloud-org-insights/commit/70c1c439537cc63754ec2d34337f610637e22aa7))
* **dashboards:** complete field ownership and preserve retention identities ([7b282d0](https://github.com/rknightion/grafana-cloud-org-insights/commit/7b282d089eb8bb9c2551b430a18537579c532cd7))


### Miscellaneous

* **backlog:** finalize loop25 release and bounded evidence dispositions ([c6783e3](https://github.com/rknightion/grafana-cloud-org-insights/commit/c6783e3409d673649cfa21cd0508cf2a2c124604))

## [0.12.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.11.0...v0.12.0) (2026-10-13)


### Features

* **dashboards:** consolidate approved registers without losing fields or context ([ef164dd](https://github.com/rknightion/grafana-cloud-org-insights/commit/ef164dd157f682e752dab17b7153caf6ab41ee55))
* **dashboards:** disclose optional view states without querying known absence ([4494661](https://github.com/rknightion/grafana-cloud-org-insights/commit/44946614bc186755e37697d3a6ba2ba6f9ada254))
* **dashboards:** expose retained view metadata without inventing current inventory ([b395420](https://github.com/rknightion/grafana-cloud-org-insights/commit/b39542087618ae83078f82cc2d0ca2ffb2acdcd4))
* **labelling:** evaluate witnessed Loki OTLP promotion with isolated retention parsing ([7804fd9](https://github.com/rknightion/grafana-cloud-org-insights/commit/7804fd9a92db91b9b1f0070ae7d40771e96cc062))
* **provenance:** retain private accepted-view evidence without weakening publication ([4d203b8](https://github.com/rknightion/grafana-cloud-org-insights/commit/4d203b8d79e1f5334cd80894239fccfd0861e9b7))


### Bug Fixes

* **ci:** consume stable OCI version labels from shared workflows v1.25.7 ([b704880](https://github.com/rknightion/grafana-cloud-org-insights/commit/b7048803759e634b52547c60252b21528ca021cb))
* **dashboards:** preserve unknown product units in raw billing observations ([58aebb9](https://github.com/rknightion/grafana-cloud-org-insights/commit/58aebb9a7ff28853a21b24922b6d9967ef2fd264))
* **dashboards:** qualify unsupported actor and outcome attribution ([f95d03f](https://github.com/rknightion/grafana-cloud-org-insights/commit/f95d03f88fbb8852354831531f721d2d6c60b3eb))
* **dashboards:** separate endpoint rankings and absolute maturity colours ([5fddabd](https://github.com/rknightion/grafana-cloud-org-insights/commit/5fddabdf7224219ba348d64248bf9be384b45baf))
* **dashboards:** withhold unmatched OnCall acknowledgement shares ([4310826](https://github.com/rknightion/grafana-cloud-org-insights/commit/4310826aabb10f4c78e56f58e73611aa2fc0ea25))
* **image:** use pinned minimal glibc Python runtime for clean security gate ([c8ce783](https://github.com/rknightion/grafana-cloud-org-insights/commit/c8ce7834200a09fef30c0b95767748ca4eae2a81))


### Documentation

* **backlog:** accept attribution fidelity and admit endpoint-ranking contract ([58b4d80](https://github.com/rknightion/grafana-cloud-org-insights/commit/58b4d8074c953f2559902111abb6ccffda363337))
* **backlog:** accept bounded Loki label-policy parsing and retention proof ([03bafbc](https://github.com/rknightion/grafana-cloud-org-insights/commit/03bafbcfc3143e08d5833dd9cc12e670814a796b))
* **backlog:** accept conservative view metadata and admit attribution qualifiers ([f4f6130](https://github.com/rknightion/grafana-cloud-org-insights/commit/f4f6130d5b4568b7a7b2f4d239488c575b7b8e2b))
* **backlog:** accept endpoint and colour proof and admit optional-view states ([eaaa18e](https://github.com/rknightion/grafana-cloud-org-insights/commit/eaaa18e3b91f6776db73fa113b3aa2c31db48bea))
* **backlog:** accept layout and deadline proof repair and admit field ownership ([caf0431](https://github.com/rknightion/grafana-cloud-org-insights/commit/caf04314cf1da919f520ef9941f615daf9e39c4c))
* **backlog:** accept optional states and admit approved layout consolidation ([14a06fd](https://github.com/rknightion/grafana-cloud-org-insights/commit/14a06fd98f8ed14c32976981748737c973fb4083))
* **backlog:** accept qualified OnCall counts and admit raw-unit dashboard build ([fda0180](https://github.com/rknightion/grafana-cloud-org-insights/commit/fda0180a8d67a73593fa58c2dc342af20ad4b534))
* **backlog:** accept raw-unit display contract and admit metadata-only build ([c4c2e9c](https://github.com/rknightion/grafana-cloud-org-insights/commit/c4c2e9cabbb9e43e4040f451bdebb84da9b8d994))
* **backlog:** bind OCI progress and failed image-security publication evidence ([82040b1](https://github.com/rknightion/grafana-cloud-org-insights/commit/82040b169a0a2e5a9de1f412fcf47f3641bb1f7f))
* **backlog:** bound preliminary dev view evidence to its scan population ([3854927](https://github.com/rknightion/grafana-cloud-org-insights/commit/3854927f168845f2bb53d0ae79f7011cb20cc4dc))
* **backlog:** capture owner-scoped current-estate and view-provenance gap ([2f5695c](https://github.com/rknightion/grafana-cloud-org-insights/commit/2f5695c54162294f76f86e247a6b396d9a45309d))
* **backlog:** close the qualified feature-footprint parent after dev proof ([239a08c](https://github.com/rknightion/grafana-cloud-org-insights/commit/239a08c56e15f56af988e41efa8ebecc22e094e8))
* **backlog:** own composed RPC body-phase proof repair without relaxing bounds ([4b51736](https://github.com/rknightion/grafana-cloud-org-insights/commit/4b517360662a9e72d44ffae805694915f79b2473))
* **backlog:** park monthly AI model on missing source witnesses with bounded design ([7a831b4](https://github.com/rknightion/grafana-cloud-org-insights/commit/7a831b4b7e49151c85b226eed668d3d1fcb1631e))
* **backlog:** park stable artifact proof on expired image-security exceptions ([10710c1](https://github.com/rknightion/grafana-cloud-org-insights/commit/10710c10003fab504a7a4f7171963ef03d8fedfb))
* **backlog:** preserve rejected ownership candidate and name serial proof blockers ([3d0be51](https://github.com/rknightion/grafana-cloud-org-insights/commit/3d0be51fc2d253f63c17ed757f71077ccd245ef4))
* **backlog:** qualify historical stability proof and view contract ([c03e0e3](https://github.com/rknightion/grafana-cloud-org-insights/commit/c03e0e37f184329c1c95096e546b46251653950c))
* **backlog:** record bounded loop23 builds and live evidence blockers ([ee6a289](https://github.com/rknightion/grafana-cloud-org-insights/commit/ee6a289e526310bc94a1f221af75212a4dd92b01))
* **backlog:** retain final raw-unit candidate and exact attempt accounting ([7c09990](https://github.com/rknightion/grafana-cloud-org-insights/commit/7c099907393e368244b9744c8efc8a6037e97dd0))
* **backlog:** retain reviewed shared image-label candidate identity ([4fc0bcf](https://github.com/rknightion/grafana-cloud-org-insights/commit/4fc0bcf6b3aeba5811e74d435d511d48c62531e7))
* close natural consumer verification and record rollout blockers ([0f9c1ee](https://github.com/rknightion/grafana-cloud-org-insights/commit/0f9c1ee8a9382525e12fe7c082f224dca71a7e9e))
* close the bounded Pillar J discovery documentation outcome ([1addf94](https://github.com/rknightion/grafana-cloud-org-insights/commit/1addf94c54aea8e6d1b80cfc992289a302a0a55a))
* **loop:** add shared-release actor, required-gate and lane-evidence traps ([1fc2f2d](https://github.com/rknightion/grafana-cloud-org-insights/commit/1fc2f2d556ecae9afb99058f878c8d55b785a153))
* **loop:** give every watcher the 1500 s deadline and resolve landed SHAs with git ([6cce6a6](https://github.com/rknightion/grafana-cloud-org-insights/commit/6cce6a68a8ce0899e4fbdd61e0e78718da9d234d))
* **loop:** record loop22 infra traps; close owner-ruled tracker tasks ([a3c5e1d](https://github.com/rknightion/grafana-cloud-org-insights/commit/a3c5e1d7510ba62d850b4f108662924c6e86352d))
* publish canonical agent documents ([7347630](https://github.com/rknightion/grafana-cloud-org-insights/commit/7347630f8f9584d861c69dde592cbf95d57cfc48))
* record exact public showback contracts and their remaining gaps ([562c264](https://github.com/rknightion/grafana-cloud-org-insights/commit/562c264b52a5d132aeba4e4a34750e087aaf787a))


### Miscellaneous

* **backlog:** admit bounded loop24 research work ([080c32d](https://github.com/rknightion/grafana-cloud-org-insights/commit/080c32dbb1459a01832415ece1d78d03bb1d9faf))
* **backlog:** admit loop25 scoped work and record required follow-ups ([3d31536](https://github.com/rknightion/grafana-cloud-org-insights/commit/3d315362ec85e05836967a006bafad9150eaf4d1))
* **backlog:** apply the owner-selected Pillar J documentation criterion ([580ca11](https://github.com/rknightion/grafana-cloud-org-insights/commit/580ca1181794f4b7f625895e522a1f4ed14ac663))
* **backlog:** archive Incident and k6 under final witness ruling ([6bc17e1](https://github.com/rknightion/grafana-cloud-org-insights/commit/6bc17e11e4199983955779c0860832a248bb9cc9))
* **backlog:** finish the public monetary contract research ([4893e06](https://github.com/rknightion/grafana-cloud-org-insights/commit/4893e0625316b1087ce9facd16bb6cbd56185143))
* **backlog:** finish the reviewed discovery documentation and identity plan ([253bba3](https://github.com/rknightion/grafana-cloud-org-insights/commit/253bba37a34290e8a42fb8d0b659d6cdf7119776))
* **backlog:** record bounded seat health and display resume packets ([d4662f3](https://github.com/rknightion/grafana-cloud-org-insights/commit/d4662f3ecda538f5830fd754b1f934e24e9101e2))
* **backlog:** record Loki ratio and reachable exemptions decision packets ([da40892](https://github.com/rknightion/grafana-cloud-org-insights/commit/da40892016c603714c42b6546bf4d3b12c72316d))
* **backlog:** record loop25 witnesses, review and provenance blocker ([32b24de](https://github.com/rknightion/grafana-cloud-org-insights/commit/32b24deacfe47ac1e8b4bb63d9e956cb4df85deb))
* **backlog:** record reviewed customer identity migration plan ([7c6cd5a](https://github.com/rknightion/grafana-cloud-org-insights/commit/7c6cd5af9957a80b628001d569e911a3177e7fef))
* **backlog:** record reviewed provenance evidence decision draft ([e3c5c52](https://github.com/rknightion/grafana-cloud-org-insights/commit/e3c5c529cb05a287b69c1b83ff1376d380c86882))
* **backlog:** record stopped capture, baseline and accepted provenance proof ([04f8c17](https://github.com/rknightion/grafana-cloud-org-insights/commit/04f8c17cedb6a63f289da09f8095a693920328ef))
* **backlog:** retain natural convergence evidence blocker ([b42fc96](https://github.com/rknightion/grafana-cloud-org-insights/commit/b42fc9684bbef5c6bb09aa6381f4522c199cfd07))
* **backlog:** retire the Loki labels-per-stream ratio extension ([9557c4f](https://github.com/rknightion/grafana-cloud-org-insights/commit/9557c4f5ea91428c51542be728a305922643f508))
* **backlog:** track the org-wide AI token cost model ([b41e774](https://github.com/rknightion/grafana-cloud-org-insights/commit/b41e77455000f86755cdc537c88941fc0ae7411c))
* **deps:** update dependency python to 3.15 ([#64](https://github.com/rknightion/grafana-cloud-org-insights/issues/64)) ([3d092d1](https://github.com/rknightion/grafana-cloud-org-insights/commit/3d092d157b19d2be7c5e7cc6c8e61614c45b8132))
* **deps:** update python docker tag to v3.15 ([#65](https://github.com/rknightion/grafana-cloud-org-insights/issues/65)) ([ca06366](https://github.com/rknightion/grafana-cloud-org-insights/commit/ca06366bb9ee03ad1d5cd4fdebc21a866a280e11))

## [0.11.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.10.0...v0.11.0) (2026-10-09)


### Features

* add default-off bounded Loki producer volume source ([9d34538](https://github.com/rknightion/grafana-cloud-org-insights/commit/9d3453879a84d9be24f94b0f2c0859745a4eee7a))
* add default-off count-only alerting rule inventory source ([0dddad5](https://github.com/rknightion/grafana-cloud-org-insights/commit/0dddad5366db85613f0b0bb4ecc19ac060d3e2bc))
* cross-link labelling to existing cardinality findings ([fd6d215](https://github.com/rknightion/grafana-cloud-org-insights/commit/fd6d2150f1f3b60a447202d30e1a692bbb57fa78))
* expose qualified database and host reporting footprints ([b5f703e](https://github.com/rknightion/grafana-cloud-org-insights/commit/b5f703ed1f1e126677e833fe9ca8a2cd9b940fa1))
* wire default-off producer and rule inventory views ([b2b6477](https://github.com/rknightion/grafana-cloud-org-insights/commit/b2b6477a429a4a7753e43456236e9b4b825e264d))


### Miscellaneous

* **backlog:** adopt loop20 bounded feature and cross-link decisions ([4760805](https://github.com/rknightion/grafana-cloud-org-insights/commit/476080572152abebc6acd4d5c1bbe24866b1cc51))
* **backlog:** close bounded sources and labelling cross-links ([0764cd8](https://github.com/rknightion/grafana-cloud-org-insights/commit/0764cd8f2c965821ee1d248b9eb0347150f973ac))
* **backlog:** record qualified footprint integration proof ([8939129](https://github.com/rknightion/grafana-cloud-org-insights/commit/89391293a3bd79625d4d4f7bb3128f914e6622e5))
* **backlog:** record v0.10.0 dev and customer convergence rollout ([888baab](https://github.com/rknightion/grafana-cloud-org-insights/commit/888baabe6632cb759a4204295579d8fc77463dc5))
* **backlog:** track composed DNS proof setup repair ([a8a08ee](https://github.com/rknightion/grafana-cloud-org-insights/commit/a8a08eebe3fd6ccfec24581d8d1c957cda4ac19c))
* **deps:** update python:3.14-slim docker digest to a2b82f3 ([#61](https://github.com/rknightion/grafana-cloud-org-insights/issues/61)) ([58fcda2](https://github.com/rknightion/grafana-cloud-org-insights/commit/58fcda2eff88290d16babfc867ec35f1b4142ea3))

## [0.10.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.9.1...v0.10.0) (2026-10-08)


### ⚠ BREAKING CHANGES

* **maturity:** replace cardinality_discipline with the labelling score

### Features

* **consumer:** manifest-driven module input and default omission ([a97b0d4](https://github.com/rknightion/grafana-cloud-org-insights/commit/a97b0d4a6bb4302d6f9760f5c44021d345603a4e))
* **maturity:** replace cardinality_discipline with the labelling score ([317465c](https://github.com/rknightion/grafana-cloud-org-insights/commit/317465c31dba27c1e9bfc907a1a792be55759257))
* **terraform:** manage an adopted bucket's configuration on request ([7ba5172](https://github.com/rknightion/grafana-cloud-org-insights/commit/7ba51722dd2ece1bec456e63826d600f3f624cdf))


### Miscellaneous

* **backlog:** close customer labelling rollout and Synthetic coverage proof ([16795b1](https://github.com/rknightion/grafana-cloud-org-insights/commit/16795b10b232a66f8755225c168c889971cb9168))
* **backlog:** record consumer convergence and identity migration plan ([d680349](https://github.com/rknightion/grafana-cloud-org-insights/commit/d680349b008e987f243864eaf9528fdcad246f4e))
* **backlog:** record customer dashboard republish at v0.9.1 ([cace704](https://github.com/rknightion/grafana-cloud-org-insights/commit/cace704d9309a2bfb95992694c0732a3856eadac))
* **backlog:** record loop19 dev labelling proof and maturity landing ([de42ea4](https://github.com/rknightion/grafana-cloud-org-insights/commit/de42ea42b3c762273f5de21bffb254a38620a7e8))

## [0.9.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.9.0...v0.9.1) (2026-10-08)


### Bug Fixes

* **label-inventory:** treat Loki exact {"status":"success"} labels body as empty ([7b72bb5](https://github.com/rknightion/grafana-cloud-org-insights/commit/7b72bb56b0b5c574e1721edbf6a6f2b522ec3383))


### Miscellaneous

* **backlog:** record dev reader restoration ([1d24be8](https://github.com/rknightion/grafana-cloud-org-insights/commit/1d24be868475c57d99ec7e68b679295e09643c7a))

## [0.9.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.8.4...v0.9.0) (2026-10-08)


### Features

* expose existing estate and contact channel view fields ([72e089f](https://github.com/rknightion/grafana-cloud-org-insights/commit/72e089feaf2ffda9c2b24b92b38390e96ad33fe3))


### Bug Fixes

* reject stale carry before projecting legacy labels ([d60ed41](https://github.com/rknightion/grafana-cloud-org-insights/commit/d60ed418144d47ba5b965724e563f79120c187cf))


### Documentation

* close freshness-first carry proof ([a12f963](https://github.com/rknightion/grafana-cloud-org-insights/commit/a12f963c2a5e9a86d1320a1c513d12a0dad72ee7))
* close operator-use view field proof ([ce971ad](https://github.com/rknightion/grafana-cloud-org-insights/commit/ce971ad67646ef7706a622d11165af26a590ae49))
* park live chain on missing dev reader authority ([4131039](https://github.com/rknightion/grafana-cloud-org-insights/commit/4131039576bda7d6934fe95fd3d7974618f500cd))
* record loop18 release and proof boundaries ([b954a82](https://github.com/rknightion/grafana-cloud-org-insights/commit/b954a82c5e38dd55601ad675bacf90630d5103ac))
* retain converged dev configuration after failed live proof ([f86f423](https://github.com/rknightion/grafana-cloud-org-insights/commit/f86f42304f5d70c4436c1fa59366bd7d785eb862))

## [0.8.4](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.8.3...v0.8.4) (2026-10-08)


### Bug Fixes

* bound open metric labels at publication ([026db25](https://github.com/rknightion/grafana-cloud-org-insights/commit/026db25ef95fa136bd125b852981ba32f1ac365c))


### Documentation

* park live proof after bounded AWS auth hold ([d7812b6](https://github.com/rknightion/grafana-cloud-org-insights/commit/d7812b67bc59588d112b15297e6a374b406c9980))
* record bounded publication proofs and carry follow-up ([8c4bd61](https://github.com/rknightion/grafana-cloud-org-insights/commit/8c4bd616fcbbcc54a8db1418b0dd5d31b6ab46a6))

## [0.8.3](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.8.2...v0.8.3) (2026-10-07)


### Bug Fixes

* isolate label inventory floor and guard side writes ([ee4bdcc](https://github.com/rknightion/grafana-cloud-org-insights/commit/ee4bdcc68d118a056581fccf30f81aa270c3695b))


### Documentation

* record accepted Synthetic bound and loop live-proof status ([137cf01](https://github.com/rknightion/grafana-cloud-org-insights/commit/137cf01493d4bdff46d76e5c7a8374939c1aa300))
* record rollout acceptance and conditional labelling parks ([0655572](https://github.com/rknightion/grafana-cloud-org-insights/commit/0655572685a3e55269ce27ced3fe381e0e7d1934))
* retain failed labelling proof and measured dev evidence ([60ce5ea](https://github.com/rknightion/grafana-cloud-org-insights/commit/60ce5ea6b0a40ab3313a36436968fbf0f3ebeaa8))

## [0.8.2](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.8.1...v0.8.2) (2026-10-07)


### Documentation

* record blocked live acceptance and runtime-domain work ([4ff6484](https://github.com/rknightion/grafana-cloud-org-insights/commit/4ff6484bb43b06bd87b1fcff4d1efa829c0a8901))
* record guarded Synthetic reads and remaining label-domain risk ([2823e00](https://github.com/rknightion/grafana-cloud-org-insights/commit/2823e00ce2983ab6a4d78307fd56ecf26f4b03d2))
* record runtime-domain acceptance and retained proof limits ([dc048c1](https://github.com/rknightion/grafana-cloud-org-insights/commit/dc048c11945d60019ca28234d94495264340aa8d))
* record the no-em-dashes scan trap and the Synthetic oversize disposition ([aa89baa](https://github.com/rknightion/grafana-cloud-org-insights/commit/aa89baa6c45c05f5a7873df0d90546fff6ddd80e))

## [0.8.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.8.0...v0.8.1) (2026-10-07)


### Bug Fixes

* distinguish disabled opt-in inputs from unavailable reads ([56d5f24](https://github.com/rknightion/grafana-cloud-org-insights/commit/56d5f24f5c6067d135784331c51296d3fcf81f9f))


### Documentation

* park dev labelling proof after bounded auth hold ([33954ad](https://github.com/rknightion/grafana-cloud-org-insights/commit/33954adc6af21823ba02cc3f3fee97e3917fe4f9))
* record signed labelling release and held dev proof ([c7812ef](https://github.com/rknightion/grafana-cloud-org-insights/commit/c7812ef48c3a9527d229aeef684e3d370afa93f1))

## [0.8.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.7.1...v0.8.0) (2026-10-07)


### Features

* add bounded private label inventory with strict response framing ([b9c459d](https://github.com/rknightion/grafana-cloud-org-insights/commit/b9c459d11675c10d5b790c5d45bf9053ce9b3a4d))
* add bounded private labelling pillar with dashboard and default-off policy wiring ([8649e30](https://github.com/rknightion/grafana-cloud-org-insights/commit/8649e30273ccd5b9d57c04247f8020443c2779e6))
* add bounded Tempo intrinsic name count and shape reductions ([df3b9b5](https://github.com/rknightion/grafana-cloud-org-insights/commit/df3b9b5f3ce3c558602056fd533c436f57f34ffe))
* add conservative selected Loki stream label reductions ([d71035b](https://github.com/rknightion/grafana-cloud-org-insights/commit/d71035b66ba0f25a951a26b1e567834257895363))
* add deterministic labelling catalogue and bounded evaluator seam ([c04ce60](https://github.com/rknightion/grafana-cloud-org-insights/commit/c04ce607ed94eaff786f054b3513dba790f54ff1))
* extend bounded label inventory with Mimir numeric series reductions ([113bb15](https://github.com/rknightion/grafana-cloud-org-insights/commit/113bb15f496c99ff0b9bf776204bcc000605579e))


### Bug Fixes

* preserve full research body when appending source verification ([87dd266](https://github.com/rknightion/grafana-cloud-org-insights/commit/87dd2662559ac72890639e8055cf480c340c137e))
* reject skipped and missing required CI leaves ([dff0803](https://github.com/rknightion/grafana-cloud-org-insights/commit/dff0803816f0d615d7407c40050fb49387be2c67))
* verify authored Infinity metadata selectors without false row-only rejection ([9161424](https://github.com/rknightion/grafana-cloud-org-insights/commit/9161424048b5446983739ee9d90b01eaa85e4709))


### Documentation

* accept gated labelling core and stage Mimir extension ([1ca2c11](https://github.com/rknightion/grafana-cloud-org-insights/commit/1ca2c1195d4494e56aa262af253a5018442537d2))
* accept gated Mimir extension and stage Loki stream extension ([a00ffc9](https://github.com/rknightion/grafana-cloud-org-insights/commit/a00ffc99a1dac36d092235a22edcc652bbc7b834))
* accept gated Tempo span count and shape half ([62947b5](https://github.com/rknightion/grafana-cloud-org-insights/commit/62947b5afcc5bc039c5b6803882532c167837a1b))
* accept initial gates and start catalogue and Mimir witness ([4880edb](https://github.com/rknightion/grafana-cloud-org-insights/commit/4880edb10387aa73c7dbebcec9f3a178e8cec2cb))
* accept labelling witnesses and start bounded inventory source ([35fef6e](https://github.com/rknightion/grafana-cloud-org-insights/commit/35fef6e45f631aae1ee6542d218ffe00ae419582))
* accept source and publisher repair and stage labelling composition ([84f2228](https://github.com/rknightion/grafana-cloud-org-insights/commit/84f222835a43c500d73f9986140f12d2fbf129f3))
* distinguish collector memory from test and reservation evidence ([135cfd5](https://github.com/rknightion/grafana-cloud-org-insights/commit/135cfd56971e4e3bfe3a91c0aab1b840501d5ec5))
* record CI aggregate execution plan ([9fb033b](https://github.com/rknightion/grafana-cloud-org-insights/commit/9fb033bdfff72765188b5427469e786005292438))
* record dated catalogue source verification and provenance caveats ([adc1cc6](https://github.com/rknightion/grafana-cloud-org-insights/commit/adc1cc6d78d400e6f1c62ad13329e9bd3a81ba2c))
* record dev reader and qualified-total proof and publisher repair ([bc3f923](https://github.com/rknightion/grafana-cloud-org-insights/commit/bc3f9239444d245ea3ad44dc5ebd403643a75ec9))
* record labelling retention and witness-first route decisions ([e7aacdb](https://github.com/rknightion/grafana-cloud-org-insights/commit/e7aacdbeabb156fc33c9fd4ceabdb40de06eefb6))
* record witnessed labelling routes and unavailable configuration surfaces ([072121c](https://github.com/rknightion/grafana-cloud-org-insights/commit/072121c426ea32590b7c09fa3bd7d8909e183a73))
* retain unsupported Loki policies and stage witnessed Tempo inspection ([5626193](https://github.com/rknightion/grafana-cloud-org-insights/commit/5626193a00e35c678c1b24cb302040e8cf60a7d4))
* start Loki shape and applied-limits witnesses ([21fdf90](https://github.com/rknightion/grafana-cloud-org-insights/commit/21fdf902b31b223ccdc305978c494db6e0235102))
* start witness-first Tempo name and overrides reads ([0474588](https://github.com/rknightion/grafana-cloud-org-insights/commit/0474588fca844ace7a6ca32323461a4b80b0e487))

## [0.7.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.7.0...v0.7.1) (2026-10-06)


### Bug Fixes

* show stack legends on backend observation trends ([9a002e8](https://github.com/rknightion/grafana-cloud-org-insights/commit/9a002e8368300310454634555323ed37c612eac2))


### Documentation

* **backlog:** accept capability rows and activate honest dashboard wording ([ef8f95b](https://github.com/rknightion/grafana-cloud-org-insights/commit/ef8f95b59723c81bb4d54d01a899edb3854a63e8))
* **backlog:** accept dashboard-name repair and activate showback ([a96e20a](https://github.com/rknightion/grafana-cloud-org-insights/commit/a96e20a359bdd2562292243f0945c4661ceba936))
* **backlog:** accept honest wording and activate publication-gap integrity ([0312759](https://github.com/rknightion/grafana-cloud-org-insights/commit/0312759c4d44690afd419133652a62a4ee46f0fb))
* **backlog:** accept publication-gap integrity and activate scope labels ([75708b1](https://github.com/rknightion/grafana-cloud-org-insights/commit/75708b108aa7d0aeae277803e34275af0965e3ed))
* **backlog:** accept repaired scope and activate final dashboard coverage gate ([c1c9a4e](https://github.com/rknightion/grafana-cloud-org-insights/commit/c1c9a4eb23279c873ba19b89acb532fedbb6e1bb))
* **backlog:** give exact dashboard coverage debts explicit owners ([e5639b6](https://github.com/rknightion/grafana-cloud-org-insights/commit/e5639b6221787769cd70cb0d4ed86d743b74395a))
* **backlog:** park unproven showback semantics and release independent cost context ([3dea900](https://github.com/rknightion/grafana-cloud-org-insights/commit/3dea900d5a829eb0948f17bbfdb9a0a6aa851376))
* **backlog:** plan the labelling best-practice pillar (GCI-0119, doc-0008) ([ff87c0c](https://github.com/rknightion/grafana-cloud-org-insights/commit/ff87c0c395e2189fdcf7c3f1569f6974a23ce181))
* **backlog:** qualify partial cost context and activate independent Operations health ([fad4c93](https://github.com/rknightion/grafana-cloud-org-insights/commit/fad4c93c5b541c5fbf5b14b158deb7d8758f3ea8))
* **backlog:** qualify partial health proof and activate independent adoption rows ([fa3344e](https://github.com/rknightion/grafana-cloud-org-insights/commit/fa3344edbd341e7df7fd8baee091621faef53e20))
* **backlog:** record exact showback contract research ([17a03f0](https://github.com/rknightion/grafana-cloud-org-insights/commit/17a03f0550d23e477725eac5b3ee3ba28c510966))
* **backlog:** record repair acceptance and release readback gaps ([2a1f9ed](https://github.com/rknightion/grafana-cloud-org-insights/commit/2a1f9ed595d0be62d2be65c5c59b590fea40e363))
* record exact AWS empty response and shared future-skew contracts ([9da34ba](https://github.com/rknightion/grafana-cloud-org-insights/commit/9da34ba0e938eb4dffa28260b1091bac1671f591))

## [0.7.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.6.0...v0.7.0) (2026-10-06)


### Features

* add qualified product footprint adoption rows ([ed5d417](https://github.com/rknightion/grafana-cloud-org-insights/commit/ed5d417714df3e104600fb2c4a0ba4e31cd96a38))
* **ai:** consume independent org users and live-stack Agent rate reporting ([74aa1b4](https://github.com/rknightion/grafana-cloud-org-insights/commit/74aa1b494ee4400e5dab935f38ba983f4a9fbb3a))
* count IRM alert groups from stats ([9c04eea](https://github.com/rknightion/grafana-cloud-org-insights/commit/9c04eeaddccec8b2895f6786bd2650df0c8d566d))
* count library panels with verified folder coverage ([cbe06f5](https://github.com/rknightion/grafana-cloud-org-insights/commit/cbe06f51a7fc1adf0066ba5baccd5e261dbbfea7))
* gather bounded feature-footprint observations for composition ([fead8c7](https://github.com/rknightion/grafana-cloud-org-insights/commit/fead8c741731399f1490a7e088a10bbba1770569))
* **playlists:** add default-off configured playlist counts ([af309ea](https://github.com/rknightion/grafana-cloud-org-insights/commit/af309ea2f1565c0b7499fe382a3c833a84be9f2e))
* wire default-off count-only library panel publication ([eb0a44e](https://github.com/rknightion/grafana-cloud-org-insights/commit/eb0a44e48b217759286f2010fceba92cd5c1d1fa))


### Bug Fixes

* admit witnessed complete-empty AWS accounts response ([9a76608](https://github.com/rknightion/grafana-cloud-org-insights/commit/9a76608afdf7aba22e7891b238e7ffe3af6cf1c0))
* admit witnessed PDC pagination metadata without guessing AWS null counts ([bbb9668](https://github.com/rknightion/grafana-cloud-org-insights/commit/bbb9668dd89b5733d6817b6cfb1fdaaf1d05cb57))
* **ai:** expose unavailable org usage boundaries without fabricated adoption ([69d0754](https://github.com/rknightion/grafana-cloud-org-insights/commit/69d0754f9a3ad3ca1e9ec2f1cb1ab7f821b99976))
* **ai:** preserve Agent view on unknown inventory and label query window ([7058365](https://github.com/rknightion/grafana-cloud-org-insights/commit/7058365234be33205e33a55e27efc03e9ffbe06c))
* remove unverified provisioner clock from Assistant hint ([d4a7003](https://github.com/rknightion/grafana-cloud-org-insights/commit/d4a700353c0fc83e9d4c6c5c5a9807421d0236bf))
* serialize each reader permission pair once ([f109c5f](https://github.com/rknightion/grafana-cloud-org-insights/commit/f109c5f0dab33701e41c9fba3c318bd6351e5854))
* withhold maturity adoption when pending counts are unknown ([bddc51b](https://github.com/rknightion/grafana-cloud-org-insights/commit/bddc51b83bf8e05087a57fda94103e931803c124))


### Documentation

* add gate-time trap to LOOP.md and record loop13 owner decisions ([ecf99b1](https://github.com/rknightion/grafana-cloud-org-insights/commit/ecf99b1678955f66eb5153fbb40aa9aa9de628d9))
* **agents:** drop stale history, cached facts and restated global rules ([7bd871c](https://github.com/rknightion/grafana-cloud-org-insights/commit/7bd871c65961c5cb920026eeeb5d24ee190ce6bc))
* **backlog:** accept configured playlist reader ([9beca23](https://github.com/rknightion/grafana-cloud-org-insights/commit/9beca232ed6845bb4fc987519a7421282a2a632b))
* **backlog:** accept exact-status segment coverage repair ([b364aab](https://github.com/rknightion/grafana-cloud-org-insights/commit/b364aabbf506b49dcfb5e1539cd2fcbea8fe44fd))
* **backlog:** accept projected IRM alert-group counts ([b70f16b](https://github.com/rknightion/grafana-cloud-org-insights/commit/b70f16b5e1e4d0a14e8811a2f7b9923aa4388423))
* **backlog:** record final segment discovery repair allowance ([c72e975](https://github.com/rknightion/grafana-cloud-org-insights/commit/c72e9755e248ac78e070abd5c476abf1b53800ad))
* **backlog:** record loop13 execution ownership ([0ffb217](https://github.com/rknightion/grafana-cloud-org-insights/commit/0ffb2176f7c10af370a1ae48d213db2b371f9238))
* **backlog:** reopen segment coverage on partial enumeration ([08698a2](https://github.com/rknightion/grafana-cloud-org-insights/commit/08698a25f9651850f0dbf765937356d7c16e39ac))
* close AI reporting and record exact volume limitation ([ae2a56b](https://github.com/rknightion/grafana-cloud-org-insights/commit/ae2a56bb3c075138c35e28dd309b6f5788d6611d))
* close library proofs and retain scoped footprint follow-ups ([e343e85](https://github.com/rknightion/grafana-cloud-org-insights/commit/e343e857d460defbb07c4e944e5644b3e8fb59b9))
* close neutral credential hint proof and retain freshness scope ([77cfe22](https://github.com/rknightion/grafana-cloud-org-insights/commit/77cfe22ab828d3804d19beda35644346384b0662))
* close qualified adoption rows with exhaustive proof ([b78bd48](https://github.com/rknightion/grafana-cloud-org-insights/commit/b78bd48885872c249c02e4e613cb2ea00381bc0d))
* close qualified Enterprise catalogue integration ([a3cf719](https://github.com/rknightion/grafana-cloud-org-insights/commit/a3cf7193ab0dd888d125f44d67e21a12fccec81a))
* close supported nullable composition rescue ([2d6fcee](https://github.com/rknightion/grafana-cloud-org-insights/commit/2d6fcee7ab89728c8a2fd2e4678572562f9c48e5))
* close verified incomplete-usage correction ([cb7b18d](https://github.com/rknightion/grafana-cloud-org-insights/commit/cb7b18d38390a0a5b60957d088f4b8ff2c7fbe7b))
* close verified shared footprint source seams ([1bc2358](https://github.com/rknightion/grafana-cloud-org-insights/commit/1bc2358257e35737b1738dc08f11e9e1599ecf0f))
* **loop:** adopt the lean LOOP.md and point at the loop contract ([3080b23](https://github.com/rknightion/grafana-cloud-org-insights/commit/3080b239428d489f48c3dba06da10256dc6d9312))
* publish canonical agent documents ([5c21348](https://github.com/rknightion/grafana-cloud-org-insights/commit/5c21348213750401feadbff0a4280b68f9ee4f45))
* publish canonical agent documents ([e36e8f1](https://github.com/rknightion/grafana-cloud-org-insights/commit/e36e8f1f69d395b9e212ef91ff259120fc362ec0))
* publish canonical agent documents ([f73adf0](https://github.com/rknightion/grafana-cloud-org-insights/commit/f73adf0b4f9b949b600d16589eece41d872f1294))
* qualify observed and unavailable feature footprints ([3f5c7e9](https://github.com/rknightion/grafana-cloud-org-insights/commit/3f5c7e921fdf6925fedf1c56451082dfffdcd227))
* record accepted count families and safe partial close ([8c0a3c4](https://github.com/rknightion/grafana-cloud-org-insights/commit/8c0a3c4ca11eba3b3c237e6abca980fc70317ea1))
* record hydration proof and unresolved AWS contract ([f008744](https://github.com/rknightion/grafana-cloud-org-insights/commit/f0087443eac68000b950cb32d7dfbd33c4b0ff15))
* record loop12 repair execution ([fdab338](https://github.com/rknightion/grafana-cloud-org-insights/commit/fdab338c1d5b650a03b624094f396e1d16bf1f4a))
* record operator relevance review and bounded follow-ups ([4b40712](https://github.com/rknightion/grafana-cloud-org-insights/commit/4b40712bc4e59cfbd54496b2965fa3d87fac87b6))
* record shared footprint seam repair and active consumers ([bc1629c](https://github.com/rknightion/grafana-cloud-org-insights/commit/bc1629c58b02ce5459667f034fe3a75d7290286e))
* record verified dev rollback and remaining rollout blockers ([47457ad](https://github.com/rknightion/grafana-cloud-org-insights/commit/47457ad9da0e0841f6c20ef32f30b0db069b1f6a))
* reopen unsupported nullable maturity composition ([e06c1f8](https://github.com/rknightion/grafana-cloud-org-insights/commit/e06c1f8b3f60a0f3bab9ef7d7943a04197f10736))


### Miscellaneous

* **deps:** update python:3.14-slim docker digest to 3353bb7 ([#50](https://github.com/rknightion/grafana-cloud-org-insights/issues/50)) ([23f9014](https://github.com/rknightion/grafana-cloud-org-insights/commit/23f90147d706cbd3a200cd6733c5853b0e38c61b))
* **deps:** update python:3.14-slim docker digest to c3e521d ([#47](https://github.com/rknightion/grafana-cloud-org-insights/issues/47)) ([77f6a8f](https://github.com/rknightion/grafana-cloud-org-insights/commit/77f6a8f7ca817f90da04721450354af1a3407bc9))
* **deps:** update python:3.14-slim docker digest to f85c569 ([#51](https://github.com/rknightion/grafana-cloud-org-insights/issues/51)) ([e717736](https://github.com/rknightion/grafana-cloud-org-insights/commit/e717736b220428751f5ce3f274b780887db195c0))
* **deps:** update rknightion/.github action to v1.25.4 ([#48](https://github.com/rknightion/grafana-cloud-org-insights/issues/48)) ([79cb9f4](https://github.com/rknightion/grafana-cloud-org-insights/commit/79cb9f4605112df80ec6e0938403ee6f05dc05bd))
* **deps:** update rknightion/.github action to v1.25.5 ([#49](https://github.com/rknightion/grafana-cloud-org-insights/issues/49)) ([534da44](https://github.com/rknightion/grafana-cloud-org-insights/commit/534da44ffe4cf6e8378170547fd40151e7c4188e))

## [0.6.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.5.0...v0.6.0) (2026-10-03)


### Features

* **cloud:** add default-off configured AWS account counts ([de2f6f7](https://github.com/rknightion/grafana-cloud-org-insights/commit/de2f6f78e749506637aa126df82bb6a6e022a96d))
* **dashboards:** account for published fields and show rules coverage ([845321c](https://github.com/rknightion/grafana-cloud-org-insights/commit/845321c64c9af410baa70b96e6cac231e76eda38))
* **faro:** add default-off count-only app inventory ([3fae7cc](https://github.com/rknightion/grafana-cloud-org-insights/commit/3fae7cc23be867334c648cd2d1345563b3915d6e))
* **irm:** publish configured integration counts ([30f555b](https://github.com/rknightion/grafana-cloud-org-insights/commit/30f555b125c7e7b5c9a07f695aa9a17a40118659))
* **ml:** add default-off count-only forecast job inventory ([493fbc7](https://github.com/rknightion/grafana-cloud-org-insights/commit/493fbc7487474efce900b796a9dc7a66a822a3cd))
* **pdc:** count stack-attributed private-network policies ([3500a53](https://github.com/rknightion/grafana-cloud-org-insights/commit/3500a5318516288df0759d9f74c42f108b96ef5f))
* **reports:** count configured reports through guarded inventory reads ([fd68c5c](https://github.com/rknightion/grafana-cloud-org-insights/commit/fd68c5c1f9e4472b86269ae0984dec10dde8312e))


### Bug Fixes

* **adaptive:** qualify default-only coverage with segment discovery ([9caaebe](https://github.com/rknightion/grafana-cloud-org-insights/commit/9caaebee40127f58001a6b49ac9c60032b567904))
* **adaptive:** reject partial segment discovery ([4793612](https://github.com/rknightion/grafana-cloud-org-insights/commit/479361233784192cc896ea75203d4035ffe59381))
* **counts:** reject partial Faro and ML HTTP responses ([921279f](https://github.com/rknightion/grafana-cloud-org-insights/commit/921279fa6942e18bf00d91270aa63260c40c15b1))
* **irm:** reject partial integration counters ([5e132be](https://github.com/rknightion/grafana-cloud-org-insights/commit/5e132bed12cfa71cadd4eeaad78300d454e89f6a))
* **usage:** exclude unavailable daily activity from dormancy ([00a1cd9](https://github.com/rknightion/grafana-cloud-org-insights/commit/00a1cd927bcdabb7465644100b53479fff8bd62c))


### Documentation

* **backlog:** accept IRM fix and record family witnesses ([eda99d1](https://github.com/rknightion/grafana-cloud-org-insights/commit/eda99d15d4fd73a0ff697925b1663b2c9e1e69bf))
* **backlog:** admit loop11 count-integrity repairs ([42c28d9](https://github.com/rknightion/grafana-cloud-org-insights/commit/42c28d9ab9dcb43a835f6a92bf2bf9d1d966eaff))
* clarify inventory dormancy predicate and unknown daily counts ([0a2964e](https://github.com/rknightion/grafana-cloud-org-insights/commit/0a2964ec54109308616f076b69186eed2891df4b))
* publish canonical agent documents ([ec18c63](https://github.com/rknightion/grafana-cloud-org-insights/commit/ec18c638dc6301a079fab0c1c0e309e8b93ab80f))
* publish canonical agent documents ([22b0f8d](https://github.com/rknightion/grafana-cloud-org-insights/commit/22b0f8d2db2686c9f938f6c895d4f8bdfc0f6a40))
* publish canonical agent documents ([087fbec](https://github.com/rknightion/grafana-cloud-org-insights/commit/087fbec4e65adfa2008a5c7bc8d60a0f000e8d89))
* record loop10 capability boundaries and delivery limits ([c4381db](https://github.com/rknightion/grafana-cloud-org-insights/commit/c4381db229c851afa6eec1887894865cccc09120))
* record loop11 count fixes and bounded rollout authority ([4da9580](https://github.com/rknightion/grafana-cloud-org-insights/commit/4da9580ae2e3e9041feda4136f7eddc70eaffe51))
* refresh current product and operator reference ([9d97b98](https://github.com/rknightion/grafana-cloud-org-insights/commit/9d97b9820539e8d6a082725597fd799620bafbe4))


### Miscellaneous

* **backlog:** record documentation acceptance and dormant-count follow-up ([55d29f4](https://github.com/rknightion/grafana-cloud-org-insights/commit/55d29f4dcbfa5f27ac381866be70a04ec0624e44))

## [0.5.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.4.4...v0.5.0) (2026-10-02)


### Features

* **synthetic:** publish opt-in check and probe counts ([a7a1199](https://github.com/rknightion/grafana-cloud-org-insights/commit/a7a1199942c39b5a8e6785179873c99b97907cf4))


### Bug Fixes

* **adaptive:** qualify totals by measured rule coverage ([f908c07](https://github.com/rknightion/grafana-cloud-org-insights/commit/f908c07baa45a622c3e1014ed57a7b0ec09ddb2d))
* **synthetic:** fence privilege-bearing datasource discovery ([af5b2a1](https://github.com/rknightion/grafana-cloud-org-insights/commit/af5b2a1be7a8065a3baacc10b76cd040e6b5e87b))


### Documentation

* **agents:** bound Synthetic deselection discovery ([82743e3](https://github.com/rknightion/grafana-cloud-org-insights/commit/82743e32aae0e75c135863ea8da8a76f639e7649))
* **agents:** preserve legacy telemetry discovery baseline ([776a5e8](https://github.com/rknightion/grafana-cloud-org-insights/commit/776a5e8cf1451361e053be03751ed422c8a358cd))
* **loop:** record patch rollout proof and acceptance gaps ([f23495c](https://github.com/rknightion/grafana-cloud-org-insights/commit/f23495c805e70e231b0c00f5530acb1545f4c3cb))
* publish canonical agent documents ([ac025a4](https://github.com/rknightion/grafana-cloud-org-insights/commit/ac025a4b37daf9294469a3b5d9c6fa08c44d8555))


### Miscellaneous

* **backlog:** add dashboard coverage inventory and docs refresh tasks ([28b0f06](https://github.com/rknightion/grafana-cloud-org-insights/commit/28b0f0634980c0a6e9d0515639393a3270ee6e0a))

## [0.4.4](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.4.3...v0.4.4) (2026-10-02)


### Documentation

* **agents:** record opt-in Synthetic scope and family decisions ([eccc4b3](https://github.com/rknightion/grafana-cloud-org-insights/commit/eccc4b37d11bbaff7f7d3169314aca7cc1c8974c))
* **backlog:** record product read scope decisions and loop9 tasks ([e5ac14f](https://github.com/rknightion/grafana-cloud-org-insights/commit/e5ac14fac3d8e367c29e8217f01be40cb2b9d54b))
* **backlog:** record scope decision and audit spike evidence ([07a59e2](https://github.com/rknightion/grafana-cloud-org-insights/commit/07a59e205473742829c8315a5c66379db266a552))
* **backlog:** record stable rollout runtime evidence ([5234021](https://github.com/rknightion/grafana-cloud-org-insights/commit/5234021b4a76baac2279fd2ba29112e69cc8db8d))
* **backlog:** record verified Adaptive Metrics consumer repair ([d02e645](https://github.com/rknightion/grafana-cloud-org-insights/commit/d02e645d6dc02d38f4860a3180f386cce24083b2))
* **backlog:** track bounded ECS observation call waits ([d56f3ab](https://github.com/rknightion/grafana-cloud-org-insights/commit/d56f3abe67689037bf370dbf4345b375d0fe9c34))
* link repo-root runbooks by URL so the docs hub build resolves them ([9f2c066](https://github.com/rknightion/grafana-cloud-org-insights/commit/9f2c066ebd64ee2f9fd7e998c41536a3e360327e))
* **loop:** record stable rollout and observer contracts ([73eed45](https://github.com/rknightion/grafana-cloud-org-insights/commit/73eed45cc61500548a00d1f7d5416308bcd64cca))


### Miscellaneous

* **deps:** update python:3.14-slim docker digest to 0741d10 ([#42](https://github.com/rknightion/grafana-cloud-org-insights/issues/42)) ([e362fb0](https://github.com/rknightion/grafana-cloud-org-insights/commit/e362fb054b78476731c1bbf3f6fcc88ed0c7cd07))

## [0.4.3](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.4.2...v0.4.3) (2026-10-01)


### Bug Fixes

* **adaptive:** preserve unknown findings and qualify measured subtotals ([fbecf54](https://github.com/rknightion/grafana-cloud-org-insights/commit/fbecf541417508aac30b61e2266787dee3759d67))
* **adaptive:** preserve unknown rules and require complete estate totals ([a889d74](https://github.com/rknightion/grafana-cloud-org-insights/commit/a889d7492732decd01f382814a79543f4632e85a))


### Documentation

* **agents:** distinguish approved read RPC boundaries ([afafa22](https://github.com/rknightion/grafana-cloud-org-insights/commit/afafa2271480094abfe314671fcb405e73d30762))
* **backlog:** record verified Adaptive Metrics unknown-state fix ([ffbdedb](https://github.com/rknightion/grafana-cloud-org-insights/commit/ffbdedbd83c07c5e0c741bb74fd2353c5412290f))
* **backlog:** record verified RPC boundary clarification ([1056f54](https://github.com/rknightion/grafana-cloud-org-insights/commit/1056f54cb45c09d5880999a639ff81680b682c27))

## [0.4.2](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.4.1...v0.4.2) (2026-10-01)


### Bug Fixes

* **cli:** describe scan credentials and normalize configuration exits ([b073f91](https://github.com/rknightion/grafana-cloud-org-insights/commit/b073f9182dc73613005e32b4d3d694dbdd84a613))
* **dataplane:** restrict Connect RPC to three exact read routes ([ccd9b77](https://github.com/rknightion/grafana-cloud-org-insights/commit/ccd9b77ec933d174b3e49342b280058fdcdfcb24))
* **maturity:** retire configurable staff login exclusions ([ea48162](https://github.com/rknightion/grafana-cloud-org-insights/commit/ea481625a8c66df74de2b865a4bd54ef0326850d))
* **probe:** require explicit context and safe artifact output ([72bcf29](https://github.com/rknightion/grafana-cloud-org-insights/commit/72bcf2943ac1408094e115147f08814c73869977))
* **transport:** refuse RPC redirects and plaintext authorities ([bd2d0cd](https://github.com/rknightion/grafana-cloud-org-insights/commit/bd2d0cd5c9431f264951fd013927463fcb2bdd1c))


### Documentation

* **backlog:** accept CLI fixes and record security repair ([cf764c7](https://github.com/rknightion/grafana-cloud-org-insights/commit/cf764c7c98ac6464a8121d05cb8a1dcac3d78270))
* **backlog:** accept probe CLI safety with execution disclosure ([173ec86](https://github.com/rknightion/grafana-cloud-org-insights/commit/173ec867f47e467f68b06014a5114a2394d2e17e))
* **backlog:** accept staff retirement and retention wording ([b8f5cbb](https://github.com/rknightion/grafana-cloud-org-insights/commit/b8f5cbbb72d9bf08cb349b496f7bc317bd98801f))
* **backlog:** close witnessed stable customer rollout ([743a572](https://github.com/rknightion/grafana-cloud-org-insights/commit/743a572804203cb6c805cd7074356164cae6d015))
* **backlog:** queue intentional dev deployment parity ([87dc977](https://github.com/rknightion/grafana-cloud-org-insights/commit/87dc977c618a557f1e549427a4f4b86795cd9683))
* **backlog:** record adaptive segment research and admission gap ([f7222d1](https://github.com/rknightion/grafana-cloud-org-insights/commit/f7222d13a676a1b280354031f6b1395d25f1d6c5))
* **backlog:** record loop6 admissions and documentation findings ([07d1145](https://github.com/rknightion/grafana-cloud-org-insights/commit/07d1145598d11e841e3ff2cb981b0e1f3738f6a7))
* **backlog:** record loop7 admission and boundary decisions ([08addbe](https://github.com/rknightion/grafana-cloud-org-insights/commit/08addbe2496de130d919ad6b3333839026239aa1))
* **backlog:** record parity proof and cross-document review findings ([0f8fb4c](https://github.com/rknightion/grafana-cloud-org-insights/commit/0f8fb4cad03c2636c7b84e8906ef161848696b41))
* **backlog:** retain doc audit evidence and probe safety follow-up ([623632c](https://github.com/rknightion/grafana-cloud-org-insights/commit/623632cc0f67ac1461026370fe82b254194f007b))
* **backlog:** track synthetic hydration proof gap ([b14512c](https://github.com/rknightion/grafana-cloud-org-insights/commit/b14512c4857c4af1b03e904d557d68998acf7496))
* **credentials:** align source calls and Adaptive Traces contract ([3ce8ac9](https://github.com/rknightion/grafana-cloud-org-insights/commit/3ce8ac98a46e9e43a03791d6d43042b7a97d5587))
* **loop:** record accepted documentation audit and dev parity ([4f652f2](https://github.com/rknightion/grafana-cloud-org-insights/commit/4f652f2305c4e7ff1eb4cf6d4da97ea56d5303b5))
* **loop:** record completed stable rollout verification ([22e6beb](https://github.com/rknightion/grafana-cloud-org-insights/commit/22e6beb0fb6f7b8efc85c4b59ddfb828c71f1da3))
* **operations:** refresh rollout, schedules and rollback guidance ([2698d25](https://github.com/rknightion/grafana-cloud-org-insights/commit/2698d251f1d31eeb26184c023d8164cceae074a1))
* **probe:** distinguish explicit live output from synthetic proof ([38c3c82](https://github.com/rknightion/grafana-cloud-org-insights/commit/38c3c828fe701c2eeff7b2f01170aec4372df233))
* publish canonical agent documents ([1cceee7](https://github.com/rknightion/grafana-cloud-org-insights/commit/1cceee747cd8b9de23cfa26cf72d23d5db0b0cc7))
* publish canonical agent documents ([ceda095](https://github.com/rknightion/grafana-cloud-org-insights/commit/ceda0950758fabd78c5924d28be761828ad3a3ec))
* **reference:** align operator guides with current runtime contracts ([364a101](https://github.com/rknightion/grafana-cloud-org-insights/commit/364a101ec5b082aea66cc8de4696247a40641fb6))
* **reference:** correct the manual scan runbook link ([4f0b5fa](https://github.com/rknightion/grafana-cloud-org-insights/commit/4f0b5fa53a60317b39f9f7fc9cdefd54846aade6))
* **runbook:** explain all scheduled jobs and queue freshness audit ([3d74061](https://github.com/rknightion/grafana-cloud-org-insights/commit/3d74061e635cea5b7422ee85b744a81f22e3afd1))
* **spec:** align capabilities and infrastructure with supported runtime ([fb5803a](https://github.com/rknightion/grafana-cloud-org-insights/commit/fb5803aac17251403f02d06c4a939374bd148ef3))
* **transport:** reconcile the exact RPC contract and proof status ([a2ce07f](https://github.com/rknightion/grafana-cloud-org-insights/commit/a2ce07f5feb95bd17e19e44a5307444c44b9332c))
* **traps:** qualify the configurable scan retention default ([b1ab9ef](https://github.com/rknightion/grafana-cloud-org-insights/commit/b1ab9ef4e1cbabf222ff46f69437678514eaa975))

## [0.4.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.4.0...v0.4.1) (2026-10-01)


### Bug Fixes

* **docker:** pin fixed PCRE2 package on both platforms ([3225853](https://github.com/rknightion/grafana-cloud-org-insights/commit/32258533d7e2e1fa006460224dca53135d975e98))


### Build and CI

* **actionlint:** recognize ubuntu-26.04 in repository config ([f767fad](https://github.com/rknightion/grafana-cloud-org-insights/commit/f767fad63ad92d9ca63ddea6777765125770e287))


### Documentation

* **backlog:** accept actionlint candidate for integration ([4b2f2b2](https://github.com/rknightion/grafana-cloud-org-insights/commit/4b2f2b2198409b7dcc3b83bd173106df3dc2ca76))
* **backlog:** accept both-platform PCRE2 publishing fix ([de9d9e9](https://github.com/rknightion/grafana-cloud-org-insights/commit/de9d9e951eb099555ba73c6f5352029a8e6f3913))
* **backlog:** accept transport and clean-room approval-boundary proofs ([8e96edb](https://github.com/rknightion/grafana-cloud-org-insights/commit/8e96edb5e876d8ad4386622e5b1ff10b94991ff7))
* **backlog:** admit loop5 committed lanes ([c09c9a5](https://github.com/rknightion/grafana-cloud-org-insights/commit/c09c9a5967c13957d7d9dfead9e9b21f8c414aeb))
* **backlog:** close PCRE2 and actionlint repairs ([846d6a7](https://github.com/rknightion/grafana-cloud-org-insights/commit/846d6a7444d7188cfa640fe886320d7f26aabd09))
* **backlog:** close retention live validation on owner decision ([e3a1619](https://github.com/rknightion/grafana-cloud-org-insights/commit/e3a16196b45ce3f8a9b2eb8daec5c6b54be610e4))
* **backlog:** close screenshots and park new PCRE2 publishing blocker ([29c0ff3](https://github.com/rknightion/grafana-cloud-org-insights/commit/29c0ff367b8bbe992d4b9fbbe7129d066e1f9e46))
* **backlog:** close verified clean-room approval boundary ([8323e15](https://github.com/rknightion/grafana-cloud-org-insights/commit/8323e15561c624212e457bf640443f52adc8dcef))
* **backlog:** file actionlint runner-label failure ([7a8d397](https://github.com/rknightion/grafana-cloud-org-insights/commit/7a8d397cb05a27c2f4d13c1f5910d88fa7400038))
* **backlog:** park adopted-bucket TLS prerequisite ([edddec1](https://github.com/rknightion/grafana-cloud-org-insights/commit/edddec1d44a493202d7ea8c01244701243689867))
* **backlog:** reconcile adaptive render and screenshot proofs ([5cedec5](https://github.com/rknightion/grafana-cloud-org-insights/commit/5cedec505ac4ee20918321edb0f153e001ead6c0))
* **backlog:** reconcile live inventory acceptance and rendering limits ([3a5ca44](https://github.com/rknightion/grafana-cloud-org-insights/commit/3a5ca4472a7714a23a5c7d434af3f47c9631883b))
* **backlog:** record adopted-bucket TLS policy enforcement ([2bebe1d](https://github.com/rknightion/grafana-cloud-org-insights/commit/2bebe1de840668a7cc55e38b453ea271d40cefa3))
* **backlog:** record current deployed image exposure ([391bca1](https://github.com/rknightion/grafana-cloud-org-insights/commit/391bca1261bfaa8132a6405c599a9ec1e4f5a06d))
* **backlog:** record RC signature and hosted actionlint proof ([775af7d](https://github.com/rknightion/grafana-cloud-org-insights/commit/775af7dcc4e604aa63ca266e59438d627527f2d7))
* **backlog:** retain bounded Drilldown attribution gap ([c9caebd](https://github.com/rknightion/grafana-cloud-org-insights/commit/c9caebda1145c0ba72497cf498608d7e7005bf60))
* **deployment:** validate clean-room consumer and safe-off standalone wiring ([889c12e](https://github.com/rknightion/grafana-cloud-org-insights/commit/889c12e11552317536f3a33625479f313e263716))
* **loop:** preserve loop5 fixes and evidence limits ([4c772ec](https://github.com/rknightion/grafana-cloud-org-insights/commit/4c772eca9bcd9dd6f648f909550e186c0e74db97))
* **loop:** record bounded transport and rollout safety lessons ([e16f6cb](https://github.com/rknightion/grafana-cloud-org-insights/commit/e16f6cb87077756ced5f2b1032550c514e265232))
* **screenshots:** capture published query mix and backend production panels ([542a871](https://github.com/rknightion/grafana-cloud-org-insights/commit/542a871383eaea5d2dd5be6bb9494b14609ec887))
* **traps:** record bounded known-human Drilldown observation ([35a2733](https://github.com/rknightion/grafana-cloud-org-insights/commit/35a273338b03a0a041301d8f2d04910ea97ffff8))

## [0.4.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.3.0...v0.4.0) (2026-09-30)


### Features

* **adaptive-traces:** add count-only policy inventory and pending queue ([cfe9f43](https://github.com/rknightion/grafana-cloud-org-insights/commit/cfe9f4308d1ab27252219a9dc0fbf153cbe48a2c))
* **retention:** publish per-stack policy status ([462e5e6](https://github.com/rknightion/grafana-cloud-org-insights/commit/462e5e6f64362fbbe263af6081de74cc3ac1f9ec))
* **risk:** add bounded daily label privacy findings ([658707c](https://github.com/rknightion/grafana-cloud-org-insights/commit/658707c19d7adaaf3dd562417b29da0d4aa031ff))
* **slo:** inventory definitions configured alerting and source ([ba6141d](https://github.com/rknightion/grafana-cloud-org-insights/commit/ba6141d70c6c5c98a30892ab9a1048d6154ba93f))


### Bug Fixes

* **ci:** install OpenTofu before offline module tests ([4b31143](https://github.com/rknightion/grafana-cloud-org-insights/commit/4b3114315a1b56519f29677389efa39ba5542d92))
* **ci:** use real OpenTofu for pipe-driven console tests ([bb1b16c](https://github.com/rknightion/grafana-cloud-org-insights/commit/bb1b16cffc2fd63e4d60577879899f76f8f28c11))
* **consumer:** reject unsupported target projection schemas ([ada40b7](https://github.com/rknightion/grafana-cloud-org-insights/commit/ada40b7d6efc3337075b9caeee01096f41e7b494))
* **http:** bound all collector source caller wall time ([47f9705](https://github.com/rknightion/grafana-cloud-org-insights/commit/47f9705527eb1ca575bc0e9101922e31b763ba52))
* **identifiers:** scope local history checks to origin refs ([2e901eb](https://github.com/rknightion/grafana-cloud-org-insights/commit/2e901eb0106de1c9c775487611e9c3ca891fcdfb))
* **image:** pin fixed OpenSSL security packages ([a589c4b](https://github.com/rknightion/grafana-cloud-org-insights/commit/a589c4b0aac7e369b9dccf686212a156adffd767))
* **manifest:** reject JSON values changed by module types ([5a89980](https://github.com/rknightion/grafana-cloud-org-insights/commit/5a899807e6d749949c40649d5b8c98942346576d))
* **policy:** mirror reader product policy into scanner runtime ([1fae864](https://github.com/rknightion/grafana-cloud-org-insights/commit/1fae864a1d6b2e4e52f6dc935216159f0efb6c46))
* **sources:** fence count-only reader transports and schemas ([96b798a](https://github.com/rknightion/grafana-cloud-org-insights/commit/96b798ac10c6aa448056c36659d285cdd87c778e))
* **storage:** bound raw label-risk current view retention ([6ebedd3](https://github.com/rknightion/grafana-cloud-org-insights/commit/6ebedd3dccc59ad1bf43a9a7a6cc421abe4b66bc))


### Documentation

* **backlog:** accept fail-closed target schema guard ([91625c9](https://github.com/rknightion/grafana-cloud-org-insights/commit/91625c93d3f21da1df380e255cfad1c0d21462e4))
* **backlog:** accept first-time Firehose subscription proof ([b4e67e2](https://github.com/rknightion/grafana-cloud-org-insights/commit/b4e67e2e1677623d68d3cab833cf0070b6d9543e))
* **backlog:** accept isolated trace and profile scope probe ([bfcab5c](https://github.com/rknightion/grafana-cloud-org-insights/commit/bfcab5c256e43d3ea401e83ea45ccb423b6811b8))
* **backlog:** accept origin-ref identifier gate fix ([1d14f48](https://github.com/rknightion/grafana-cloud-org-insights/commit/1d14f48df642ed20d70e5a4933ef6e5a91634e88))
* **backlog:** accept signed RC proof and retention disposition ([cad122b](https://github.com/rknightion/grafana-cloud-org-insights/commit/cad122baa28b0dfd83d385b568c1f87655d367e0))
* **backlog:** add image-publish and DNS-bound tasks, record owner decisions ([e60ad69](https://github.com/rknightion/grafana-cloud-org-insights/commit/e60ad699582f9434c9fe63b142215015b25c8c4d))
* **backlog:** correct cumulative privacy repair accounting ([6944396](https://github.com/rknightion/grafana-cloud-org-insights/commit/69443962916733eb657ad8713eeac17a8724a5a4))
* **backlog:** park incomplete research and runtime criteria ([bd5348c](https://github.com/rknightion/grafana-cloud-org-insights/commit/bd5348c4ff1d6bf1e6dd96c8d4f5d132b7461293))
* **backlog:** reconcile source fixes and parked release proof ([2698cde](https://github.com/rknightion/grafana-cloud-org-insights/commit/2698cdef67b4b23a9bbded1f2722ee5cf2119483))
* **backlog:** record approved PII contract and scope probe ([de764dc](https://github.com/rknightion/grafana-cloud-org-insights/commit/de764dcd5561f60079688beedae18987351e86c5))
* **backlog:** record frontend limits and defer unsafe IRM grant ([d33212a](https://github.com/rknightion/grafana-cloud-org-insights/commit/d33212a0e097e2a38957e9bd697e720ad5dbc42a))
* **backlog:** record loop3 admission ([9df042e](https://github.com/rknightion/grafana-cloud-org-insights/commit/9df042ea756b90e6ac257e35dad6f4671582a99f))
* **backlog:** record loop3 verification plans ([8b0a97d](https://github.com/rknightion/grafana-cloud-org-insights/commit/8b0a97d5c656082cb282f0c3d4a8a5e080ea7e69))
* **backlog:** record loop4 admission and bounded evidence maps ([7a5f504](https://github.com/rknightion/grafana-cloud-org-insights/commit/7a5f504bf08d7fd757eed9a096cc0a0faad82f76))
* **backlog:** record raw-view privacy deployment hold ([120c3de](https://github.com/rknightion/grafana-cloud-org-insights/commit/120c3de026969f7ad40d0ab8384be3c5f7b81a0f))
* **backlog:** record retention candidate proof and CI repair ([77b65fe](https://github.com/rknightion/grafana-cloud-org-insights/commit/77b65fedf4dcdaf38180c00f321501f75f3048b4))
* **backlog:** record wrapper diagnosis and root rescue ([b65d841](https://github.com/rknightion/grafana-cloud-org-insights/commit/b65d841d78dc2eb28280a91828e120735ee35458))
* **backlog:** track target schema downgrade guard ([c019cae](https://github.com/rknightion/grafana-cloud-org-insights/commit/c019cae2955b4925ae572d0694402824de3cbd0e))
* **capabilities:** record isolated trace and profile content reads ([1f5acd5](https://github.com/rknightion/grafana-cloud-org-insights/commit/1f5acd5e5fa84de06add8e0045c08bb3ad6b7783))
* **insights:** record known Logs frontend attribution evidence ([d0b5bb0](https://github.com/rknightion/grafana-cloud-org-insights/commit/d0b5bb0210870f4ce54031455397be5411e21f74))
* **loop:** record bounded dispatch and saved-plan operations ([53a74f3](https://github.com/rknightion/grafana-cloud-org-insights/commit/53a74f38e485cf5de52058cd0379ce61eb744912))
* **loop:** retain verified privacy and rollout boundaries ([7998de7](https://github.com/rknightion/grafana-cloud-org-insights/commit/7998de73f5a2b46c5a7f6b9c1573b8cd38691404))
* publish canonical agent documents ([b60e19c](https://github.com/rknightion/grafana-cloud-org-insights/commit/b60e19ca91f8b9dc308844548ad259359eda5d8e))
* **usage:** correct OnCall gauge and record metric semantics ([23ae440](https://github.com/rknightion/grafana-cloud-org-insights/commit/23ae440c9b825a4542b41365d84a91abf406760b))

## [0.3.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.2.1...v0.3.0) (2026-09-29)


### ⚠ BREAKING CHANGES

* bin/alerts.py has a new rule key, fleet_fast_scrape. A deployment that sets GCINSIGHT_ALERT_RULE_UIDS_JSON must add a fleet_fast_scrape entry (default uid gcinsight-fleet-fast-scrape) or the alerts tool refuses to start with "keys differ". The scan runtime projection also gains GCINSIGHT_FLEET_DEFAULT_SCRAPE_INTERVAL (Terraform fleet_default_scrape_interval, default 60s), so a consumer that pins GCINSIGHT_RUNTIME_CONFIG_DIGEST must regenerate it after upgrading.

### Features

* add bounded Grafana surface usage and feature matrix ([ca3b4f2](https://github.com/rknightion/grafana-cloud-org-insights/commit/ca3b4f2a7d3dc13867dad5b432a154c3d314f78e))
* add default-off dev product reader grants ([edc7abb](https://github.com/rknightion/grafana-cloud-org-insights/commit/edc7abb04802124d4159d6655cd10be9e1eacc53))
* add documented ClickHouse and CockroachDB sentinels ([579197b](https://github.com/rknightion/grafana-cloud-org-insights/commit/579197b26afae694bc7667b256bc06e3fd48640f))
* add estate retention panels ([f665f28](https://github.com/rknightion/grafana-cloud-org-insights/commit/f665f28efd7dfe31f790c9a05d5aa487cf86ff68))
* add lab-validated registry entries and record four live traps ([b899a2c](https://github.com/rknightion/grafana-cloud-org-insights/commit/b899a2c181a4d9149000205a9cdb6f787136b5e7))
* add the fleet_fast_scrape alert rule and Fleet scrape interval setting ([07c624b](https://github.com/rknightion/grafana-cloud-org-insights/commit/07c624bc1a7ab06d07573e19eb7b59000915a29a))
* count eBPF zero-code instrumentation and file the coverage-scoring fixes ([215d251](https://github.com/rknightion/grafana-cloud-org-insights/commit/215d251b44149df00f6e840aeeb4af571e480e3b))
* count OTel collection_interval as a Fleet DPM driver ([f054295](https://github.com/rknightion/grafana-cloud-org-insights/commit/f05429576db6be088a32db9aae9099bc6ffe970c))
* deepen technology classification ([a4e8f55](https://github.com/rknightion/grafana-cloud-org-insights/commit/a4e8f5570bf4e07c8fb0d29b9fa165da10ca2bdb))
* expand the technology registry to 56 validated entries ([33649d5](https://github.com/rknightion/grafana-cloud-org-insights/commit/33649d51bcc754beeef10449f3f34bb5e53860c3))
* file provisioned-but-unused capability as an adoption surface ([75abb5b](https://github.com/rknightion/grafana-cloud-org-insights/commit/75abb5b3d776c5b0db3668e76d886a9edc04cba1))
* flag Fleet pipelines that scrape faster than the default interval ([9f409b2](https://github.com/rknightion/grafana-cloud-org-insights/commit/9f409b24a226f9db2376c9f4b367481ef1fcd938))
* grant approved Adaptive Metrics and Traces reads to the per-stack reader ([295dba5](https://github.com/rknightion/grafana-cloud-org-insights/commit/295dba5ef58267c8d78741e5336c29bfd8ca5798))
* integrate wave 1 estate insights ([d92939a](https://github.com/rknightion/grafana-cloud-org-insights/commit/d92939a41b50999316ff53a559796bbc9986e228))
* publish adjacent datasource estate ([9db6eca](https://github.com/rknightion/grafana-cloud-org-insights/commit/9db6eca677dcd6f5d71794043de56fcf8dfc17bf))
* publish capability adoption opportunities ([f70c927](https://github.com/rknightion/grafana-cloud-org-insights/commit/f70c9273ef4c315d3798784ea84e0d955992eccb))
* publish label cardinality risk findings ([a8c745b](https://github.com/rknightion/grafana-cloud-org-insights/commit/a8c745bab901fbd0c4ae85202b791ccd70ef6557))
* show Adaptive Traces reduction and enablement ([b3680c4](https://github.com/rknightion/grafana-cloud-org-insights/commit/b3680c47ddb43b6a5753f56e54f1f1056dcde1cb))


### Bug Fixes

* accept live Loki response contracts ([e4485e6](https://github.com/rknightion/grafana-cloud-org-insights/commit/e4485e66ca0b590f95534be95846d3c3e09b996e))
* **auto-rc:** use spaced hyphens, not em dashes ([7e550a8](https://github.com/rknightion/grafana-cloud-org-insights/commit/7e550a85b90d1439035cf7c5b603069f81a2a21c))
* bound test resource usage ([b6cf849](https://github.com/rknightion/grafana-cloud-org-insights/commit/b6cf849614054894e2bea49d0154d958fc016d7b))
* classify coverage service populations without shrinking denominators ([4a03445](https://github.com/rknightion/grafana-cloud-org-insights/commit/4a034458750579a48a7550ea25dac6f964015225))
* cover all empty findings panels ([c820189](https://github.com/rknightion/grafana-cloud-org-insights/commit/c8201899f61d958f241854b426d8ec617e7ce3cc))
* **dashboards:** build a panel whose view predates a newly declared column ([20e2ed1](https://github.com/rknightion/grafana-cloud-org-insights/commit/20e2ed1b3834dbfc3d93dc765bb0b1086a95d99c))
* **docs:** replace em dash in LOOP.md with a spaced hyphen ([#33](https://github.com/rknightion/grafana-cloud-org-insights/issues/33)) ([f3605c7](https://github.com/rknightion/grafana-cloud-org-insights/commit/f3605c70dc4b8aebdaf8b4eeb33ab32b25772276))
* drop adaptive-metrics-exemptions:read, the wrong permission mechanism ([b963c80](https://github.com/rknightion/grafana-cloud-org-insights/commit/b963c80c4061ddca2fb83e23ae966657a84f5cb1))
* find component release branch for changelog cleanup ([506e014](https://github.com/rknightion/grafana-cloud-org-insights/commit/506e014ac7fe782ea35727506b5753a093d53d12))
* **fleet:** count scrape intervals set through declared and imported components ([f52bf74](https://github.com/rknightion/grafana-cloud-org-insights/commit/f52bf74e349be4c8e145fc213c442b5c0030007a))
* index coverage name matching ([55a4a75](https://github.com/rknightion/grafana-cloud-org-insights/commit/55a4a75a250be2475e6c0fe644a8aa2ffdd3a3ce))
* keep healthy empty dashboards publishable ([13b0736](https://github.com/rknightion/grafana-cloud-org-insights/commit/13b0736ba618d7d4542e8f4118c809b511d62238))
* make coverage scoring denominator defensible ([ab477a0](https://github.com/rknightion/grafana-cloud-org-insights/commit/ab477a0454d673d44f37df2dea98045ac3c6fb5f))
* make the consumer projection digest match the rendered task environment ([4b5966e](https://github.com/rknightion/grafana-cloud-org-insights/commit/4b5966eba5b9488c485c71b751a9edd2316785eb))
* normalize generated release changelog ([9585150](https://github.com/rknightion/grafana-cloud-org-insights/commit/958515085c97eb3fb7e720a12cb7d25bcc2e0dd9))
* **provision:** re-verify propagating repairs at the end of the run ([4602114](https://github.com/rknightion/grafana-cloud-org-insights/commit/46021148822ae75ddf12e490a0d86b19d01ad0fc))
* remove unused Python package tooling ([72c84cf](https://github.com/rknightion/grafana-cloud-org-insights/commit/72c84cf19e7e099794ed2b90b5ad320299282831))
* report technology presence instead of unmatched share ([546aca1](https://github.com/rknightion/grafana-cloud-org-insights/commit/546aca19fc80b23f924dcf349dfd791a0d7b8433))
* restore container publishing ([3215d3d](https://github.com/rknightion/grafana-cloud-org-insights/commit/3215d3d9763c368172ecd1461a469de5aaf07f9e))
* stop treating target_info as an OpenTelemetry sentinel ([c511911](https://github.com/rknightion/grafana-cloud-org-insights/commit/c511911814fc1339e7eae8d8cbc5ec64149d33e0))
* **terraform:** run the provisioner before the daily T2 scan ([474188d](https://github.com/rknightion/grafana-cloud-org-insights/commit/474188d6fccfdaeb70bb4ef77269719b3fb6d51e))
* validate dashboard query selector evidence ([4f5ea6c](https://github.com/rknightion/grafana-cloud-org-insights/commit/4f5ea6c7c486808e30918f3f93c12c4b76c3fa9f))


### Build and CI

* **auto-rc:** trigger on CI completion instead of push ([e523b88](https://github.com/rknightion/grafana-cloud-org-insights/commit/e523b889c3febbe21fdfa5e3e32b47d3cae7b8b1))
* repin the shared reusables to v1.18.1 ([1d030ac](https://github.com/rknightion/grafana-cloud-org-insights/commit/1d030ac34516f74f59e8ee0b47b97e2db269a47e))


### Documentation

* adopt canonical routing and bounded root rescue ([919e6db](https://github.com/rknightion/grafana-cloud-org-insights/commit/919e6db50007fc60441c873865b78354dd9cec91))
* **agents:** grafana-cloud-org-insights to AGENTS.md standard ([1b4f1ba](https://github.com/rknightion/grafana-cloud-org-insights/commit/1b4f1ba8853cb199faaf250be88314e1994f57e5))
* **agents:** review fix - restore the publish-image confirm gate ([bc020d9](https://github.com/rknightion/grafana-cloud-org-insights/commit/bc020d921ebc6b7285a32b1be8627a9640d6fb43))
* align recovery contracts and compaction evidence ([9e580c9](https://github.com/rknightion/grafana-cloud-org-insights/commit/9e580c9516f67c186637a358543343025d54d8d6))
* **backlog:** reconcile Wave 1 proof and park open gaps ([a1a71c0](https://github.com/rknightion/grafana-cloud-org-insights/commit/a1a71c0dd4e5354a1108ff5829287f5fd4b91e23))
* **backlog:** sync fan-out protocol - CodeRabbit review gate ([9234f6a](https://github.com/rknightion/grafana-cloud-org-insights/commit/9234f6a7fcb650f8d03590a0b0aeade64181ead9))
* **backlog:** sync fan-out protocol - success criteria vs write authority ([d629fc2](https://github.com/rknightion/grafana-cloud-org-insights/commit/d629fc2e49777aeec928dcf4917f6a7fb84bf42f))
* **backlog:** track generated changelog gate failure ([71d83ad](https://github.com/rknightion/grafana-cloud-org-insights/commit/71d83ad616b8d9d1b62b647beb681748d703fdd6))
* **backlog:** track local-only history scan ([107949d](https://github.com/rknightion/grafana-cloud-org-insights/commit/107949d049566de4c03e4c981154b948b548b09c))
* close GCI-0006 against the wave 1 exact-SHA CI run ([0740258](https://github.com/rknightion/grafana-cloud-org-insights/commit/07402586e8e481d3748de10c372f0585dd403def))
* complete Pillar K validation ([2784cbb](https://github.com/rknightion/grafana-cloud-org-insights/commit/2784cbb57c3b856f521e21066a40c9c5080e41b4))
* correct the GCI-0018 park finding and commission wave 2 ([60818b6](https://github.com/rknightion/grafana-cloud-org-insights/commit/60818b6da46deb1377d4e24a75e522bd11f627be))
* explain dashboard evidence and add reviewed dev screenshots ([7aeb451](https://github.com/rknightion/grafana-cloud-org-insights/commit/7aeb45143d17b2a64cacf63f630b15507d619800))
* logs:read stays, and record why it is granted ([f5cdd68](https://github.com/rknightion/grafana-cloud-org-insights/commit/f5cdd68ea481123a1588f2d20b092179fc26d1c4))
* park retention status work and track metric documentation research ([c51ea01](https://github.com/rknightion/grafana-cloud-org-insights/commit/c51ea01b4c56d88383b814a38df6f43420cb1923))
* publish canonical agent documents ([6d3b465](https://github.com/rknightion/grafana-cloud-org-insights/commit/6d3b46557c0639423884aab540d12f1df4255fbd))
* publish canonical agent documents ([acad032](https://github.com/rknightion/grafana-cloud-org-insights/commit/acad0323a2a51b5c6c18a7c2eb78203c5aa3712b))
* publish canonical agent documents ([f4526ce](https://github.com/rknightion/grafana-cloud-org-insights/commit/f4526ce0c6f346e406bf79d1dd3a830646bdfb4c))
* publish canonical agent documents ([bce0de8](https://github.com/rknightion/grafana-cloud-org-insights/commit/bce0de84b28acaee3d3e782e45994d65f8945536))
* publish canonical agent documents ([4fbcfed](https://github.com/rknightion/grafana-cloud-org-insights/commit/4fbcfed72f1463263d93c2c53cb8c4d1887640cb))
* publish canonical agent documents ([7d23ac1](https://github.com/rknightion/grafana-cloud-org-insights/commit/7d23ac1ac5e211e397aab3588457f9977cf54743))
* publish canonical agent documents ([67e59fa](https://github.com/rknightion/grafana-cloud-org-insights/commit/67e59faf0f942850b0b88a012112cad5a479c7f6))
* publish canonical agent documents ([043c442](https://github.com/rknightion/grafana-cloud-org-insights/commit/043c442ccc7dcb053595c57ef81f1419d91efaed))
* publish canonical agent documents ([1a15512](https://github.com/rknightion/grafana-cloud-org-insights/commit/1a155120fd29caf041b0dfe0e6e382c8f2ce4243))
* publish canonical agent documents ([1e344be](https://github.com/rknightion/grafana-cloud-org-insights/commit/1e344be1613a28d19e0f60350c77a6c8a6c24aac))
* publish canonical agent documents ([9607bbd](https://github.com/rknightion/grafana-cloud-org-insights/commit/9607bbde26220f7684dc6e999cb91560a9c0d022))
* publish canonical agent documents ([ea8abf7](https://github.com/rknightion/grafana-cloud-org-insights/commit/ea8abf7fe54c10da32d0cd3eb172af8bcbe6aa2a))
* publish canonical agent documents ([8dd0532](https://github.com/rknightion/grafana-cloud-org-insights/commit/8dd05328f2c8075e0bd69a642170a399deb6c985))
* publish canonical agent documents ([9ec4137](https://github.com/rknightion/grafana-cloud-org-insights/commit/9ec4137659ba2efb475f250e42b57c4affa3cfbe))
* publish canonical agent documents ([fda4371](https://github.com/rknightion/grafana-cloud-org-insights/commit/fda4371d7ed17ce6a6b296a7e7dc84134e7c3e4a))
* publish canonical agent documents ([2df6a37](https://github.com/rknightion/grafana-cloud-org-insights/commit/2df6a379f60e324171e04f04c1f4cf28b783a436))
* publish canonical agent documents ([7a79f3f](https://github.com/rknightion/grafana-cloud-org-insights/commit/7a79f3f48e75454aec33d2d1192ce8fe9427c4be))
* publish canonical agent documents ([37a0d7b](https://github.com/rknightion/grafana-cloud-org-insights/commit/37a0d7b96efdf5355c0b3bf9cc3d7eba1949a2c9))
* publish canonical agent documents ([10b29dd](https://github.com/rknightion/grafana-cloud-org-insights/commit/10b29ddfcc98d17e333b583818fd81063179782c))
* publish canonical agent documents ([4e67049](https://github.com/rknightion/grafana-cloud-org-insights/commit/4e670496262289d4f09f102459cd78290b778c72))
* publish canonical agent documents ([3d07084](https://github.com/rknightion/grafana-cloud-org-insights/commit/3d070840c5840e202f7e0c5bf9092ec16d683218))
* publish canonical agent documents ([75bbf0f](https://github.com/rknightion/grafana-cloud-org-insights/commit/75bbf0f50eafd9d4f27eb98057f3ca0c5afd62a5))
* publish canonical agent documents ([d77f3c5](https://github.com/rknightion/grafana-cloud-org-insights/commit/d77f3c517175c5947891125c419302359c1614c6))
* publish canonical agent documents ([4aa72a4](https://github.com/rknightion/grafana-cloud-org-insights/commit/4aa72a40a61da300c6dd0b1951bf8fee1623ac9d))
* publish canonical agent documents ([f269eba](https://github.com/rknightion/grafana-cloud-org-insights/commit/f269eba3a709ca8f3135910f12a94d0bb7acd3c4))
* publish canonical agent documents ([528c30f](https://github.com/rknightion/grafana-cloud-org-insights/commit/528c30f1bdbf57c2a1f94dc0ae39344f5fba7967))
* publish canonical agent documents ([7350537](https://github.com/rknightion/grafana-cloud-org-insights/commit/7350537d083147dfdd58e74648006c53adafa8d4))
* publish canonical agent documents ([0314b4a](https://github.com/rknightion/grafana-cloud-org-insights/commit/0314b4a939d008e2c5786c503a02b9a7ac0179e9))
* publish canonical agent documents ([a288edc](https://github.com/rknightion/grafana-cloud-org-insights/commit/a288edccd9a6e0eba9304bc2d0b5c2131eb9e092))
* publish canonical agent documents ([266cde2](https://github.com/rknightion/grafana-cloud-org-insights/commit/266cde20b0ecc94f522f01392bdfc318c0d76f0b))
* publish canonical agent documents ([83599d0](https://github.com/rknightion/grafana-cloud-org-insights/commit/83599d0f97bdfb822641f83927e5dff28e9f6c73))
* publish canonical agent documents ([5b19ada](https://github.com/rknightion/grafana-cloud-org-insights/commit/5b19ada9158bc150e39bba5c252b41f3b64d2ac2))
* publish public Backlog workspace ([b748b8c](https://github.com/rknightion/grafana-cloud-org-insights/commit/b748b8c96c81f4e00d5fbf2fc0a763d9e6262b26))
* re-import the fan-out protocol at c1e6cb0 ([a998016](https://github.com/rknightion/grafana-cloud-org-insights/commit/a998016594f9d8019ee6d7bd6773ea1871908550))
* reconcile wave 1 tracker ([7a7585e](https://github.com/rknightion/grafana-cloud-org-insights/commit/7a7585ed756709b8dade8eff0c878f3cabe26555))
* record the Loki retention override surface, and ignore run artefacts ([8834522](https://github.com/rknightion/grafana-cloud-org-insights/commit/8834522ca208fbd6de789df17abbe448dce3ef94))
* record the plugin route-discovery technique that unparks GCI-0020 ([107b580](https://github.com/rknightion/grafana-cloud-org-insights/commit/107b580f8ac7fa61779885478a25359a8f95ee70))
* settle instrumentation evidence semantics ([502cc43](https://github.com/rknightion/grafana-cloud-org-insights/commit/502cc438f70ba7b11f18553fdb65d760d4d4a08b))
* settle the retention scope question, and say what logs:read really permits ([ca21a01](https://github.com/rknightion/grafana-cloud-org-insights/commit/ca21a0163dc02bb83ab2a5c3d407e067ac1f7532))
* sync agent-docs, a wave's launch message is a file not a chat block ([6233675](https://github.com/rknightion/grafana-cloud-org-insights/commit/6233675aee8381edace65903cc387d6b21183de0))
* sync approved fan-out scheduling and route verification ([ae6a313](https://github.com/rknightion/grafana-cloud-org-insights/commit/ae6a313ce89b0ffe486296d15f0a0abb90740475))
* sync Astra routing and default wave reports to files ([3401b95](https://github.com/rknightion/grafana-cloud-org-insights/commit/3401b95c6a4cbf560a655d303756cc31999037e9))
* sync authorised Astra root judgement ([9b2ddad](https://github.com/rknightion/grafana-cloud-org-insights/commit/9b2ddadda64813d7e58f61960f0147cf9f638ef1))
* sync authorised Astra root judgement ([de80e09](https://github.com/rknightion/grafana-cloud-org-insights/commit/de80e09da81194251068092e1f2e741cfdffd940))
* sync cost-aware fan-out routing and prompt guidance ([f01963b](https://github.com/rknightion/grafana-cloud-org-insights/commit/f01963bb8538430933778782ce6c72cb63d528ee))
* sync fan-out async decision-only guidance ([d51e970](https://github.com/rknightion/grafana-cloud-org-insights/commit/d51e970ff1dbc6efe4d436eff92f6bbdca50acf7))
* sync fan-out protocol from agent-docs ad7abd2 ([49e96da](https://github.com/rknightion/grafana-cloud-org-insights/commit/49e96daf23607e84b062232dc15a993775e898f7))
* sync fan-out protocol, delegated root authority for unattended runs ([8e72fdc](https://github.com/rknightion/grafana-cloud-org-insights/commit/8e72fdc71abed656b8ba2d708e8fc08bd0964aba))
* sync fan-out protocol, explicit add does not bound the commit ([5801aeb](https://github.com/rknightion/grafana-cloud-org-insights/commit/5801aeb7ff8be074615e080cdce0c71a018e5fde))
* sync fixed Astra low orchestration and rescue routing ([3de92ee](https://github.com/rknightion/grafana-cloud-org-insights/commit/3de92eeef85bbeb48d86294acc8db498c42798ff))
* sync nineteen-worker Codex fan-out guidance ([10014f3](https://github.com/rknightion/grafana-cloud-org-insights/commit/10014f31ed87ac3bd6d7e0b5ce0dcceeb8e983fd))
* sync optional Astra fan-out routing and run contracts ([b9c332a](https://github.com/rknightion/grafana-cloud-org-insights/commit/b9c332a49a94ff2f118d5356977d12d041ea9fcd))
* sync polling and integration contracts ([58f8ed2](https://github.com/rknightion/grafana-cloud-org-insights/commit/58f8ed2fcf42207e2b2c0c2384c268432f25ed91))
* sync root async question policy ([4694242](https://github.com/rknightion/grafana-cloud-org-insights/commit/46942426dcc8f87a9f1d4ea7f08bfccc01461378))
* sync same-session fan-out recovery contract ([5d9a9bb](https://github.com/rknightion/grafana-cloud-org-insights/commit/5d9a9bb50357b1369071c6f97af81ccf97596ae8))
* sync wave orchestration and existing-root contracts ([c471aba](https://github.com/rknightion/grafana-cloud-org-insights/commit/c471abad4f3560307eae5a62fa4e0318d96c01bc))
* sync wave reliability and worktree contracts ([2a8acf4](https://github.com/rknightion/grafana-cloud-org-insights/commit/2a8acf4bdeb65d190747878137f3b270bd52428e))
* sync wave-root stage authority and lab-Mac GUI gate ([1f924d3](https://github.com/rknightion/grafana-cloud-org-insights/commit/1f924d3b704a5f9be28d9bde4e557430a3652933))


### Miscellaneous

* align CodeRabbit review configuration ([556d718](https://github.com/rknightion/grafana-cloud-org-insights/commit/556d718da79e2e6682a82ec7efdda975f0b4df58))
* **backlog:** add GCI-0021 - migrate the repo task surface to just ([cdf7404](https://github.com/rknightion/grafana-cloud-org-insights/commit/cdf74045c0ce73264bf709182620ea5bd0cae9b2))
* **backlog:** add GCI-0049 for wrapped Alloy scrape components ([e3f98c5](https://github.com/rknightion/grafana-cloud-org-insights/commit/e3f98c56ecb6d1649820888121cd357d2b8e886c))
* **backlog:** add GCI-0050 for end-of-run provisioner re-verification ([f5955a2](https://github.com/rknightion/grafana-cloud-org-insights/commit/f5955a21c1f69fa27a9a37364a09ace39f457fde))
* **backlog:** close GCI-0045 after dev rollout ([7553301](https://github.com/rknightion/grafana-cloud-org-insights/commit/7553301185aa07cc837201a102d3ce1cd167e7f0))
* **backlog:** ratify ci as the sanctioned superset of check ([fe14d2d](https://github.com/rknightion/grafana-cloud-org-insights/commit/fe14d2d99fd71d56bdb5d648ff0b5cbc18d3a515))
* **backlog:** track Grafana feature-usage research, surface breakdown and docs refresh ([dd6a274](https://github.com/rknightion/grafana-cloud-org-insights/commit/dd6a27437f16b2167c5e6c01aca7513760d78426))
* **backlog:** wire the fleet migration ordering into this task ([4bdaf92](https://github.com/rknightion/grafana-cloud-org-insights/commit/4bdaf926e0486f41b308eca8c726fbda8127595c))
* **ci:** bump ghcr-cleanup reusable to v1.22.0 ([d20edce](https://github.com/rknightion/grafana-cloud-org-insights/commit/d20edce20e1ec3dab89e4047a6625cd7b0b80f4b))
* close GCI-0024 ([440ee86](https://github.com/rknightion/grafana-cloud-org-insights/commit/440ee86372e2e3d21514c6edb1168ee6f07ad3b6))
* close wave 2 tracker entries ([697b234](https://github.com/rknightion/grafana-cloud-org-insights/commit/697b234572c0fded07737167ef1e59a63a9bc4df))
* **deps:** update dependency ubuntu to v26 ([#37](https://github.com/rknightion/grafana-cloud-org-insights/issues/37)) ([e0f23f9](https://github.com/rknightion/grafana-cloud-org-insights/commit/e0f23f9d6b7716de81437df413296ae9c23a9069))
* **deps:** update opentofu/setup-opentofu action to v2 ([#9](https://github.com/rknightion/grafana-cloud-org-insights/issues/9)) ([9a6f337](https://github.com/rknightion/grafana-cloud-org-insights/commit/9a6f337af19a06af54a246ad43e9ff6c3da1fe2a))
* **deps:** update python docker tag to v3.14 ([#13](https://github.com/rknightion/grafana-cloud-org-insights/issues/13)) ([439f420](https://github.com/rknightion/grafana-cloud-org-insights/commit/439f4207f381418ae3a5fcd04e58805bb9fc7109))
* **deps:** update python:3.14-slim docker digest to 51dafde ([#32](https://github.com/rknightion/grafana-cloud-org-insights/issues/32)) ([e8f320d](https://github.com/rknightion/grafana-cloud-org-insights/commit/e8f320d4346286e65fa58f3c4cf30a9e1f44b375))
* **deps:** update python:3.14-slim docker digest to 656d12e ([#22](https://github.com/rknightion/grafana-cloud-org-insights/issues/22)) ([d6d1464](https://github.com/rknightion/grafana-cloud-org-insights/commit/d6d14644789c7c22ebd521dfe27140ac91c0940e))
* **deps:** update python:3.14-slim docker digest to caaf356 ([#30](https://github.com/rknightion/grafana-cloud-org-insights/issues/30)) ([4958c5a](https://github.com/rknightion/grafana-cloud-org-insights/commit/4958c5ae6c5191829ee390f73353f5434e0feb05))
* **deps:** update python:3.14-slim docker digest to cad9a2c ([#24](https://github.com/rknightion/grafana-cloud-org-insights/issues/24)) ([588a886](https://github.com/rknightion/grafana-cloud-org-insights/commit/588a8862b6485a1086b9ad9b84b12c063d1b6c01))
* **deps:** update python:3.14-slim docker digest to cae66f2 ([#14](https://github.com/rknightion/grafana-cloud-org-insights/issues/14)) ([060f520](https://github.com/rknightion/grafana-cloud-org-insights/commit/060f520e76b0f397af72cea32965467096322c59))
* **deps:** update rknightion/.github action to v1.11.0 ([#17](https://github.com/rknightion/grafana-cloud-org-insights/issues/17)) ([9192194](https://github.com/rknightion/grafana-cloud-org-insights/commit/919219478a36f62981de2e566097b92d64418ccc))
* **deps:** update rknightion/.github action to v1.14.0 ([#18](https://github.com/rknightion/grafana-cloud-org-insights/issues/18)) ([50846da](https://github.com/rknightion/grafana-cloud-org-insights/commit/50846da28f8e194d7e716c0d542a3ce2a057b45c))
* **deps:** update rknightion/.github action to v1.15.1 ([#19](https://github.com/rknightion/grafana-cloud-org-insights/issues/19)) ([cf9328d](https://github.com/rknightion/grafana-cloud-org-insights/commit/cf9328d36f7d721432109893cb074213eb9c7a8b))
* **deps:** update rknightion/.github action to v1.17.0 ([#20](https://github.com/rknightion/grafana-cloud-org-insights/issues/20)) ([69ffa99](https://github.com/rknightion/grafana-cloud-org-insights/commit/69ffa99d297153682341c7969f49875953134cfe))
* **deps:** update rknightion/.github action to v1.17.1 ([#21](https://github.com/rknightion/grafana-cloud-org-insights/issues/21)) ([d74b1aa](https://github.com/rknightion/grafana-cloud-org-insights/commit/d74b1aa0438ab076d2bdd6fc1bab45fe6ba90aa7))
* **deps:** update rknightion/.github action to v1.18.0 ([#23](https://github.com/rknightion/grafana-cloud-org-insights/issues/23)) ([d4cac65](https://github.com/rknightion/grafana-cloud-org-insights/commit/d4cac65cd1fdf9a5cca609c0ffb47b0f999c8921))
* **deps:** update rknightion/.github action to v1.20.0 ([#25](https://github.com/rknightion/grafana-cloud-org-insights/issues/25)) ([18687b4](https://github.com/rknightion/grafana-cloud-org-insights/commit/18687b413832a34f62523d522c41a1b774dec553))
* **deps:** update rknightion/.github action to v1.21.0 ([#26](https://github.com/rknightion/grafana-cloud-org-insights/issues/26)) ([8dd3106](https://github.com/rknightion/grafana-cloud-org-insights/commit/8dd3106caa294384f361a8299766b91bc92f556f))
* **deps:** update rknightion/.github action to v1.21.1 ([#27](https://github.com/rknightion/grafana-cloud-org-insights/issues/27)) ([ee702b1](https://github.com/rknightion/grafana-cloud-org-insights/commit/ee702b135ca579e5e61d491a7a58d539d0c72621))
* **deps:** update rknightion/.github action to v1.22.0 ([#28](https://github.com/rknightion/grafana-cloud-org-insights/issues/28)) ([cc6b97d](https://github.com/rknightion/grafana-cloud-org-insights/commit/cc6b97dc8604c918c2585b69366a20da9875dc16))
* **deps:** update rknightion/.github action to v1.23.0 ([#29](https://github.com/rknightion/grafana-cloud-org-insights/issues/29)) ([f26a31f](https://github.com/rknightion/grafana-cloud-org-insights/commit/f26a31fbe6bff5acc1de4bfe37eb2358e7c5eb0b))
* **deps:** update rknightion/.github action to v1.24.0 ([#31](https://github.com/rknightion/grafana-cloud-org-insights/issues/31)) ([00c92ac](https://github.com/rknightion/grafana-cloud-org-insights/commit/00c92ac4a6ea01961285f49f4f1d19d8d67b5472))
* **deps:** update rknightion/.github action to v1.25.0 ([#34](https://github.com/rknightion/grafana-cloud-org-insights/issues/34)) ([97d18a0](https://github.com/rknightion/grafana-cloud-org-insights/commit/97d18a0ac6366e4a469e48caebd7656a63a5f8a2))
* **deps:** update rknightion/.github action to v1.25.2 ([#35](https://github.com/rknightion/grafana-cloud-org-insights/issues/35)) ([8d3a14b](https://github.com/rknightion/grafana-cloud-org-insights/commit/8d3a14bc2a2adc06d583bdcd29313e5923e909f3))
* **deps:** update rknightion/.github action to v1.25.3 ([#36](https://github.com/rknightion/grafana-cloud-org-insights/issues/36)) ([238f578](https://github.com/rknightion/grafana-cloud-org-insights/commit/238f578db8118bda12aacfaa32b24ef5ee53629b))
* **deps:** update rknightion/.github action to v1.9.8 ([#15](https://github.com/rknightion/grafana-cloud-org-insights/issues/15)) ([ceb9da0](https://github.com/rknightion/grafana-cloud-org-insights/commit/ceb9da08a7b5012bb3f0dc19cd9d0aba64ea298c))
* **deps:** update rknightion/.github action to v1.9.9 ([#16](https://github.com/rknightion/grafana-cloud-org-insights/issues/16)) ([60ed2ab](https://github.com/rknightion/grafana-cloud-org-insights/commit/60ed2ab8f7b2cba8d5597a9fbadde6ea01c9e93e))
* **docs:** drop the dead [backlog] table from docs.toml ([82c1fce](https://github.com/rknightion/grafana-cloud-org-insights/commit/82c1fce3e5e896ab02529a98557050b213d70558))
* exclude private campaign state from dash scan ([9f697e6](https://github.com/rknightion/grafana-cloud-org-insights/commit/9f697e681a9b992830fadaf4e54db1e995493261))
* finalize GCI-0021 ([a912097](https://github.com/rknightion/grafana-cloud-org-insights/commit/a9120979c44bed60b678479976c468751138011e))
* gitignore .pi/ for loop-pi runs [skip ci] ([d62223b](https://github.com/rknightion/grafana-cloud-org-insights/commit/d62223b86175a65c6f4066295fb4acd1ad5a949e))
* migrate task surface to just ([a28e9fa](https://github.com/rknightion/grafana-cloud-org-insights/commit/a28e9fa1449465282bca66d94f5779cca49717ca))
* park adaptive traces route discovery ([3b88c2e](https://github.com/rknightion/grafana-cloud-org-insights/commit/3b88c2ec899fa1860b3988aae6d42abca18a05a8))
* record the integration-dashboard decision and verify the unscoring figures ([c044d17](https://github.com/rknightion/grafana-cloud-org-insights/commit/c044d1764dc3345b62661d6f8f20fe226ec293fa))
* **reviews:** declare linked repositories for cross-repo review context ([c30af27](https://github.com/rknightion/grafana-cloud-org-insights/commit/c30af276a31138f3f7187ce838c3aa2f56355ed5))
* settle the two service-register classification decisions ([9efd736](https://github.com/rknightion/grafana-cloud-org-insights/commit/9efd736c4173f83c41a67a58d4048ec16aefaf36))
* track per-stack retention policy status ([01e9153](https://github.com/rknightion/grafana-cloud-org-insights/commit/01e91530b16d8219976a18ce1bc27c5cc76d2256))
* track the Pillar K review findings as backlog items ([f8bdecc](https://github.com/rknightion/grafana-cloud-org-insights/commit/f8bdecc5f350f34c35c0aae8f6d4d3025d175f6d))

## [0.2.1](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.2.0...v0.2.1) (2026-08-25)


### Bug Fixes

* preserve empty Pyroscope measurements ([1ecd814](https://github.com/rknightion/grafana-cloud-org-insights/commit/1ecd8146610695610c771b43c39c2ce77256866b))


### Miscellaneous

* Configure Renovate ([a7c036f](https://github.com/rknightion/grafana-cloud-org-insights/commit/a7c036fe62fbe24d38ad3df37b7f8666dd64a902))
* **deps:** update actions/setup-python action to v7 ([#8](https://github.com/rknightion/grafana-cloud-org-insights/issues/8)) ([e48db3b](https://github.com/rknightion/grafana-cloud-org-insights/commit/e48db3bc5d2f2685abc1ac48d942207cd9c220f9))
* **deps:** update dependency python to 3.14 ([#7](https://github.com/rknightion/grafana-cloud-org-insights/issues/7)) ([e0f113d](https://github.com/rknightion/grafana-cloud-org-insights/commit/e0f113d79acaaf4c2f33be59487a8ff12f3b897d))
* **deps:** update opentofu/setup-opentofu action to v1.0.8 ([#5](https://github.com/rknightion/grafana-cloud-org-insights/issues/5)) ([1b283d6](https://github.com/rknightion/grafana-cloud-org-insights/commit/1b283d6d44e9027a3fecff56831e5f8471b28abf))

## [0.2.0](https://github.com/rknightion/grafana-cloud-org-insights/compare/v0.1.0...v0.2.0) (2026-08-25)


### Features

* add observed estate coverage dashboard ([cceb356](https://github.com/rknightion/grafana-cloud-org-insights/commit/cceb35616673407b448ccdbd7a07e0bbce4d7037))
* add observed estate coverage pillar ([efccdd1](https://github.com/rknightion/grafana-cloud-org-insights/commit/efccdd160a98da041a7e917d190a7052285fa4b8))
* add observed footprint panels ([a9821b0](https://github.com/rknightion/grafana-cloud-org-insights/commit/a9821b0d498dc730c70cd3fbce0ad94bbf13ec01))
* add technology asset registry ([4b19257](https://github.com/rknightion/grafana-cloud-org-insights/commit/4b192577e016fd79760f35a579d4fdd28d126b57))
* complete Pillar K value capture ([f94a5cb](https://github.com/rknightion/grafana-cloud-org-insights/commit/f94a5cbdca3c4cc5bda6017adcd6ae4c174a313e))
* inventory observed signal labels ([63ff625](https://github.com/rknightion/grafana-cloud-org-insights/commit/63ff625365d2549ec724cc92c80d9a43b1beb372))


### Build and CI

* bump the broker-token action pin ([4a0786c](https://github.com/rknightion/grafana-cloud-org-insights/commit/4a0786c89a6acae8619acd00b952f66aad641e74))


### Documentation

* make the runbook a procedure a new deployment can be built from ([11b6b47](https://github.com/rknightion/grafana-cloud-org-insights/commit/11b6b4782786eb75a1356243ec24d198e6afbd81))
* publish the docs site to the m7kni.io hub ([3f38b9a](https://github.com/rknightion/grafana-cloud-org-insights/commit/3f38b9a42cf9dc0d4c43b33bcdd05c25255f3b37))
* record v0.1.0 publication evidence ([b69b180](https://github.com/rknightion/grafana-cloud-org-insights/commit/b69b1801f10240a02bd52dff70463ae619762746))
* use the spaced hyphen, not the em dash ([28a3e18](https://github.com/rknightion/grafana-cloud-org-insights/commit/28a3e18383397119e1aedaf8ef78216bfa4f7eda))


### Miscellaneous

* close completed Pillar K tasks ([30e47fc](https://github.com/rknightion/grafana-cloud-org-insights/commit/30e47fcb80abe646593c3f9b72902f4c234c1913))

## 0.1.0 (2026-08-24)


### Documentation

* record clean repository recreation ([ab93044](https://github.com/rknightion/grafana-cloud-org-insights/commit/ab93044062cbda0f5b8141d2cd2391440c943682))
* record GitHub history purge blocker ([f64d073](https://github.com/rknightion/grafana-cloud-org-insights/commit/f64d073aa70d572320d38a2a1e03fcf08441c5ae))
