"""Real public-installer checks in a synthetic EET; no native scheduling claim."""
import struct
import subprocess
import unittest
from pathlib import Path

from test_bdscry_compat import WEIDU, SyntheticDialogGame, _dialog_source
from test_optional_sod_skip import parse_containers
import test_optional_sod_skip as probe


ACTION_IDS = '''IDS V1.0
7 CreateCreature(S:NewObject*,P:Location*,I:Face*DIR)
8 Dialogue(O:Object*)
15 GiveItem(S:Object*,O:Target*)
30 SetGlobal(S:Name*,S:Area*,I:Value*)
36 Continue()
63 Wait(I:Time*)
86 SetInterrupt(I:State*BOOLEAN)
109 IncrementGlobal(S:Name*,S:Area*,I:Value*)
110 LeaveAreaLUA(S:Area*,S:Parchment*,P:Point*,I:Face*DIR)
111 DestroySelf()
116 TakePartyItem(S:Item*)
120 StartCutSceneEx(S:CutScene*,I:evaluateConditions*BOOLEAN)
121 StartCutSceneMode()
122 EndCutSceneMode()
127 CutSceneId(O:Object*)
160 ApplySpellRES(S:RES*,O:Target)
169 DestroyItem(S:ResRef*)
198 StartDialogueNoSet(O:Object*)
202 FadeToColor(P:Point*,I:Blue*)
203 FadeFromColor(P:Point*,I:Blue*)
211 MultiPlayerSync()
217 StartMovie(S:ResRef*)
224 GivePartyAllEquipment()
227 CreateCreatureObject(S:ResRef*,O:Object*,I:Usage1*,I:Usage2*,I:Usage3*)
257 PickUpItem(S:ResRef*)
259 AddXPObject(O:Object*,I:XP*)
262 DisplayStringNoName(O:Object*,I:StrRef*)
264 CopyGroundPilesTo(S:Area*,P:Point*)
268 RealSetGlobalTimer(S:Name*,S:Area*,I:Time*)
338 SetCutSceneLite(I:BOOL*BOOLEAN)
363 AddStoreItem(S:Store*,S:Item*,I:Count*,I:Flags*)
379 TakeCreatureItems(O:Object*,I:Type*TAKEITM)
388 DisplayStringHeadNoLog(O:Object*,I:StrRef*)
394 MoveContainerContents(S:Container1*,S:Container2*)
419 MoveToCampaign(S:Campaign*)
'''
TRIGGER_IDS = '''IDS V1.0
0x400D Exists(O:Object*)
0x400F Global(S:Name*,S:Area*,I:Value*)
0x4023 True()
0x4030 False()
0x4034 GlobalGT(S:Name*,S:Area*,I:Value*)
0x4035 GlobalLT(S:Name*,S:Area*,I:Value*)
0x4042 PartyHasItem(S:Item*)
0x4061 HasItem(S:ResRef*,O:Object*)
0x407E AreaCheck(S:ResRef*)
0x4089 OR(I:OrCount*)
0x40A5 Name(S:Name*,O:Object*)
0x40B6 RealGlobalTimerExpired(S:Name*,S:Area*)
0x40CB InMyArea(O:Object*)
0x40D3 InPartyAllowDead(O:Object*)
'''


