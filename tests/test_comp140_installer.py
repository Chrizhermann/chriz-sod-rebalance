#!/usr/bin/env python3
"""Run production component 140 (skip the Korlasz dungeon) through real WeiDU.

Synthetic BDINTRO, BD0120 and BDSODTRN sources carry every seam the component
binds, beside foreign blocks; the patched scripts are compared with separately
compiled expectations. A standalone-numbered TLK supplies the three journal
strings. Only disposable synthetic games are written.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/scripts"))
from test_comp291_installer import WEIDU, tree, write_fake_game
from test_gtimes_compat import gtimes_variants

JOURNAL = {56379: "I must find Korlasz.", 59573: "Korlasz has surrendered.",
           69028: "Korlasz is in custody; return to the Ducal Palace."}
FOREIGN = '''IF
  Global("FOREIGN_INTRO","GLOBAL",0)
THEN
  RESPONSE #100
    SetGlobal("FOREIGN_INTRO","GLOBAL",1)
    Continue()
END

'''
STAGING_KEPT_HEAD = '''IF
  True()
THEN
  RESPONSE #100
    SetGlobal("chapter","global",7)
'''
STAGING_REMOVED = '''    ApplySpellRES("bdslow","intro_follower2")
    ActionOverride("intro_follower2",Polymorph(FIGHTER_FEMALE_HUMAN))
    SetGlobal("bd_plot","global",2)
'''
STAGING_STAGE = '''    JumpToPoint([905.1615])
    ActionOverride(Player2,JumpToPoint([728.1602]))
    ActionOverride(Player3,JumpToPoint([776.1602]))
    ActionOverride(Player4,JumpToPoint([776.1744]))
    ActionOverride(Player5,JumpToPoint([840.1746]))
    ActionOverride(Player6,JumpToPoint([824.1782]))
    ActionOverride(Player2,Face(E))
    ActionOverride(Player3,Face(E))
    ActionOverride(Player4,Face(NE))
    ActionOverride(Player5,Face(NE))
    ActionOverride(Player6,Face(NE))
    Face(NE)
    CreateCreature("bdshimoe",[881.1652],NE)
    SetGlobalTimer("BD_Ammon_stop","BD0120",TWO_MINUTES)
    SetAreaScript("cutskip",OVERRIDE)
    SetGlobal("BD_CUTSCENE_BREAKABLE","GLOBAL",1)
'''
STAGING = (STAGING_KEPT_HEAD + STAGING_REMOVED
           + '    SetGlobal("bd_npc_camp_chapter","global",0)\n'
           + STAGING_STAGE + '    SetCutSceneBreakable(TRUE)\nEND\n\n')
EXPECTED_STAGING = 'IF\n  True()\nTHEN\n  RESPONSE #100\n    CutSceneId(Player1)\n    SetGlobal("bd_npc_camp_chapter","global",1)\n    SetGlobal("chapter","global",7)\n    SetGlobal("DREAM","GLOBAL",7)\n    SetGlobal("BD_TURNOFF_GEARSCRIPT","BD0120",1)\n    SetGlobal("sprite_is_deadsafana","GLOBAL",0)\n    SetGlobal("sprite_is_deaddynaheir","GLOBAL",0)\n    SetGlobal("sprite_is_deadminsc","GLOBAL",0)\n    SetGlobal("sprite_is_deadrasaad","GLOBAL",0)\n    ChangeAIScript("bdplayer",OVERRIDE)\n    UndoExplore()\n    SetGlobal("BD_KORLASZ_SURRENDER","GLOBAL",1)\n    SetGlobal("bd_plot","global",50)\n    EndCutSceneMode()\nEND\n'



def walk_in(gate: str) -> str:
    """Both trigger-gated walk-in variants; gate is the line seam 2 adds."""
    return ''.join(f'''IF
{gate}  {trigger}
  Global("bd_walkin","GLOBAL",0)
THEN
  RESPONSE #100
    ActionOverride("intro_follower1",SetGlobal("bd_walkin","GLOBAL",{value}))
END

''' for trigger, value in (('InMyArea("minsc")', 1), ('!InMyArea("minsc")', 2)))


INTRO = FOREIGN + STAGING + walk_in('')
EXPECTED_INTRO = FOREIGN + EXPECTED_STAGING
AREA_SCRIPT = '''IF
  Global("FOREIGN_0120","GLOBAL",0)
THEN
  RESPONSE #100
    SetGlobal("FOREIGN_0120","GLOBAL",1)
END

'''
TRANSITION = '''IF
  True()
THEN
  RESPONSE #100
    SetGlobal("FOREIGN_TRANSITION","GLOBAL",1)
    CopyGroundPilesTo("BD0120",[949.1686])
END
'''


def standalone_tlk() -> bytes:
    """Standalone BG:EE/SoD numbering: the journal strings at their native strrefs."""
    count = max(JOURNAL) + 1
    text = b"".join(value.encode("ascii") for value in JOURNAL.values())
    entries, offset = [], 0
    for strref in range(count):
        value = JOURNAL.get(strref, "").encode("ascii")
        entries.append(struct.pack("<H8siiII", 1 if value else 0, b"\0" * 8, 0, 0,
                                   offset if value else 0, len(value)))
        offset += len(value)
    return (struct.pack("<8sHII", b"TLK V1  ", 0, count, 18 + count * 26)
            + b"".join(entries) + text)


@unittest.skipUnless(WEIDU.is_file(), "real WeiDU unavailable; set WEIDU_EXE")
class Component140InstallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tlk = standalone_tlk()

    def setUp(self) -> None:
        self.make_game()

    def make_game(self, gtimes: str | None = None) -> None:
        """A fresh synthetic game; gtimes replaces its whole GTIMES.IDS."""
        temp = tempfile.TemporaryDirectory(prefix="csr140-installer-")
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name)
        write_fake_game(self.game)
        (self.game / "weidu.log").write_text("")
        self.override = self.game / "override"
        extra_ids = {
            "action": '''1 ActionOverride(O:Actor*,A:Action*)
7 CreateCreature(S:NewObject*,P:Location*,I:Face*DIR)
48 JumpToPoint(P:Target*)
60 ChangeAIScript(S:Script*,I:ScriptLevel*ASCRLEV)
64 UndoExplore()
82 CreateItem(S:ResRef*,I:Usage1*,I:Usage2*,I:Usage3*)
84 Face(I:Direction*DIR)
110 LeaveAreaLUA(S:Area*,S:Parchment*,P:Point*,I:Face*DIR)
111 DestroySelf()
115 SetGlobalTimer(S:Name*,S:Area*,I:Time*GTimes)
120 StartCutSceneEx(S:CutScene*,I:evaluateConditions*BOOLEAN)
127 CutSceneId(O:Object*)
134 GiveItemCreate(S:ResRef*,O:Object*,I:Usage1*,I:Usage2*,I:Usage3*)
146 Polymorph(I:AnimationType*Animate)
160 ApplySpellRES(S:RES*,O:Target)
169 DestroyItem(S:ResRef*)
173 AddJournalEntry(I:Entry*,I:Type*JourType)
191 LeaveAreaLUAPanic(S:Area*,S:Parchment*,P:Point*,I:Face*DIR)
203 FadeFromColor(P:Point*,I:Blue*)
211 MultiPlayerSync()
219 DestroyAllEquipment()
225 SetDialogue(S:DialogFile*)
243 GiveGoldForce(I:Amount*)
259 AddXPObject(O:Object*,I:XP*)
264 CopyGroundPilesTo(S:ResRef*,P:Location*)
318 ReallyForceSpellDeadRES(S:RES*,O:Target)
338 SetCutSceneLite(I:BOOL*BOOLEAN)
352 SetAreaScript(S:Script*,I:ScriptSlot*ASCRLEV)
387 SetCutSceneBreakable(I:Breakable*BOOLEAN)
434 TakeObjectGoldGlobal(S:Name*,S:Area*,O:Object*)
''',
            "trigger": '''0x4030 False()
0x4035 GlobalLT(S:Name*,S:Area*,I:Value*)
0x4089 OR(I:OrCount*)
0x40CB InMyArea(O:Object*)
0x40D3 InPartyAllowDead(O:Object*)
''',
            "object": "22 Player2\n23 Player3\n24 Player4\n25 Player5\n26 Player6\n",
            "dir": "6 NW\n8 N\n10 NE\n12 E\n14 SE\n", "animate": "0x6110 FIGHTER_FEMALE_HUMAN\n",
            "jourtype": "1 QUEST\n2 QUEST_DONE\n", "ascrlev": "0 OVERRIDE\n1 CLASS\n",
            "gtimes": "10 TWO_MINUTES\n",
        }
        for name, definitions in extra_ids.items():
            path = self.override / f"{name}.ids"
            previous = path.read_text(encoding="ascii") if path.exists() else "IDS V1.0\n"
            path.write_text(previous + definitions, encoding="ascii")
        if gtimes is not None:
            (self.override / "gtimes.ids").write_bytes(gtimes.encode("ascii"))
        for path in (self.game / "dialog.tlk", self.game / "lang/en_us/dialog.tlk"):
            path.write_bytes(self.tlk)
        mod = self.game / "chriz-sod-remix"
        (mod / "lib").mkdir(parents=True)
        (mod / "baf").mkdir()
        for library in ("comp140.tpa", "gtimes_compat.tpa", "overwrite.tpa", "overwrite_2da.tpa"):
            shutil.copy2(ROOT / "chriz-sod-remix/lib" / library, mod / "lib" / library)
        for source in ("exit0120.baf", "blk0120.baf", "csr140in.baf"):
            shutil.copy2(ROOT / "chriz-sod-remix/baf" / source, mod / "baf" / source)
        fixture = self.game / "fixture"
        fixture.mkdir()
        exit_source = (ROOT / "chriz-sod-remix/baf/exit0120.baf").read_text(encoding="utf-8")
        black_source = (ROOT / "chriz-sod-remix/baf/blk0120.baf").read_text(encoding="utf-8")
        sources = {
            "bd0120.baf": AREA_SCRIPT,
            "bdsodtrn.baf": TRANSITION,
            "exp0120.baf": black_source + "\n" + AREA_SCRIPT + exit_source,
            "exptrn.baf": TRANSITION.replace('CopyGroundPilesTo("BD0120",[949.1686])',
                                             'CopyGroundPilesTo("BD0103",[190.540])'),
            "expintro.baf": EXPECTED_INTRO,
        }
        for name, text in sources.items():
            # The production BAF comments are UTF-8, as in the mod itself.
            (fixture / name).write_text(text, encoding="utf-8")
        (fixture / "setup-fixture.tp2").write_text('BACKUP ~fixture/backup~\nAUTHOR ~fixture~\n'
            'BEGIN ~compile synthetic prologue scripts~ DESIGNATED 0\n'
            + "".join(f"COMPILE ~fixture/{name}~\n" for name in [*sources, "bdintro.baf"]),
            encoding="ascii")
        (self.game / "patch.tp2").write_text('''BACKUP ~patch-backup~
AUTHOR ~fixture~
ALWAYS
  INCLUDE ~chriz-sod-remix/lib/gtimes_compat.tpa~
END
BEGIN ~production component 140 harness~ DESIGNATED 140
INCLUDE ~chriz-sod-remix/lib/comp140.tpa~
''', encoding="ascii")

    def run_weidu(self, *arguments: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(WEIDU), *arguments, "--game", str(self.game),
                               "--language", "0", "--use-lang", "en_US", "--no-exit-pause"],
                              cwd=self.game, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60)

    def fixture(self, intro: str = INTRO) -> None:
        (self.game / "fixture/bdintro.baf").write_text(intro, encoding="ascii")
        result = self.run_weidu("fixture/setup-fixture.tp2", "--force-install-list", "0")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("SUCCESSFULLY INSTALLED", result.stdout)

    def install(self) -> subprocess.CompletedProcess:
        return self.run_weidu("patch.tp2", "--force-install-list", "140")

    def assert_patched(self) -> tuple[bytes, ...]:
        before = tree(self.override)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("SUCCESSFULLY INSTALLED", result.stdout)
        after = tree(self.override)
        self.assertEqual({name for name in before if before[name] != after[name]},
                         {"BDINTRO.BCS", "BD0120.BCS", "BDSODTRN.BCS"})
        patched = tuple((self.override / name).read_bytes()
                        for name in ("bdintro.bcs", "bd0120.bcs", "bdsodtrn.bcs"))
        expected = tuple((self.override / name).read_bytes()
                         for name in ("expintro.bcs", "exp0120.bcs", "exptrn.bcs"))
        for name, actual, wanted in zip(("BDINTRO", "BD0120", "BDSODTRN"), patched, expected):
            self.assertEqual(actual, wanted, name)
        self.assertNotIn(b"BD0120BD_Ammon_stop", patched[0])
        return patched

    def test_skip_seams_match_independently_compiled_scripts(self):
        self.fixture()
        self.assert_patched()

    def test_ammon_timer_contract_follows_the_gtimes_name_for_ten_seconds(self):
        patched = set()
        for label, (gtimes, _) in gtimes_variants(10).items():
            with self.subTest(gtimes=label):
                self.make_game(gtimes)
                self.fixture()
                patched.add(self.assert_patched())
        self.assertEqual(len(patched), 1)

    def test_changed_ammon_timer_still_gets_the_complete_skip(self):
        self.make_game(gtimes_variants(10)["name from another mod"][0])
        self.fixture(INTRO.replace('"BD0120",TWO_MINUTES)', '"BD0120",12)'))
        self.assert_patched()

    def test_missing_staging_block_is_created(self):
        self.fixture(FOREIGN + walk_in(''))
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('WARNING', (result.stdout + result.stderr).upper())
        self.assertIn(b'BD_KORLASZ_SURRENDER', (self.override / 'bdintro.bcs').read_bytes())

    def test_second_tail_install_is_byte_identical(self):
        self.fixture()
        first = self.assert_patched()
        (self.game / 'second.tp2').write_text((self.game / 'patch.tp2').read_text().replace('patch-backup', 'second-backup'))
        result = self.run_weidu('second.tp2', '--force-install-list', '140')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(tuple((self.override / name).read_bytes() for name in ('bdintro.bcs', 'bd0120.bcs', 'bdsodtrn.bcs')), first)

    def test_direct_bd0103_start_patches_2das_and_migrates_gear_and_rewires(self):
        with (self.override / "action.ids").open("a", encoding="ascii") as h:
            h.write(
                "21 LeaveParty()\n"
                "171 GiveItem(S:Object*,O:Target*)\n"
                "179 ApplySpell(O:Target,I:Spell*Spell)\n"
                "181 ReallyForceSpellRES(S:RES*,O:Target)\n"
                "204 TakePartyItemNum(S:ResRef*,I:Num*)\n"
                "247 SetToken(S:Token*,I:STRREF*)\n"
                "251 HideAreaOnMap(S:Area*)\n"
                "292 DisplayStringHeadOwner(S:Item*,I:StrRef*)\n"
                "319 AddSpecialAbility(S:ResRef*)\n"
                "344 TakeItemListPartyNum(S:ResRef*,I:Num*)\n"
                "374 RemoveWorldmapAreaFlag(S:Area*,I:Type*WMPFLAG)\n"
                "379 TakeCreatureItems(O:Object*,I:Type*TAKEITM)\n"
            )
        (self.override / "takeitm.ids").write_text("IDS V1.0\n0 ALL\n1 BACKPACK\n", encoding="ascii")
        with (self.override / "trigger.ids").open("a", encoding="ascii") as h:
            h.write("0x401C Alignment(O:Object*,I:Alignment*Align)\n")
        (self.override / "align.ids").write_text(
            "IDS V1.0\n0x11 LAWFUL_GOOD\n0x21 NEUTRAL_GOOD\n0x31 CHAOTIC_GOOD\n"
            "0x02 MASK_GENEUTRAL\n0x13 LAWFUL_EVIL\n0x23 NEUTRAL_EVIL\n0x33 CHAOTIC_EVIL\n",
            encoding="ascii",
        )
        (self.override / "wmpflag.ids").write_text("IDS V1.0\n4 ENABLED\n", encoding="ascii")
        (self.override / "sodstrta.2da").write_text(
            "2DA V1.0\n0\n              VALUE\nSTART_AREA    BD0120\nSTART_XP      64000\n",
            encoding="ascii",
        )
        (self.override / "sodstpos.2da").write_text(
            "2DA V1.0\n0\n          1     2     3     4     5     6\n"
            "START_XPOS 760  760   760   760   760   760\n"
            "START_YPOS 1695 1695  1695  1695  1695  1695\n",
            encoding="ascii",
        )
        (self.override / "eet.flag").write_text("synthetic eet", encoding="ascii")
        extra_intro = INTRO + (
            'IF\n  Global("SOD_fromimport","global",1)\n  InPartyAllowDead("C0Sirene")\n'
            '  Global("C0SireneImport","GLOBAL",0)\nTHEN\n  RESPONSE #100\n'
            '    SetGlobal("C0SireneImport","GLOBAL",1)\n'
            '    ActionOverride("C0Sirene",SetDialogue("C02SIREN"))\nEND\n'
        )
        (self.game / "fixture/bd0120.baf").write_text(
            AREA_SCRIPT +
            'IF\n  Global("BD_Weapon","BD0120",0)\n  Global("BD_TURNOFF_GEARSCRIPT","BD0120",0)\n'
            '  Global("SOD_fromimport","global",0)\nTHEN\n  RESPONSE #100\n'
            '    SetGlobal("BD_Weapon","BD0120",1)\n    GiveItemCreate("SW1H04",Player1,0,0,0)\nEND\n'
            'IF\n  Global("cd_fall_of_sarevok","GLOBAL",0)\nTHEN\n  RESPONSE #100\n'
            '    SetGlobal("cd_fall_of_sarevok","GLOBAL",1)\nEND\n',
            encoding="ascii",
        )
        self.fixture(extra_intro)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("WARNING", (result.stdout + result.stderr).upper())
        strta = (self.override / "sodstrta.2da").read_text(encoding="ascii")
        self.assertIn("BD0103", strta)
        self.assertIn("64000", strta)
        stpos = (self.override / "sodstpos.2da").read_text(encoding="ascii")
        self.assertIn("215", stpos)
        self.assertIn("396", stpos)
        self.assertNotIn("1695", stpos)
        out = Path(self.game) / "dec140"
        out.mkdir()
        res = self.run_weidu(str(self.override / "bd0103.bcs"), "--out", str(out))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        bd0103 = (out / "bd0103.baf").read_text(encoding="utf-8")
        for token in (
            'SetGlobal("NEWGAME_SOD","GLOBAL",1)',
            'SetGlobal("BD_TAKEN_GOLD","GLOBAL",30000)',
            'GiveItemCreate("BDKEYR",Player1,0,0,0)',
            'SetGlobal("CSR140_GEAR_STAGE","BD0103",1)',
            'GiveItemCreate("SW1H04",Player1,0,0,0)',
            'SetGlobal("cd_fall_of_sarevok","GLOBAL",1)',
            'ActionOverride("C0Sirene",SetDialogue("C02SIREN"))',
        ):
            self.assertIn(token, bd0103)
        self.assertNotIn("bdrejuve", bd0103.lower())
        first_0103 = (self.override / "bd0103.bcs").read_bytes()
        (self.game / "second.tp2").write_text(
            (self.game / "patch.tp2").read_text().replace("patch-backup", "second-backup")
        )
        res2 = self.run_weidu("second.tp2", "--force-install-list", "140")
        self.assertEqual(res2.returncode, 0, res2.stdout + res2.stderr)
        self.assertEqual((self.override / "bd0103.bcs").read_bytes(), first_0103)



if __name__ == "__main__":
    unittest.main()
