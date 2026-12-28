# chriz-sod-remix — Feature Inventory

**Living reference doc** (started 2026-07-10; release inventory updated 2026-12-28).
Single deduplicated view of the
mod: code/component reality drives status; design detail is folded into the matching
component. This is INVENTORY, not decisions — decisions live in
`docs/01-remix-wishlist.md` and `docs/design/`.

Source-of-truth files: `chriz-sod-remix/setup-chriz-sod-remix.tp2` (**49 component
declarations in seven groups** for v0.6.20),
`docs/01-remix-wishlist.md` (scope anchor),
`docs/design/wave1/`, and `docs/design/chapters/`.

---

## 1. Implemented in source — v0.6.20

Release **v0.6.20**. This section describes release source, not a claim
that every component is installed or natively accepted.
Isolated Combined playtest results are recorded separately below.

**v0.6.20:** live Challenge Mode toggle support for Boareskyr bridge Insane
mage sequencers (`256`/`257`) via `CBR_CHM_BRIDGE_SEQ_OFF`, with live runtime
escrow (`CSR256_SEQUENCE = 3`; staged `0 -> 4 -> [5 ->] 3` for aliased slots),
escrowed ordinary fallback when disabled or `!DifficultyGT(HARD)`, zero
dependence on incoming `.CRE` prepared counts, and v0.6.19 legacy state-`1`
save compatibility.

**v0.6.19:** true direct `BD0103` start (`140`/`145`/`160`), opening palace
guidance & post-War-Council Korlasz (`150`/`170`/`180`), silent consolidated
`op104` XP (`175`–`177`/`215`/`220`/`225`/`260`–`270`), Branwen fresh-SoD &
`#294` SoA direct-start guards (`198`/`294`), and pre-SoD `#910` 3-choice EEex
in-game Skip modal (Play SoD / Skip Keep XP / Skip +250,000 XP, Challenge Mode
flags, `BGDIALOG.2DA` + `csrskhnd` handover). Live-verified across 5 EET 2.7.3.0
quiet-lab scenarios.

**v0.6.18:** carried BG1/SoD companion continuity fixes across `110`, `115`, `198`
and `210` (spawn gates, camp moves, Wardstone portal re-entry, Spellstone Khalid
interjections, `BDPFAUG`/`BDTROLL2` guards), plus post-Siege-Break Boareskyr Bridge
exit/rest lockdown, assault journal entry and guaranteed timer-expiry `GameOver` in
`256`/`258`.

**v0.6.17:** every component writes its decided result over whatever the game files
hold; edited or missing input no longer stops, warns or skips it.