class SkipGame(SyntheticDialogGame):
    def __init__(self, *, extra_predicate=False, bedroom_ground=False,
                 missing_chest=False, chest_treasure=False, eet=True,
                 eeex=False, missing_dependency=None):
        super().__init__(_dialog_source())
        override = self.root / "override"
        for name, text in {
            "action.ids": ACTION_IDS,
            "trigger.ids": TRIGGER_IDS,
            "object.ids": "IDS V1.0\n1 Myself\n" + "".join(
                f"{20+n} Player{n}\n" for n in range(1, 7)),
            "dir.ids": "IDS V1.0\n0 S\n2 SW\n",
            "takeitm.ids": "IDS V1.0\n0 ALL\n1 BACKPACK\n",
        }.items():
            (override / name).write_text(text, encoding="ascii")
        if eet:
            (override / "eet.flag").write_text("synthetic EET marker")
        if eeex:
            (override / "m___eeex.lua").write_text("-- synthetic EEex marker\n")
        room = [("PlayerChest00", 2, ["csrjunk"] if chest_treasure else []),
                ("Bookcase", 2, ["csrbook"])]
        if bedroom_ground:
            room.append(("UnrelatedLoot", 4, ["csrjunk"]))
        if missing_chest:
            room.pop(0)
        (override / "bd0103.are").write_bytes(probe.GroundProbeVerifierTests.area(room))
        (override / "bd6100.are").write_bytes(probe.GroundProbeVerifierTests.area(
            [("K#ImportContainer", 2, [])]))
        for name in ("campaign.2da", "startare.2da"):
            (override / name).write_text("2DA V1.0\n0\n COLUMN\nROW SoD\n")
        (override / "k#import.sto").write_bytes(b"STORV1.0" + bytes(0x94))
        creature = bytearray(0x338)
        creature[:8] = b"CRE V1.0"
        for pos in (0x2A0, 0x2A8, 0x2B0):
            struct.pack_into("<I", creature, pos, 0x2D4)
        struct.pack_into("<III", creature, 0x2B8, 0x2D4, 0x324, 1)
        struct.pack_into("<I", creature, 0x2C4, len(creature))
        for index in range(40):
            struct.pack_into("<H", creature, 0x2D4 + index*2, 0xFFFF)
        struct.pack_into("<H", creature, 0x2D4 + 21*2, 0)
        creature[0x324:0x32C] = b"csrjunk\0"
        # Real CUTSPY carries avatar removal: it prevents non-INSTANT actions.
        creature[0x33] = 1
        struct.pack_into("<I", creature, 0x20, 16)
        struct.pack_into("<I", creature, 0x2C8, 1)
        effect_start = len(creature)
        creature.extend(bytes(264))
        struct.pack_into("<I", creature, effect_start + 8, 271)
        for name in ("cutspy.cre", "k#telbgt.cre"):
            (override / name).write_bytes(creature)
        for name, category in (("misc47.itm", 0), ("csrbag.itm", 36), ("csrjunk.itm", 0)):
            item = bytearray(0x72)
            item[:8] = b"ITM V1  "
            struct.pack_into("<H", item, 0x1C, category)
            (override / name).write_bytes(item)
        fixture = self.root / "fixture"
        for name in ("bd0103", "bd6100", "baldur", "ar0602"):
            (fixture / f"{name}.baf").write_text(
                'IF True() THEN RESPONSE #100 Continue() END\n')
        (fixture / "bd0103.baf").write_text('''
IF Global("BD_PARTY_ITEMS","BD0103",0) GlobalLT("BD_PLOT","GLOBAL",51)
THEN RESPONSE #100
SetGlobal("BD_PARTY_ITEMS","BD0103",1)
''' + "\n".join(f'ActionOverride("PlayerChest00",TakeCreatureItems(Player{n},BACKPACK))'
                 for n in range(1, 7)) + '\nEND\n')
        (fixture / "bdsodtrn.baf").write_text('''
IF
  True()
THEN
  RESPONSE #100
    CutSceneId(Player1)
    SetGlobal("EndOfBG1","GLOBAL",1)
    SetGlobal("SOD_fromimport","GLOBAL",1)
    CopyGroundPilesTo("BD0103",[190.540])
    StartMovie("ENDMOVIE")
    FadeToColor([1.0],0)
    SetGlobal("EndOfBG1","GLOBAL",1)
    Wait(3)
    StartMovie("SODCIN01")
    FadeToColor([1.0],0)
    Wait(1)
    MoveToCampaign("SoD")
    MultiPlayerSync()
    SetCutSceneLite(TRUE)
    EndCutSceneMode()
END
''')
        predicate = 'Global("OtherModRequirement","GLOBAL",1)' if extra_predicate else ""
        (fixture / "k#telbgt.baf").write_text(f'''
IF Global("K#FrameDelay","LOCALS",0) PartyHasItem("MISC47") {predicate}
THEN RESPONSE #100
TakePartyItem("MISC47") DestroyItem("MISC47")
AddStoreItem("K#IMPORT","MISC47",1,1) Continue()
END
''')
        setup = self.root / "setup-skip-bootstrap.tp2"
        setup.write_text('BACKUP ~weidu_external/backup/skip-bootstrap~\nAUTHOR ~test~\n'
                         'BEGIN ~fixture~\nCOMPILE ~fixture~\n')
        result = self._run(setup)
        if "SUCCESSFULLY INSTALLED" not in self.transcript(result):
            raise AssertionError(self.transcript(result))
        # Fixture-only install history: never edit a real install's WeiDU.log.
        log = self._find_output(self.root, "weidu.log")
        prerequisites = [
            ("EET_END/EET_END.TP2", 0),
            *(("CHRIZ-SOD-REMIX/SETUP-CHRIZ-SOD-REMIX.TP2", n) for n in (110, 140, 150, 160)),
        ]
        log.write_text(log.read_text() + "".join(
            f"~{path}~ #0 #{number} // synthetic prerequisite\n"
            for path, number in prerequisites if number != missing_dependency))
        self.before = self.tree()
        self.tlk_before = (self.root / "lang/en_us/dialog.tlk").read_bytes()

    def tree(self):
        return {f.name.lower(): f.read_bytes() for f in (self.root / "override").iterdir() if f.is_file()}

    def install(self, language=0, game_language="en_us"):
        result = subprocess.run([
            str(WEIDU), "chriz-sod-remix/setup-chriz-sod-remix.tp2",
            "--force-install-list", "910", "--language", str(language), "--use-lang", game_language,
            "--no-exit-pause", "--noautoupdate", "--quick-log",
        ], cwd=self.root, capture_output=True, encoding="utf-8", errors="backslashreplace", timeout=60)
        return result, self.transcript(result)

    def baf(self, name):
        output = Path(self.temporary.name) / (name + "-decompile")
        output.mkdir(exist_ok=True)
        result = subprocess.run([
            str(WEIDU), str(self._find_output(self.root / "override", name + ".bcs")),
            "--game", str(self.root), "--no-exit-pause",
        ], cwd=output, capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        return self._find_output(output, name + ".baf").read_text()


@unittest.skipUnless(WEIDU.is_file(), f"WeiDU unavailable: {WEIDU}")
class OptionalSkipInstallerTests(unittest.TestCase):
    def game(self, **kwargs):
        game = SkipGame(**kwargs)
        self.addCleanup(game.cleanup)
        return game

    def test_public_install_changes_only_owned_resources_and_three_hooks(self):
        game = self.game()
        result, text = game.install()
        self.assertEqual(0, result.returncode, text)
        self.assertIn("SUCCESSFULLY INSTALLED", text)
        self.assertNotIn("WARNING", text.upper())
        after = game.tree()
        changed = {name for name in after if after[name] != game.before.get(name)}
        self.assertEqual({
            "csrskask.cre", "csrskask.bcs", "csrskhnd.cre", "csrskhnd.bcs",
            "csrskip.dlg", "csrsodgo.bcs", "csrxp910.spl",
            "bdsodtrn.bcs", "bd6100.bcs", "baldur.bcs",
        }, changed)
        for worker in ("csrskask", "csrskhnd"):
            cre = after[f"{worker}.cre"]
            for offset in (0x20, 0x2C8, 0x2C0):
                self.assertEqual(0, struct.unpack_from("<I", cre, offset)[0])
            self.assertEqual(worker.encode(), cre[0x248:0x250].rstrip(b"\0"))
            self.assertEqual(worker.encode(), cre[0x280:0x2A0].rstrip(b"\0"))
        spl = after["csrxp910.spl"]
        self.assertEqual(b"SPL V1  ", spl[:8])
        fx_off = struct.unpack_from("<I", spl, 0x6A)[0]
        self.assertEqual((104, 2, 0, 250000, 0, 1, 0), struct.unpack_from("<HBBiiBB", spl, fx_off))
        trn = game.baf("bdsodtrn")
        self.assertIn('StartMovie("ENDMOVIE")', trn)
        self.assertIn('CreateCreatureObject("csrskask",Player1,0,0,0)', trn)
        self.assertNotIn('StartMovie("SODCIN01")', trn)
        self.assertNotIn('MoveToCampaign("SoD")', trn)
        sodgo = game.baf("csrsodgo")
        self.assertIn('StartMovie("SODCIN01")', sodgo)
        self.assertIn('MoveToCampaign("SoD")', sodgo)
        helper = game.baf("csrskask")
        self.assertIn("StartDialogueNoSet(Player1)", helper)
        self.assertIn('StartCutSceneEx("csrsodgo",FALSE)', helper)
        self.assertIn('Global("CSR_SKIP_CHOICE","GLOBAL",1)', helper)
        self.assertIn('Global("CSR_SKIP_CHOICE","GLOBAL",3)', helper)
        self.assertIn('LeaveAreaLUA("BD6100"', helper)
        handoff = game.baf("csrskhnd")
        self.assertIn('CreateCreatureObject("K#TELBGT",Player1,0,0,0)', handoff)
        self.assertIn('SetGlobal("CSR_SKIP_ITEMS_READY","GLOBAL",1)', handoff)
        xp = game.baf("baldur")
        self.assertEqual(1, xp.count('ApplySpellRES("csrxp910",Player1)'))
        self.assertEqual(1, xp.count("DisplayStringNoName(Player1,"))
        self.assertIn('Global("CSR_SOD_SKIP_XP_BOOST","GLOBAL",1)', xp)
        self.assertIn('AreaCheck("AR0602")', xp)
        self.assertNotIn("AddXPObject(", xp)
        self.assertLess(xp.index('SetGlobal("CSR_SKIP_XP","GLOBAL",1)'), xp.index("ApplySpellRES"))

    def test_eeex_install_adds_standalone_modal_menu_and_dialog_fallback(self):
        game = self.game(eeex=True)
        result, text = game.install()
        self.assertEqual(0, result.returncode, text)
        self.assertNotIn("WARNING", text.upper())
        after = game.tree()
        self.assertIn("csrskip.menu", after)
        self.assertIn("m_csrskp.lua", after)
        self.assertIn(b"Play Siege of Dragonspear", after["m_csrskp.lua"])
        self.assertNotIn(b"%csr910_", after["m_csrskp.lua"])
        helper = game.baf("csrskask")
        self.assertIn('EEex_LuaAction("CSRSkip.Open()")', helper)
        self.assertIn('Global("CSR_SKIP_UI_OPEN","GLOBAL",0)', helper)
        self.assertIn("StartDialogueNoSet(Player1)", helper)

    def test_simplified_chinese_skip_menu_and_dialog_fallback(self):
        game = self.game(eeex=True)
        chinese_tlk = game.root / "lang/zh_cn/dialog.tlk"
        chinese_tlk.parent.mkdir()
        chinese_tlk.write_bytes(game.tlk_before)
        result, text = game.install(language=1, game_language="zh_cn")
        self.assertEqual(0, result.returncode, text)
        self.assertIn("SUCCESSFULLY INSTALLED", text)
        self.assertNotIn("WARNING", text.upper())
        menu = game.tree()["m_csrskp.lua"].decode("utf-8")
        self.assertNotIn("%csr910_", menu)
        self.assertNotIn("Play Siege of Dragonspear", menu)
        self.assertEqual(game.tlk_before, (game.root / "lang/en_us/dialog.tlk").read_bytes())
        tlk = chinese_tlk.read_bytes()
        for phrase in ("游玩《龙矛围攻》", "保留当前经验值", "250,000", "挑战模式认证"):
            self.assertIn(phrase, menu)
            self.assertIn(phrase.encode("utf-8"), tlk)
        self.assertNotIn(b"Play Siege of Dragonspear", tlk)

    def test_protected_eet_and_palace_resources_remain_byte_identical(self):
        game = self.game(bedroom_ground=True)
        _, text = game.install()
        self.assertIn("SUCCESSFULLY INSTALLED", text)
        after = game.tree()
        for name in ("bd0103.bcs", "bd0103.are", "bd6100.are", "k#telbgt.bcs",
                     "k#telbgt.cre", "ar0602.bcs", "campaign.2da", "startare.2da"):
            self.assertEqual(game.before[name], after[name], name)
        self.assertEqual(["csrjunk"], parse_containers(after["bd0103.are"])["UnrelatedLoot"]["items"])

    def test_missing_import_container_returns_control_without_xp(self):
        game = self.game()
        _, text = game.install()
        self.assertIn("SUCCESSFULLY INSTALLED", text)
        blocks = probe._load_verifier().baf_blocks(game.baf("bd6100"))
        guards = [(t, a) for t, a in blocks if '!Exists("K#ImportContainer")' in t]
        self.assertEqual(1, len(guards))
        for statement in ('SetGlobal("CSR_SKIP_PHASE","GLOBAL",98)',
                          'SetGlobal("CSR_SKIP_FAILED","GLOBAL",1)',
                          "SetCutSceneLite(FALSE)", "EndCutSceneMode()",
                          "FadeFromColor([10.0],0)", "DisplayStringHeadNoLog(Player1,"):
            self.assertIn(statement, guards[0][1])
        self.assertNotIn("csrxp910", guards[0][1])
        self.assertNotIn("K#TELBGT", guards[0][1])

    def test_missing_or_damaged_cutspy_uses_a_minimal_owned_helper(self):
        for damaged in (False, True):
            with self.subTest(damaged=damaged):
                game = self.game()
                donor = game.root / "override/cutspy.cre"
                if damaged:
                    donor.write_bytes(b"CRE V1.0")
                else:
                    donor.unlink()
                before = game.tree()
                result, text = game.install()
                self.assertEqual(result.returncode, 0, text)
                self.assertNotIn("WARNING", text.upper())
                after = game.tree()
                for worker, dlg in (("csrskask", b"csrskip\0"), ("csrskhnd", b"\0" * 8)):
                    creature = after[f"{worker}.cre"]
                    self.assertEqual(len(creature), 0x324)
                    self.assertEqual(creature[:8], b"CRE V1.0")
                    self.assertEqual(struct.unpack_from("<HHI", creature, 0x24), (1, 1, 0xd300))
                    for offset in (0x2a4, 0x2ac, 0x2b4, 0x2c0, 0x2c8):
                        self.assertEqual(struct.unpack_from("<I", creature, offset)[0], 0)
                    slots = struct.unpack_from("<I", creature, 0x2b8)[0]
                    self.assertEqual(struct.unpack_from("<40H", creature, slots), (0xffff,) * 39 + (0,))
                    self.assertEqual(creature[0x248:0x250], worker.encode())
                    self.assertEqual(creature[0x250:0x270], bytes(32))
                    self.assertEqual(creature[0x2cc:0x2d4], dlg)
                for name in ("cutspy.cre", "k#telbgt.cre", "k#telbgt.bcs", "bd6100.are"):
                    self.assertEqual(after.get(name), before.get(name), name)
                (game.root / "minimal-tail.tp2").write_text(
                    'BACKUP ~minimal-tail-backup~ AUTHOR ~fixture~ '
                    'LANGUAGE ~English~ ~english~ ~chriz-sod-remix/languages/english/csrskip.tra~ '
                    'BEGIN ~skip again~ INCLUDE ~chriz-sod-remix/lib/comp910.tpa~', encoding="ascii")
                result = subprocess.run([str(WEIDU), "minimal-tail.tp2", "--force-install-list", "0",
                    "--language", "0", "--no-exit-pause"], cwd=game.root, capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertNotIn("WARNING", (result.stdout + result.stderr).upper())
                self.assertEqual(after, game.tree())

    def test_second_tail_replaces_owned_hooks(self):
        game = self.game(eeex=True)
        result, text = game.install()
        self.assertEqual(result.returncode, 0, text)
        first = game.tree()
        (game.root / 'second.tp2').write_text(
            'BACKUP ~second-backup~ AUTHOR ~fixture~ '
            'LANGUAGE ~English~ ~english~ ~chriz-sod-remix/languages/english/csrskip.tra~ '
            'BEGIN ~skip again~ INCLUDE ~chriz-sod-remix/lib/comp910.tpa~'
        )
        result = subprocess.run([str(WEIDU), 'second.tp2', '--force-install-list', '0',
            '--language', '0', '--no-exit-pause'], cwd=game.root, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('WARNING', (result.stdout + result.stderr).upper())
        self.assertEqual(first, game.tree())

    def test_public_platform_and_prerequisite_gates_do_not_mutate_resources(self):
        for kwargs in ({"eet": False}, {"missing_dependency": 160}):
            with self.subTest(**kwargs):
                game = self.game(**kwargs)
                _, text = game.install()
                self.assertIn("SKIPPING:", text)
                self.assertNotIn("SUCCESSFULLY INSTALLED", text)
                self.assertEqual(game.before, game.tree())


if __name__ == "__main__":
    unittest.main()
