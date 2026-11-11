# Status-Check frühe BG1-Begleiter: Ergebnis (2026-11-08)

Arbeitsnotiz, nicht committen. Die Abschnitte unten sind der Stand vor dem Labor; das Ergebnis steht am Ende.

## Gesichert

- Feature: Komponente 198, seit v0.6.13 unverändert im Code, auch in v0.6.16.
  PR #35 ist bereits gemergt, v0.6.16 ist veröffentlicht (2026-10-29).
- CEBG: Rezept pinnt v0.6.16, 198 ist dort Pflicht. Laut Notiz von 2026-10-14 seit alpha.20 gepinnt
  (nicht nachgeprüft, welche CEBG-Version genau).
- Spieltest: kein Beleg gefunden. Nur Installationen (Lab-Install ohne Fehler) und Offline-Prüfungen.
  Keine Sitzung enthält die Kennung C19801 aus einem Spiel. Das Stream-Spiel steht auf v0.6.11 mit
  110 und 197, also ohne 198.
- Heutige Verteilung:
  - Erster Abend, Palast: Skie, dazu Imoen am Bett. Die Stadt ist bis zur ersten Rast gesperrt.
  - Nach der ersten Rast, Stadt: Yeslick, Branwen, Ajantis, Coran, Garrick, Kagain, Alora, Xan, Tiax.
  - Erstes Camp (BD1000): Kivan, Shar-Teel. Dazu die normalen SoD-Begleiter.
  - Nicht rekrutierte Stadt-Begleiter bleiben in der Stadt und sind nach dem Abmarsch weg.
  - Runde 2 fehlt: Faldorn, Quayle, Eldoth, Xzar, Montaron.

## Statisch geprüft, kein Problem gefunden

- BG1-Teil von EET: läuft als eigene Kampagne (BALDUR, BGDIALOG). 198 greift dort nicht ein.
  Wechsel nach SoD über MoveToCampaign("SoD").
- Kapitel: BDINTRO setzt 7, BDCUT10 setzt beim Abmarsch nach BD1000 auf 8, BD7100 auf 9.
  Die Sperre "Kapitel unter 9" für neue Figuren passt also zum ersten Camp.
- Reihenfolge in CEBG: Modpack-Klassenänderungen (Shar-Teel, Kagain, Skie, Kivan, Garrick und
  andere) laufen vor SoD Remix, die Neustart-Fassungen übernehmen sie. Noch nicht geprüft: was
  nach SoD Remix läuft (Spell-Revisions-Zauberbücher 60, Voicepacks Yeslick und Ajantis).
- Ende von SoD: EET nimmt der Party alles ab, dann LeaveParty und DestroySelf für alle Begleiter,
  dann MoveToCampaign("SoA"). Alle zwölf sind bei EET reine BG1-Figuren und enden dort, wie Skie.
- Xan und Yeslick: Modpack 199 holt die Figur in SoA zurück, wenn sie in der Party war. Sonst
  entsteht die normale BG2-Figur. Statisch sieht das sauber aus, in-game ungetestet.

## Offener Verdacht (wichtigster Punkt, noch nicht bewiesen)

EET hat in den BG1-Skripten der Begleiter (bestätigt in KIVAN.BCS) einen Block ganz oben:
außerhalb der Party, Kapitel über 7, K#PartySoD = 0 -> DestroySelf. Die Marke K#PartySoD vergibt
BD0103 nur an die Party beim ersten Betreten. Der Imoen-Labortest vom Oktober zeigte für denselben
Block bei ihr: Figur verschwindet sofort samt Ausrüstung.

198 kennt diese Marke nicht. Betroffen wären Begleiter, die in BG1 in der Party waren, aber beim
Start von SoD nicht mehr:
- Kivan und Shar-Teel immer, weil sie erst in Kapitel 8 nach BD1000 geholt werden.
- Die Stadt-Begleiter dann, wenn der Spieler ihr Gebiet in Kapitel 7 nicht betritt.

Dann entscheidet ein Wettlauf: 198 tauscht das Skript erst nach der Ankunft aus, EET löscht
vielleicht vorher. Folge wäre ein stilles Verschwinden samt Ausrüstung. Neustarts ohne BG1
sind nicht betroffen, ihre Figuren starten mit dem 198-Skript.

Möglicher Fix, erst nach Chris' OK: ein kleiner Block ganz oben im BG1-Skript dieser Begleiter,
der während SoD auf das 198-Skript umschaltet. Vorher mit dem Umbau auf die Überschreib-Regel
abstimmen, der gerade in einem anderen Ordner läuft.

## Noch offen nach der Pause

1. Lab: ein Lauf für den Verdacht oben, ein Lauf für den Neustart (Skie, Stadt, Entlassen,
   Wiederaufnahme, Camp-Folge). Basis: Kopie eines Labs mit 198 in eigenem Ordner mit eigenem
   engine_name, gestartet über bg_lab_slots.py. Das Lab EEex131-Lab-20261018b hat v0.6.13 und die
   Remote-Konsole, dort selbst nichts ändern. Noch klären: Plattenplatz (195 GB frei) und wie man
   einen frischen SoD-Start per Konsole erreicht.
2. Prüfen, ob die Registrierung aus BDBALDUR mit InMyArea im Spiel überhaupt greift.
3. Sirene: Positionen im ersten Camp gegen Kivan und Shar-Teel vergleichen.
4. Nach-SoD-Remix-Läufe gegen die Neustart-Fassungen prüfen.
5. Der Einbau von 198 enthält PATCH_FAIL-Prüfungen auf alten Inhalt. Das widerspricht der
   Überschreib-Regel vom 2026-11-07 und gehört zum laufenden Umbau, nicht hierher.