**v0.6.16:** 290 checks the shape of every `BD4300` block that sets the victory
remarks' timer, whoever added it, and shortens all of them to 2 seconds instead of
expecting exactly the 17 vanilla remarks plus Aura's; a stray or second setter,
any other write of the timer and a script without remarks still stop the install.
265, 135, 140, 200, 245, 256 and 266 read their timer names from the game's own
`GTIMES.IDS`. A Chriz Easy BG lab with Sirene NPC for BG:EE installed and played
the ending on engine 2.7.3.0. Open: verifier gaps
([#36](https://github.com/Chrizhermann/chriz-sod-rebalance/issues/36)) and the
skipped `bdcut61` ([#37](https://github.com/Chrizhermann/chriz-sod-rebalance/issues/37)).
See [the v0.6.16 report](releases/v0.6.16.md).

**v0.6.15:** 256 accepts Tweaks Anthology's summon fog effect (`CDTFOW`, from
`cdtweaks` 3500) on its elemental donors and leaves it out of the hostile clones;
any other shape of it, and every other unknown effect, still stops the install
([#31](https://github.com/Chrizhermann/chriz-sod-rebalance/issues/31)). See
[the v0.6.15 report](releases/v0.6.15.md).

**v0.6.14:** EET-only choice 292/293/294 hands Imoen over into Shadows of Amn:
her SoD gear goes through EET's import rules, she keeps only her BG2 belt, and she
becomes EET's `IMOEN10` plus her tome boosts (292), continues as taken along (293)
or dual-classes at her SoD thief level (294, EEex). All three passed the lab on
engine 2.7.3.0; a dead Imoen at the end of SoD is still open. See
[the v0.6.14 report](releases/v0.6.14.md).

**v0.6.13:** component 198 adds early BG1 companion recruitment and earlier
palace Skie; 177 lets the player report Korlasz to Liia after the first night;
285 replaces the Avernus lift with a portal and bounds the final battle.
Relocated 170/900 loot keeps its original identification state. All are
offline-checked only; in-game checks belong to the next collection test pass.
See [the v0.6.13 report](releases/v0.6.13.md).

**v0.6.10:** component 115 adds the approved Khalid/Jaheira Bridgefort continuity
treatment. The corrected BD2000 arrival, normal wardstone transport and Adirran
briefing passed with Khalid remaining controllable. Save 954 preserves his party
allegiance 2; native reload and later quest branches are not accepted. The user
authorized shipment; Wynan's separate observation remains a non-blocking sidenote.
See [the continuity record](plans/2026-09-10-khalid-continuity.md) and
[v0.6.10 release report](releases/v0.6.10.md).

**v0.6.9 additions and corrections:**
135 keeps URE2 without dead magic and misleading descriptions; 235 repairs older
Ymori cuts while preserving native quest staging; 265 puts Mizhena's amulet in
BD5000's existing corpse, removes the BD5110 Guardian and Shadow
Aspect's Shadowed Soul summons. Fresh 230 now has 97 cuts and 23,100 party XP;
235 corrects the older award. With 265, the coalition award is 106,800 party XP.
Fresh 175 pays the approved flat 22,000 per character on every difficulty;
append 176 to update an older 24,000 award. Previously paid XP is unchanged.
See [approved scope and save boundaries](design/wave1/07-filler-triage.md).

Regular bridge component256 retains Haste, current difficulty tiers and prompt
Bence arrival without sequencers. Optional257 adds only the two Insane sequencers.
Default-selected266 makes Shadow Aspect's Insane Mislead finite. Component197
includes native-tier XP catch-up, dialogue routing and movable-potion corrections
for Skie. The live appearance issue after palace rest remains unresolved.

Seven install GROUPs in the WeiDU UI: **@1000** Wave-1 global levers, **@1001**
Prologue-city, **@1002** Coast Way, **@1003** road north, **@1004** coalition camp,
**@1005** ending, and **@1006** Extra Challenge. Components patch installed resources and add guarded private
resources where needed; nothing is uninstalled. Resource and dependency checks
require the appropriate SoD content; repair 291 and optional skip 910 require EET.
Selection depends on prerequisites and installed history. Fresh versions include
the corrections offered by older-install updates176/235/291; choose one of 900/901
and add optional257 or supported EET-only910 as desired. Earlier 31-selection and
32-dev-row figures were historical snapshots, not the current inventory or a
recommended universal selection. The live install is not the implementation target.

### Global levers (Wave 1 — GROUP @1000)

| # | Feature | What it does | Deps |
|---|---------|--------------|------|
| 100 | Rest-ambush felt-rate 5× reduction | Remaps each area's `.are` day/night rest-% down ~5× (via `restmap.tpa`) across the 30 areas with an active rest table; the engine rolls per in-game hour, so listed 6–18% = felt 39–80%/8h → knocked to felt ~8–15%. Reads current value (composes with other mods); leaves BDNOREST cancellers + empty tables. Changes **frequency only**, not pack size. | pred `bd0120.are` |
| 110 | Keep all companions at SoD start | Strips the 28 BD0103 `LeaveParty()+DestroySelf` dismiss blocks (29 names) so the whole BG1 party carries into SoD; +9 recruiter-site EXTEND_TOP skip-blocks (BD0101/0108/0110/0111/1000/2000/2100/7000/7100) suppress duplicate recruit-spawns / Dorn gear-grab for kept members. | pred `bd0103.bcs` |
| 115 | Khalid's Bridgefort continuity (v0.6.10) | Adirran supplies carried-Khalid briefing and command choices; original commander route remains otherwise. Conditional dialogue/journals/banter and scene guards cover Khalid/Jaheira. Corrected entry, wardstone transport and briefing passed with normal Khalid control, also preserved in save 954. Native reload and later quest branches remain unverified. | REQUIRE 110; before first BD2000 entry |
| 120 | Remove the hooded man (mid-campaign) | Excises Irenicus from his 5 mid-campaign scenes (BD0103 bedside, BDCUT10/11 interrogation vision, BDCUT28 Bhaal-vision, BD5100 cameo, BDSCRY/BDIMOEN dangling options). Sets nothing the endgame reads; component 290 removes the endgame chain. | pred `bd0103.bcs` |
| 130 | Skip the four chapter rest-dreams | EXTEND_TOP on BDBALDUR.bcs pre-sets `bd_ddd=4` (natural post-all-dreams value) so PLAYER1D's dream launchers never fire; the four nights become ordinary rests. PLAYER1D.BCS left untouched (EET-compat). | pred `bdbaldur.bcs` |
| 135 | Assassin ambush without dead magic (default selected) | Retains the scripted encounter while removing repeated dead-magic effects and misleading descriptions/companion remarks. The user's spellcasting/persistence sample passed; this was not a full travel/combat/rest test. | pred `bd0063.are` and guarded encounter resources |

### Prologue — city (GROUP @1001)

| # | Feature | What it does | Deps |
|---|---------|--------------|------|
| 140 | Skip the Korlasz dungeon (instant exit) | Productionizes Beamdog's debug-skip: party lands in BD0120 so all bootstrap runs, BDINTRO staging is gutted, default journal chain + `bd_plot=50` written, `bdcut00z` fired via EXTEND_BOTTOM (so EET Bhaalspawn grants fire first); black-cover fade. **Foundation of the whole prologue pass.** | pred `bd0120.are` |
| 145 | No auto-granted starting party | Removes the 9-NPC + Safana fresh-pool `JoinPartyOverride` joins so a fresh/imported-into-fresh SoD start wakes solo; continuous BG1→SoD path (comp 110) untouched. *(Declared after 150 in the tp2 → installs after 150.)* | REQUIRE 140 |
| 150 | No assassination night, crusade council | "Strangle-by-flag" kills the first-night palace assassination; 14-day timeskip moved behind a "retire for the night" servant choice (csrserv); BD0100 night-ambush set swept; BD0102 council re-gated LT52 → exactly `bd_plot=51`, crusade-only, captured-assassin corpse dropped. **Prereq for 160/180/185/190/195.** | pred `bd0120.are` |
| 160 | Imoen stays and is recruitable | Imports keep build/XP/gear (defused BD0120 strip → parked → swapped into bedroom); fresh starts get `csrimo` BG1-chassis clone (XP floor 64k); BDDIALOG IMOEN2 row re-pointed to `csrimoen`; adds the XP catch-up ladder vanilla omits for Imoen. | REQUIRE 140+150 |
| 170 | The Korlasz jailbreak | Re-timed BD0116 fight on vanilla rematch scaffolding: rebuilt `csrkorl` (Mage 12, Slow+Confusion+Glitterdust sequencer) + named 6-member crew (Hasska/Vhast/Sillune/Porios/Grit/dying Fist) carrying the re-homed dungeon loot; difficulty-branched roster; HARDEST buff layer resolved by spell NAME; SCS detect-and-adapt. Stairs-top BD0102 hint beat re-times the trigger. v0.6.13: relocated loot keeps its original instance's identification state instead of arriving identified. | REQUIRE 140 |
| 175 | XP ledger: Liia's reward after the jailbreak | Approved 2026-09-08: **22,000 per character on every difficulty**, as one quest reward at Liia's return-beat close. Uses six `AddXPObject` actions before DestroySelf, with the existing one-time gate. The earlier released 24,000 award is superseded; the recount is in research/23. | REQUIRE 170+180 |
| 176 | Existing Liia reward update | Append-only update from 24,000 to 22,000 per character, preserving the dialogue and once-only delivery. Already-corrected rewards remain unchanged. Does not deduct previously paid XP. | REQUIRE 175 |
| 177 | Report Korlasz to Liia after the first night | Liia's ordinary and departure-day greetings offer the unpaid report after the council. Both report routes share `CSR_KORL_RET=2` and pay 22,000 XP per present party member once; the journal stays pending until reported and a one-time reminder repairs unpaid city saves. Forced council/departure speeches unchanged. Offline compile checks only. | REQUIRE 175+180; after 176 if present |
| 180 | Celebration + Caelar's proclamation | Victory beat on first walk into BD0102 (nobles + Fist dressing w/ click-dialogs, Liia toast / Belt seconds, BG1 register, palace locked for the night); opens the jailbreak-quest journal and hands over Caelar's proclamation naming the Bhaalspawn (`csrpam`); Liia return beat + Fist march after the jailbreak. | REQUIRE 140+150 |
| 185 | Entar Silvershield removed (stays dead) | Unspawns his plot-51 war-council appearances (2 spawn coords, 14 staging actions, count-guarded); rebuilds the plot-56 departure send-off around Belt; drops his roll-call name + the "weren't you killed?" resurrection reply. Component 290 false-gates the last BDPALACE reference; the unreachable trial files stay on disk. | REQUIRE 140+150 |
| 187 | Assassination night set never spawns | Schedule-zeroes the nine always-placed BD0100 night actors (Corwin, three assassins, two guards, three corpses), preventing the one-frame render/pop that comp150's script sweep could not stop. The sweep remains as protection for saves with BD0100 already baked. | REQUIRE 150; pred `bd0100.are` |
| 190 | Skie's second-night bedroom visit removed | A Skie-free dawn wake mirrors the two BD0103 night blocks and pre-sets `BD_MDD005=1` so they can never fire (party sleeps to dawn, `bd_plot` 54→55 as before); BDSKIE night root (state 16) sealed with False(). | REQUIRE 150 |
| 195 | Assassination/poison references scrubbed | Zero-new-text cleanup after 150: reply/state False() gates + 2 ALTER_TRANS re-routes (BDSCHAEL 227 retire-commit moves onto the "ready to march" reply + EXIT; BDLIIA 13 "how fares Imoen?" → training advice) across Corwin/Eltan/Edwin/Liia/Fist/debug. de Lancie supply-poison quest explicitly out of scope. | REQUIRE 150 |
| 197 | Skie: talk-to-join recruit at the palace | Entar-death recruitment, native SoD companion XP tiers based on protagonist XP, corrected condolence/rejoin routes, and movable stock SCS invisibility/Freedom potions with unchanged mechanics. No unconditional 250k floor or lowering existing XP. Retires her incompatible SoD plot handlers while preserving the joined actor. Estate/gear inheritance remains deferred. | REQUIRE 150+185+210 |
| 198 | Early BG1 companions; Skie before the first rest | Skie stands at BD0102 [600,510] before the first rest with context-neutral early lines. Yeslick, Branwen and Ajantis outside the palace; Coran and Garrick at the Elfsong (BD0110/BD0109); Kagain, Alora and Xan in BD0020; Tiax in his BD0104 cell; Kivan and Shar-Teel at BD1000. Saved actors keep build, gear and spellbook; known deaths prevent replacements; fresh starts use installed BG1 level-5/6 donors and normal SoD join XP. Dismissed recruits follow BD1000, BD7100 and BD3000. The Coran/Safana argument is retired. Round 2 (Faldorn, Quayle, Eldoth, Xzar, Montaron) deferred. Offline compile checks only. | REQUIRE 110+197 |

### Optional full SoD skip (GROUP @1001)

| # | Feature | What it does | Deps |
|---|---------|--------------|------|
| 910 | Offer to skip SoD at palace arrival (experimental) | After continuous BG1 import, a confirmed Yes keeps inventory carried for EET's original BG2 handoff and awards 250,000 protagonist XP once in AR0602; confirmed No continues SoD. Imported Imoen belongings are included, loose ground loot is not. Native six-person Yes accepted with saved XP/import evidence; visual polish and broader variants remain follow-ups. Installed in the isolated copy, not the designated dev/live target. | EET + EET_end; REQUIRE 110+140+150+160; before first palace arrival |

### Coast Way (GROUP @1002)

| # | Feature | What it does | Deps |
|---|---------|--------------|------|
| 200 | Coast Way Crossing: fewer spiders, fairer bridge | Cuts the 8-spider west installation (appearance dword zeroed) + the Spiders02 re-arm point + the two west web traps (east group stays); drops the bridge wall-of-force from BDCUT14; interrupt timer THREE_ROUNDS → FIVE_ROUNDS. | pred `bd1000.are` |
| 210 | Coast Way Forest removed; Rasaad recruits at camp | Zeroes BD7000's static WMP visibility flag (the only reveal) → area permanently unreachable; Rasaad's spawn state machine cloned to the BD1000 Fist camp `[640.3690]`; the Skie sub-quest dies with the area. Save-baked worldmaps keep BD7000 visible on in-flight saves (harmless). **Prereq for 900/901.** | pred `bd1000.are` + `bd7000.are` |
| 215 | XP ledger: BD7000 removal compensated | Closes comp210's ledger hole: BD7000 carried 20,665 party XP (orc warband 3,165 + Tsolak kill 8,500 + the 9,000 stake quest — one award; the ×12 in BDISABEL.dlg is reply-branch duplication). **16,500 party-total** (80%; ≈2,750/char at 6) riding the guaranteed chapter-9 transition award in BD7100.bcs. Shipped 2026-07-13. | REQUIRE 210; pred `bd7100.bcs` |
| 220 | Dwarven dig site re-garrisoned | Cuts ~169 pre-placed undead (BD1100 69 / BD1200 100 + 11 moves) to a designed shape: 1 horde room, an honor guard (2 mummies + 2 elite skeleton warriors) standing on the vacated "Drowned in Blood" coords before the lich (2026-07-10 polish — literal replacement per the locked placement rule), pushover groups, umber-hulks-only dig monsters; no-save cheese hard-banned; 80% of cut kill-XP returns as one **106,700 party-total** chunk on the lich clean-kill (engine-divided like the kill XP it replaces; ≈17,783/char at 6 — unit-corrected 2026-07-12). Quest wiring (Semahl, Deepvein, Coldhearth) preserved. | pred `bd1100.are` + `bd1200.are` |
| 225 | Scrying pool: one text-only Caelar omen | Requires all three Silver Scepters and both Essences; keeps the 3,000 party-total scepter reward, then consumes both Essences atomically, shows the approved abstract Caelar text, grants 1,000 XP once to Player1–6, and leaves the pool permanently dormant. The cut wight stays cut and its vial moves to `Sarcophagus01`; all Imoen/Caelar/Hooded picker routes and cinematics are unreachable. **Fresh no-Aura EET install verified; focused runtime/save-reload accepted 2026-09-05. Natural acquisition pending.** | REQUIRE 120+220; pred `bd1200.are` + `bdodscry.bcs` + `bdscry.dlg` |
| 245 | Coast Way bridge: wall removal is skip-proof | Patches CUTSKIP's mirrored BDCUT14 end-state so skipping the scene cannot re-raise comp200's removed force wall or restore the vanilla three-round timer; keeps the wall gone and the timer at FIVE_ROUNDS. Establishes the rule that every BDCUT patch must audit CUTSKIP. | REQUIRE 200; pred `cutskip.bcs` |
| 900 | Treasure from removed content: **collect** | Mod-wide treasure choice, "collect" flavor: the BD7000 loot (Gemblade+1, Suncatcher+2, Boot-and-a-Half of Speed, Wand of Paralyzation ×5, Ring of Free Action, SODTRE08 ×2 / 09) lands in camp chest Container009 `(509,3220)`; sets `csr_keep_treasure=1`. v0.6.8 preserves existing chest items and metadata instead of requiring one vanilla sword; covered by synthetic public-installer tests. v0.6.13 no longer forces identification; the original instance's state is kept. | SUBCOMPONENT @902 (XOR 901); REQUIRE 210 |

Component 901 is the mutually exclusive alternative: remove the treasure with
BD7000 and set `csr_treasure_removed=1`. Its selection depends on the player's preference.

### The road north / Ch. 9 (GROUP @1003) — quick-win pass, shipped 2026-07-11

| # | Feature | What it does | Deps |
|---|---------|--------------|------|
| 230 | Road north: fewer, cleaner enemy camps | 97 main-line trash cuts across BD7100/BD2000/BD2010, preserving siege/story actors and Ymori's native quest staging. The corrected cut ledger is 28,850 kill XP; compensation is **23,100 party XP** once on Boareskyr resolution. Earlier versions cut Ymori and awarded 23,200; append235 to correct that older installation. | pred `bd7100/bd2000/bd2010.are` |
| 240 | Forest of Wyrms: bugbear cave removed, temple behind the dragon | Retargets the only two BD7220-bound travel regions at each other (BD7210 `TranBD7220` → BD7230 `ExitBD7220`, BD7230 `TranBD7220` → BD7210 `ExitBD7220`; names kept so `EscapeAreaObject` still works — the temple's fleeing cultist now runs into the dragon cave). BD7220 = unreachable, file untouched, reversible; spectacles gimmick survives (bdmisc01 lives on BDZAVIAK/BD0109). Plus BD7200 28 cuts (bugbear door-guards/displacers/wolves/small spiders; wyverns+phase spiders+hill giant stay) and the 6 post-Neothelid invisible ambushers (BD7230AM goes inert; loot mundane). 28,395 ledgered (incl. 14,810 from the cave) → **+22,700 party-total** once-block (≈3,780/char at 6; unit-corrected 2026-07-12) on the Neothelid kill. | pred `bd7200/7210/7220/7230.are` |
| 250 | Morentherene: a real dragon on Hard/Insane | Two CREATE-built stat spells applied asleep via vanilla's own ApplySpellRES delivery (EXTEND_TOP bd7210.bcs, difficulty-gated once-blocks). Hard+: +56 HP (168), AC −6, THAC0 −2, saves +3, MR 35. Insane stacks to: 230 HP, AC −9, THAC0 −4, saves +5 total, MR 50, 4 APR. Breath/wing buffet/AI untouched (SCS-safe); Core and below vanilla. Baseline verified: 112 HP, AC −1, THAC0 2, saves 5–8, MR 15. | pred `bd7210.are` + `bdmorent.cre` |
| 255 | Boareskyr battle: durable explosive barrels (legacy) | Raises BDKEGX from 25 to120 HP and from0% to75% fire resistance; scripted story destruction remains possible. This older stopgap is superseded by256's elemental finale. Existing255 installations can retain the row and append256. | pred `bd2000.are` + `bdkegx.cre` |
| 235 | Preserve Ymori after older road cuts | Restores only the quest actor/staging lost to an older 230 cut and corrects future road-north payouts to 23,100 party XP. Fresh 230 already preserves that actor and uses the corrected award. | REQUIRE 230 |
| 256 | Boareskyr elemental finale | Two mages (level13 below Insane, level14 on Insane), two veterans and four tiered elementals replace both old finale routes. Haste on enemy sight, finite defensive recasts, shared engagement and prompt Bence aftermath; no sequencers in regular mode. Cleaned day/night art, fixed 4,520 XP. Includes the difficulty-scaled collapse timer described under 258. | before first BD2000 entry; independent or append after 255 |
| 258 | Add the bridge collapse timer to an older 256 | Story Mode: no timer. Easy/Normal/Core/Hard/Insane: 10/8/7/6/5 unpaused minutes; LoB initially 5. Three overhead/log warnings with rocks and shakes, six demolition enemies stop it, simple fade/game over on expiry. Fresh 256 already includes this; 258 then makes no resource changes. Native acceptance pending. | REQUIRE 256; append without uninstalling; prefer a pre-fight save |

### Extra Challenge (GROUP @1006)

| # | Feature | What it does | Deps |
|---|---------|--------------|------|
| 257 | Insane bridge sequencers (optional) | Adds fire Dispel Magic with SR / Remove Magic without SR then Flame Arrow, and earth Greater Malison then Slow. Recompiles `CSR26FMX.BCS` and `CSR26CMX.BCS`, updates the two Insane mage AI pointers, and rebuilds missing `CSR26FMI`/`CSR26CMI` clones via `#256`'s factory. Scripts are independent of incoming `.CRE` prepared counts; `#257` is byte-identical whenever `SPELL.IDS`, `PROJECTL.IDS`, `SPLSTATE.IDS`, `.SPL`/`.PRO` metadata, and Spell Revisions marker state match `#256`, so only the two `.CRE` pointers change. Building on `origin/master`'s unconditional Insane runtime reservation (`0 -> 1 -> 2`), `v0.6.20` adds live `CBR_CHM_BRIDGE_SEQ_OFF` gating, live `RemoveSpellRES` escrow (`CSR256_SEQUENCE = 3`, staged `0 -> 4 -> [5 ->] 3` when slots alias, zero `Continue()` on reservation/cancel/advance transitions) before opening prep, Fire's Haste, defenses, Breach, and ordinary offense so remaining book entries are genuine spares. Ordinary-eligible escrowed copies return via fallback blocks when `CBR_CHM_BRIDGE_SEQ_OFF = 1`, `!DifficultyGT(HARD)`, or a staged probe falls short, using interruptible `SpellNoDecRES` for ordinary combat delivery (defenses, Breach, offense; without `dispel_safety` blocking single-target Flame Arrow) and `ReallyForceSpellRES` only for opening prep, Fire's opening Haste, and sequencer release. Opening-prep `CSR256_PP*` blocks require `CSR256_PSPLIT = 1` (set on `CSR256_PREP = 0 -> 1`) so legacy `v0.6.19` saves loaded at `PREP = 1` skip them. Fire's Dispel/Remove Magic slot is sequencer-only; Flame Arrow and Control's Greater Malison/Slow remain usable in ordinary combat. | REQUIRE current256 resources; before new bridge actors spawn |

### The coalition camp / Ch. 10–12 (GROUP @1004) — quick-win pass, shipped 2026-07-12

| # | Feature | What it does | Deps |
|---|---------|--------------|------|
| 260 | Coalition camp arc: fewer, cleaner enemies | 183 cuts / 129,495 XP across the scouting maps: BD7300 119 of 139 hostiles (beetles/boars/displacers/hobgoblins/orogs/wolves/ogre camp; hill giants 10→3+leader, phase spiders 7→4; the nymph pocket + its dead-orog field, ettins, elite spiders, all neutrals stay), BD7400 21 (beetles, banned bone bats + shadowed soul, burning skeletons 9→4), BD7310 1 (banned Unsleeping Guardian), BD5000 32 (displacer pack, orc camp, greater wyverns 4→1; crusader camp + Murs' 12k ogre quest untouched), BD5100 10 (corrupted-grove pockets B/C thinned, pocket A intact; myconids + all neutrals stay). **+103,600 party-total** (≈17,270/char at 6; unit-corrected 2026-07-12) riding the guaranteed ch-11 transition 20k in BD4000.bcs. | pred 5×`.are` + `bd4000.bcs` |
| 265 | Quest loot and missed creature-ban corrections | Places Mizhena's amulet in BD5000's existing `Dead_fighter`, removes the missed BD5110 Guardian and two scripted Shadowed Soul summons, and corrects the future coalition award to 106,800 party XP. | REQUIRE 260; fresh area snapshots for actor/container changes |
| 266 | Finite Shadow Aspect Mislead (default selected) | Limits its existing Insane Mislead action to one use per actor, preserving the original invisibility/difficulty/timer checks and other spells/summons. Broader simplification is deferred; no native Mislead acceptance is claimed. | pred `bdashiru.bcs`; append without reinstalling240/265 |
| 270 | Kanaglym: fewer undead | NE graveyard 19→8 (3 banned shadowed souls; archers 9→3, armored 3→2, bladed 2→1; the 4k skeleton-warrior mini-boss anchors the rest). South quest cluster neutral-until-quest = untouched by construction; C0MNEV01 (foreign mod) never touched. **+5,200 party-total** (≈870/char at 6; unit-corrected 2026-07-12) riding the Kherriun 12,000 award (both branches, one fires). | pred `bd5300.are` + `.bcs` |
| 280 | No party dispel at the basement reveal | BOTH reveal variants strip the party (6× bddispel on Player1–6 in BDCUT45A **and** BDCUT45B) and CUTSKIP mirrors both (12 more) — all 24 removed; ward flare, bdglowgr glow and every enemy-side dispel stay. Corrects the earlier "45B only dispels enemies" note. | pred `bdcut45a/b.bcs` + `cutskip.bcs` |
| 285 | Avernus portal and a fairer final battle | The lower tower switch becomes a one-way portal into the existing confrontation (no lift ride or its battles, no replacement XP). Belhifet needs +1 weapons, has 60% MR, +25% movement and 350/400/450/475/500 HP by difficulty; delayed targeted Breach replaces the mass dispel; devils are capped at 2/4/4 on Core/Hard/Insane and refill one vacancy at a time. Hephernaan keeps his devil form with a finite 14/14 cleric/mage book. Offline installer checks only. | pred `BD4600.ARE`+`BD4700.ARE`; before first BD4700 entry |

### Victory ending (GROUP @1005)

| # | Feature | What it does | Deps |
|---|---------|--------------|------|
| 290 | End SoD at the victory celebration | Preserves BDCUT59/59A/59B, party barks, public de Lancie/Bence dialogue, and a playable BD4300 celebration; Dazzo ends SoD at plot 590. Retires the optional codas, Skie murder/arrest/trial/jail/escape/ambush chain, remaining Hooded-Man rumors, and final BDPALACE Entar reference. EET uses a private guarded clone of the installed handoff, transfers the local bank through `BD6100*K#ImportContainer`, and enters normal SoA without a party visit to BD6100. Standalone uses native credits. | REQUIRE 120+130+185; guarded ending resources |
| 291 | Repair an existing EET ending installation | Append-only correction for the original 290 carrier-script softlock: ensures `BDDAZZO` states 2–3 exist (seeding fallback `bdcut60` transitions if absent), recompiles owned `csr290eet.d`, ensures `CSRETBGT.BCS`, replaces any block matching `"CSR_ENDING_FAILED"`, and prepends `csr290guard.baf` under We Overwrite (no legacy endpoint validation before writing). Only `BDDAZZO.DLG` and private `CSRETBGT.BCS` change. | EET; REQUIRE 290 |
| 292 | Imoen in SoA: Shadows of Amn's Imoen plus tome boosts (CEBG default) | Shared SoD-end preparation, in 290's carrier clone and (when installed) 910's skip helper: marks Imoen with EET's own SoD-party flag (`K#PartySoD`, normally set by the replaced SoD epilogue), separates her from the party (her post-party dialog from `BDDIALOG.2DA`, `csrimoen` with 160, stays closed meanwhile so she cannot rejoin), mirrors the installed carrier's EET import rules for her items, banks the rest, and keeps only `IMOENHP1`. Then reads her tome boosts against `IMOEN2.CRE` and swaps her for a stand-in made from `IMOEN10.CRE` in EET's list of global creatures (EET would carry even a destroyed Imoen over), so EET creates its own `IMOEN10`; the boosts are added in SoA only to an Imoen without her SoD mark (capped at 25 against `IMOEN10.CRE`). No EEex. | EET + EET_end; REQUIRE 160+290; `NextTriggerObject` |
| 293 | Imoen in SoA: as taken along | Same preparation; after the bank she removes herself like any companion, and EET brings her own build back with its SoA dialog and scripts. A fallback in `BALDUR.BCS` banks her gear in `AR0602` if the preparation could not reach her. | EET + EET_end; REQUIRE 160+290 |
| 294 | Imoen in SoA: dual-class at her SoD thief level (EEex) | Same preparation; in SoA one EEex Lua call converts a pure single-class thief (any kit) to mage/thief, mage 1 and XP 0, re-arming SoA's join ladder. It then teaches `IMOEN10`'s wizard spellbook (opcode 147 at INT 25, verified, 10 retries). Anyone else is left unchanged; errors and untaught spells are reported. | EET + EET_end + EEex; REQUIRE 160+290 |

**Verified boundary:** the isolated EET guard and its save/reload passed; one real
return/celebration run, celebration reload, and user-approved reduced inventory
handoff passed. Six markers and a bag reached the normal hidden AR0602 import bank
exactly, with the bag store contents preserved. This is bank retention under EET's
existing rules, not an award into party inventory; downstream placement is unchanged.
The original expanded party/inventory matrix was not completed, and standalone
runtime remains pending. See the [runtime record](playtest/2026-09-06-ending-runtime.md).

### Meta

`chriz-sod-remix` v0.6.20 release source, tail-installable WeiDU mod: **49 declarations
in seven install groups**.
Targets the We Overwrite policy for decided resource overwrites (component `257` never reads incoming `.CRE` prepared counts and compiles byte-identical scripts whenever `SPELL.IDS`, `PROJECTL.IDS`, `SPLSTATE.IDS`, `.SPL`/`.PRO` metadata, and Spell Revisions marker state are unchanged; `291` reasserts its owned `csr290eet.d` and `CSRETBGT.BCS` guard directly; save-compatibility paths such as `CSR256_SEQUENCE = 1` and `CSR256_PSPLIT = 0` are noted per row);
backup dir `weidu_external/backup/chriz-sod-remix`; EET and standalone BG:EE+SoD both in
scope.

**Current native boundary:** the row-425 challenge bridge, Bence arrival,
save/reload and onward crossing passed by user report; the later 256/257 split
has no separate native acceptance. Liia's exact 22,000 payment/reload, Skie's
XP/condolence route, the amulet reward and Guardian removal have recorded checks.
The assassin test was a limited spellcasting/persistence sample. Shadow Aspect's
summon test is unfinished and deprioritized; finite Mislead has no native pass.
The companion appearance defect remains unresolved. These observations do not
replace the v0.6.9 release's separate installer and automated verification evidence:
273 main tests (101 bridge and13 Mislead),41 research tests,14 ending self-tests,
and WeiDU249 parsing of the TP2 and56 libraries passed. The 256/257 split's common
AI equivalence and two-pointer-only install/disposable restore passed. See the
[v0.6.9 release report](releases/v0.6.9.md).

**Locked decisions already shipped as components (traceability):** item 1 / wave1-02
keep-party → **110**; item 5 / wave1-01 rest-ambush 5× → **100**; item 10 / wave1-03
hooded-man (mid) + dreams → **120/130**; 2026-07-06/07 fresh-start grant cut → **145**;
2026-07-06 Entar stays dead (city) → **185**; 2026-07-09 Skie second-night visit →
**190**; Skie talk-to-join + SoD-plot retirement → **197**; assassination night,
render-proofing, and residue → **150/187/195**; 2026-07-08 Coast Way tiers +
skip-proof bridge → **200/210/220/245**; 2026-07-15 single Caelar omen / all old
scrying visions retired → **225**; treasure choice → **900 selected / 901 unselected**;
2026-07-10/11 road-north
quick-wins (trash cut, bugbear-cave removal + temple rewire, dragon tiers) →
**230/240/250**; 2026-07-12 coalition-camp quick-wins (scouting-map + Kanaglym cuts,
no reveal dispel, durable barrels) → **260/270/280/255**; approved victory-celebration
ending and EET carrier repair → **290/291**.

---

## 2. Locked policy and remaining work

### Guiding principles (locked, cross-cutting)
- **Compatibility first** — must play well with vanilla, SCS, Spell Revisions, Artisan's
  Kitpack, CDTweaks, EET; explicit anti-goal is Artisan-style fragility.
- **Slim SoD down hard / removal over rewriting** — when a map goes, relocate its
  load-bearing content (triggers, items, quest-givers, NPCs).
- **Process order** — global/system levers → arc treatment → chapter-by-chapter passes.
- **BG1/BG2 writing register** for all rewrites (Sarevok/Irenicus peak); dropping VO to
  rewrite is always acceptable.
- **Test on the dev copy**; live install read-only.
- **Standalone BG:EE+SoD in scope** alongside EET — the ending replacement branches per
  platform (direct EET handoff from BD4300 vs native campaign end).
- **No global locks** for zero-ambush areas or creature softening — decided per-chapter.
- **No no-save/no-roll cheese anywhere** — shadowed souls (BDSHSOUL) banned in every SoD
  area; bone bats + the Unsleeping Guardian on the not-fun list. First realized in Coast
  Way (comp 220); applies to every later pass.

### Narrative arc (locked, partially built)
- **Caelar Argent = main antagonist & final boss** (lore verified: crusade to free her
  uncle Aun Argent from Avernus).
- **End at a short playable BD4300 victory celebration — implemented by 290**: keep the return, compact
  party barks, de Lancie's public acknowledgment, Bence's cheer, and Dazzo's rest
  conversation (gated to plot 590) as the endpoint. Remove every optional coda and the
  whole dream → Skie murder → arrest → trial → jail → escape → ambush chain. EET clones
  the installed K# handoff, banks in BD4300, transfers the bank to
  `BD6100*K#ImportContainer`, and
  enters SoA without the party entering BD6100; standalone ends directly via native credits.
  Originals remain untouched. Component 290 implements Skie's survival, the endgame
  hooded-man removal, and Entar's final live-reference cleanup. The reduced EET
  runtime case passes; standalone and the expanded matrix remain unverified.

### Companions (locked, partially shipped)
- **Skie playable as a simple BG1-style talk-to-join recruit** — shipped by component
  197 using her existing BG1 soundset; components 190/210 remove the night visit and
  BD7000 sub-quest. Only the optional estate/gear inheritance remains deferred.
- **Keep Imoen / drop the poisoning + mage-training plot** — shipped across 150/195/160;
  component 225 removes the remaining remote-training scrying vision.
- **BG1-only dismissed companions stay where dismissed** (no camp catch-up) — accepted
  step-1 limitation; SoD-native kept companions retain vanilla camp catch-up.

### XP policy (locked, partially realized)
- **Anchor**: MC enters SoD ~220–250k, finishes ~700–750k (target gain ≈450–530k/char);
  tracked as a per-chapter ledger, not a global reweight.
- **XP-neutral per-chapter ledger** — re-inject removed XP into kept milestones each
  pass; known carriers: chapter transitions 65k/char, Coldhearth Lich 22k plus
  component 220's 106,700 party-total chunk (≈17,783/char at six), Kherriun 12k,
  Halatathlaer 32k, Daeros 18k.
- **Delivery rule (updated 2026-07-12):** remix XP compensation lands as one collected
  milestone award, never dripped. Party-total ledgers use `AddexperienceParty`; genuinely
  per-character amounts use one per-slot `AddXPObject` award.
- **Prologue ledger:** released 175 paid 24,000 per character; the approved branch
  revision pays a flat 22,000 on Liia's post-jailbreak return beat. Append 176 on
  older installations; the reward does not depend on difficulty.
- **Calibration lever**: +~10% main-quest rewards if the curve comes in low — only after
  playtesting, against a real save near the BG2 transition.

---

## 3. Deferred (flagged, waiting on a later pass)

| Feature | Waiting on / unblocked by |
|---------|---------------------------|
| Place non-party companions as SoD pickups (item 1 step 2) | A later companion pass (optional placement + a little dialogue) |
| Returning companions' SoD quest continuity | Component 115 is ready for v0.6.10 with carried Khalid entry/briefing/control accepted and saved. Native reload and later branches remain unverified; Dorn's captivity and Neera's quest entry need their own audit/design. Road-north item 9. |
| Scripted travel-ambush rework / URE degut (item 8, wave1-04) | Its own pass; gut BD0060/0063/0064/0066 arenas (story vignettes URE6-10 stay) |
| Per-area zero-ambush designations (wave1-01) | Each chapter's trash/zero-list decision |
| Dream-content rewrite (wave1-03) | Maybe-someday; skip already shipped (130), content preserved in research/09 |
| Coldhearth Lich fight rework (Coast Way §3) | A dedicated lich pass (phylactery telegraph / power-down / SCS brain) |
| Skie estate/gear inheritance | Optional follow-up only; the talk-to-join core and BG1 soundset are already shipped by 197 |
| Full Corwin dialogue rewrite | Surface census prepped (docs/research/16); a later rewrite pass |
| Make the whole Shadow Aspect encounter trivial | Deferred user direction;266 only caps repeat Mislead. Its unfinished native summon check is not a release blocker. |
| Per-playthrough sequencer randomization (Korlasz) | Cheap roadmap note |
| Rioters-instead-of-assassins street vignettes (prologue §4) | Roadmap |
| Imoen BG1-death detection | Intentionally skipped — unconditionally present by design |
| Backtracking without EET (Coast Way §4) | Its own global pass |
| de Lancie supply-poison quest | Explicitly OUT of scope (excluded, not postponed) |

---

## 4. Planned / wishlist status

*(Wishlist items 3 "open chill start" and 4 "Korlasz drop / items re-sourced" are
substantively delivered by the prologue pass — 140/170/180 — though the wishlist text
predates it.)*

- **item 6 — Remove a lot of enemy groups** (cuts shipped across Coast Way, road north,
  and coalition maps). Campaign-wide static audit completed for [#16](https://github.com/Chrizhermann/chriz-sod-rebalance/issues/16),
  including scripted spawns and respawns beyond the placed-actor cuts.
- **item 7 — Replace enemy masses with a few fun enemies** (per-chapter; dig site is the model).
- **item 13 — Rework Hell/Avernus + end fight; Caelar dialogue; new portrait.** Blocked on the Belhifet-placement decision.
- **item 14 — Hephernaan not obviously the villain.**
- **item 15 — Cyric temple → one big Ziatar fight**, strip the filler.
- **item 16 — Morentherene much scarier:** the Hard/Insane stat component shipped as
  250; any deeper breath/AI redesign would be a separate future pass.
- **item 17 — SCS-style scripting for important fights** (piloted by 170/Korlasz).
- **Per-chapter baseline XP recount** (wave1-05 tooling).
- **Road north (Troll Claw → Forest of Wyrms → Boareskyr):** quick wins shipped as
  230/240/250/255; a broader narrative/set-piece pass remains open.

### New design and audit tasks (2026-09-05)

Full user direction and DECIDED/OPEN detail: `docs/01-remix-wishlist.md`, September 5 additions.

| Task | Status and next step |
|------|----------------------|
| [#14 — Boareskyr Bridge overhaul](https://github.com/Chrizhermann/chriz-sod-rebalance/issues/14) | Regular256 and optional257 included in v0.6.9. The accepted challenge build passed combat/Bence/save-reload/onward playtesting; the final component split has no separate native pass. Version2's timer is included in v0.6.12 through 256/258; native timer acceptance is deferred to the next collection test pass. Alternative siege consequences remain deferred. |
| [#15 — Ashatiel party encounter component](https://github.com/Chrizhermann/chriz-sod-rebalance/issues/15) | Next-version priority after the current release. Chosen of Cyric-style brief: roughly30 seconds to buff before enemies spawn, with enemy prebuffs/sequencers/potions. Requires a full user/agent back-and-forth design discussion after triage; design not yet approved. |
| [#16 — Filler/trash coverage audit](https://github.com/Chrizhermann/chriz-sod-rebalance/issues/16) | [Static audit complete](research/22-filler-audit.md): 76 areas, all 495 historical generated actor cuts verified. Approved quest/creature fixes and the assassin ambush without dead magic are implemented in PR #21; Liia's reward is now set to flat 22,000 per character. Broader density decisions and native acceptance remain. |

---

## 5. Open questions / next-round decisions

- **Belhifet placement** (ending shape): the fight before Caelar, or defeated *by* Caelar in a scene? Item 13 waits on this.
- **XP baseline trust**: calibrate against a real save near the BG2 transition.
- **Per-area rest treatment:** component 100 already shipped the frequency-only 5×
  remap; pack-size and zero-ambush-area decisions remain per-chapter questions.
- **Hooded-man tavern rumors (BDRUMOR3 states 7/20/37):** implemented by component 290.
- **Travel-ambush frequency + per-arena treatment** (BD0066 goblin horde first cut candidate).
- **Prologue OPEN sign-offs**: §4 cut surface (OPEN#1), proclamation tone/delivery (§9/OPEN#3), comp150 beyond-spec gates (OPEN#4).

---

## Historical queue snapshot (recorded 2026-07-10; superseded)

This list records what was queued on that date; it is not current status. Components 175
and 197 and the road-north quick-win pass subsequently shipped. Current status lives in
the implemented tables above.

Done that day: commits; comp175 (24k Liia reward) built+installed; dig-site §3a executed
(guard replaces drowned; 106,700 party-total chunk, ≈17,783/char at six); ch9 early directions recorded (03-roadnorth.md);
ending scope confirmed pure-removal; placement + XP-fill principles locked.

1. **Playtest** — the city chapter (185/190/195), the jailbreak reward (175), and the
   dig site (guard + 106,700 party-total chunk) were installed on dev.
2. **Chapter-9 sparring round 1** — user takes a closer look at research/13 +
   03-roadnorth.md early directions (temple relocation is the big structural call).
3. **Ending/epilogue pass** — pure removal (band 590–671, research/14); seam mechanics
   only, no rewrites; unblocks Skie-death/Entar/hooded-man/BDRUMOR3 tails.
4. **Skie pass** — talk-to-join re-gating + full remaining plot removal (research/15).
5. **Tiered dig-site encounter (later)** — research/17+18 in flight (BG2 mechanism +
   lich-lite candidates).
6. **BG1 soundsets for returning BG1 companions in SoD** (backlog component).
7. **Corwin rewrite** (deferred; scope in research/16).

**Historical frontier at that snapshot:** Wave 1 + prologue + Coast Way (incl. polish)
were complete and installed; Chapter 9 and the ending/epilogue pass were then next.
