# Literature refresh for Paper 3 (harm budget), 2026-12-15 (ledger K14)

Repeat of the searches of 2026-11-19 and 2026-12-14. Three standard web searches (conservative bandits with delays and a harm budget; anytime-valid certification of model updates with rollback and selective labels; safe challenger replacement with delayed labels). Abstract pages of the five nearest records were read on this date (arXiv HTTP 200); full texts were not read, so every comparison in Table `related` is limited to what the abstracts state.

## Records checked
| Record | Verified title / authors / first submission | Rollback | Switching fees | Delayed labels | Bound on cumulative realised harm of a switch |
|---|---|---|---|---|---|
| 2512.18390 The Challenger (Digalakis, Perignon, Saurin, Sentenac; v1 20 Dec 2025, v2 16 Jul 2026) | matches refs.bib | no | switching costs (economic) | no | no (regret against an oracle) |
| 2605.12947 When Should an AI Workflow Release? (Cho, Sun; 13 May 2026) | new bib entry | no | no | no | no (release decision) |
| 2605.20270 Conformal Selective Acting (Khosravi, Huo; 18 May 2026) | new bib entry | no | no | no | no (selective risk of actions) |
| 2605.23351 Prudent-Banker (Hu, Cai, Vlatakis-Gkaragkounis; 22 May 2026) | matches refs.bib | no | regret cost against a baseline | delayed bandit feedback | nearest analogue: regret against a safe baseline |
| 2603.08578 Drift-to-Action Controllers (Lamaakal et al.; 9 Mar 2026) | matches refs.bib | yes | intervention costs | yes | no (current risk; safety violations reported empirically) |

## Result
No new record found that bounds the pathwise cumulative harm of a reversible promotion with switching fees, a rollback reserve and delayed, sampled or missing labels. Two release-gating papers (2605.12947, 2605.20270) were added to the related-work table. The ICLR 2025 conservative contextual bandits paper (Deb, Ghavamzadeh, Banerjee) appeared in search results; it extends the conservative-bandit constraint and was not added, because it falls under the conservative-bandit family already cited and the search snippet did not give its title or venue details precisely enough to cite.

## Limits
Abstract-level verification only. The authors should repeat the search just before submission and read the full texts of Drift2Act, Prudent-Banker and CMAS before the final claims about them are fixed.