6. Bericht an Chris mit Optionen und einer einzigen Frage. Inhaltliche Wahl bleibt bei ihm.

## Fortsetzung nach dem Neustart (2026-11-08)

- Lab: Kopie von BGSE-Lab/eet-nosr-2 (SoD Remix v0.6.16, EEex 1.3.1, Sirene, Modpack alpha.15) unter
  CEBG-Tests/sod198-20261108, Profil "CEBG SoD198 Lab 20261108". Werkzeuge und Belege dort.
- BG1-Stand: Ajantis und Xan bleiben in der Party. Kivan, Shar-Teel, Kagain, Coran sind in BG1
  entlassen. Garrick ist entlassen und tot. Yeslick, Branwen, Alora, Tiax, Skie nie rekrutiert.
- Geprüft: Ortsangaben von Sirene im Camp kollidieren nicht. Neustart-Fassungen entsprechen ihren
  Vorlagen, auch nach späteren Mods (Stimmen, Zauberbücher).
- PR #40 baut den 198-Installer um (keine Prüfungen auf alten Inhalt), die Laufzeit-Skripte bleiben.

## Ergebnis im Spiel (Labor 2026-11-08)

Stand: EET 2.7.3.0, EEex 1.3.1, SoD Remix v0.6.16, Modpack alpha.15, Sirene, ohne Spell Revisions.
Echte Übergänge: BDSODTRN, bdcut10, CSRETBGT. Belege: CEBG-Tests/sod198-20261108/evidence.

Funktioniert:
- Neustart direkt in SoD: Skie im Palast, Imoen am Bett, Yeslick, Ajantis, Coran, Garrick, Kagain,
  Alora, Xan, Tiax in der Stadt, Kivan und Shar-Teel im ersten Camp.
- Echte Gespräche: Skie (beitreten, entlassen, zurück), Tiax, Yeslick, Kivan beigetreten.
  Skie unrekrutiert durch die Ratsszene: keine Störung.
- XP-Untergrenze 64.000 beim Beitritt. Tiax-Belohnung kam.
- Entlassene Tiax und Yeslick: im ersten Camp und in Troll Claw mit ihrem Stand.
- BG1-Import: Party bleibt. Coran (in BG1 entlassen) kam mit seinem Stand in die Elfsong und ins Camp.
  Toter Garrick: kein Ersatz.
- Ende SoD mit Ajantis, Xan, Yeslick in der Party: EET nimmt sie heraus, SoA startet, Eröffnung läuft
  durch. Xan und der Neustart-Yeslick stehen an ihren SoA-Orten mit SoD-XP und BG2-Skripten.

Fehler:
1. Branwen fehlt immer, außer sie wurde in BG1 befreit und rekrutiert. Die unbefreite Statue zählt
   als tot (StateCheck STATE_REALLY_DEAD), auch im Neustart.
2. In BG1 entlassene Begleiter können beim Abmarsch verschwinden: Kivan blieb, Shar-Teel und Kagain
   waren weg. Bestätigt, Rennen zwischen EETs Block und dem Skriptwechsel.

Nicht geprüft: Spell-Revisions-Stack im Spiel (nur Dateivergleich), Standalone BG:EE+SoD, Gruppe aus
Mod-NPCs, Coalition-Camp, Tod in SoD, Entlassen über den Party-Bildschirm, Ausrüstung in SoA, ToB.

## Rückmeldung Chris (2026-11-08) und Daten dazu

Entschieden:
- Entlassen in BG1: normal entlassen und noch rekrutierbar -> in SoD verfügbar. Für immer gegangen -> weg.
  BG1 bietet kein "für immer wegschicken": beim Entlassen wartet die Figur (KickedOut=1), außer sie ist
  unzufrieden, dann EscapeArea und weg. Xan geht nie endgültig. Ajantis kann per Skript endgültig gehen.
  Shar-Teel und Kagain waren im Labor normal entlassen -> ihr Verschwinden bleibt ein Fehler.
- Verteilung: Kuratiert als Grundlage, "so in etwa passt es schon". Durchgehen läuft.
- Mitziehen: nur für einige, nicht für alle. Wer: offen.
- Nicht mehr nötig für jetzt: Spell Revisions im Spiel, Gruppen aus Mod-NPCs.

Offen:
- Branwen: Import -> Statue bleibt Statue (Chris' Lesart). Neustart offen. Daten: Plan vom 2026-10-04
  hatte sie dabei, der Installer nimmt ihrer Neustart-Fassung extra den Steinzustand. Ein Neustart ist
  sicher erkennbar (NEWGAME_SOD=1 aus BD0120, nie im Import).
- Palast erster Abend: wer außer Skie (heute Skie + Imoen, beide Diebe).
- Stadt oder erstes Camp je Begleiter; Liste fürs Mitziehen.

Klassen im Labor-Stand (Neustart-Fassungen): Yeslick Kämpfer/Kleriker (Alaghor of Clangeddin),
Branwen Klerikerin (Priest of Tempus), Ajantis Paladin (Divine Champion), Coran Kämpfer/Dieb,
Garrick Barde (Troubadour), Kagain Kämpfer (Dwarven Defender), Alora Diebin, Xan Kämpfer/Magier
(Eldritch Knight), Kivan Waldläufer (Archer), Shar-Teel Kämpferin (Wizard Slayer), Tiax Kleriker/Dieb,
Skie Diebin (Swashbuckler), Imoen Diebin (Trickster).
