"""Real WeiDU checks for the Avernus one-way portal and grate/chain removal."""
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research/scripts'))
from test_comp291_installer import ROOT, WEIDU, compact, tree, write_fake_game

FOREIGN = '''IF
  Global("FOREIGN_PORTAL","GLOBAL",0)
THEN
  RESPONSE #100
    SetGlobal("FOREIGN_PORTAL","GLOBAL",7)
    Continue()
END
'''
GATHER = '''IF
  Opened([PC])
  !Range(Player1,25)
THEN
  RESPONSE #100
    DisplayStringNoName(Player1,0)
END
'''
ACTIVATION = '''IF
  Global("bd_hellevator","global",0)
  OR(2)
    Opened([PC])
    Closed([PC])
THEN
  RESPONSE #100
    StartCutSceneMode()
    ClearAllActions()
    SetGlobal("bd_hellevator","global",1)
    StartCutSceneEx("bdcut55",FALSE)
END
'''
ARRIVAL = '''IF
  True()
THEN
  RESPONSE #100
''' + ''.join(f'    ActionOverride(Player{i},LeaveAreaLUA("bd4700","",[1200.900],0))\n'
              for i in range(2, 7)) + '''    LeaveAreaLUAPanic("bd4700","",[1285.870],0)
    LeaveAreaLUA("bd4700","",[1285.870],0)
    StartCutSceneEx("bdcut57",FALSE)
END
'''
AREA_ENTRY = '''IF
  GlobalLT("bd_plot","global",560)
THEN
  RESPONSE #100
    SetGlobal("bd_plot","global",560)
    StartCutSceneEx("bdcut57",FALSE)
END
'''


def area():
    doors = 0xf4
    notes = doors + 2 * 0xc8
    data = bytearray(notes + 2 * 0x34)
    data[:8] = b'AREAV1.0'
    struct.pack_into('<II', data, 0xa4, 2, doors)
    struct.pack_into('<II', data, 0xc4, notes, 2)
    for i, script in enumerate((b'FOREIGN', b'BDELEV01')):
        p = doors + i * 0xc8
        data[p:p + 0xc8] = bytes([0x40 + i]) * 0xc8
        data[p + 0x80:p + 0x88] = script.ljust(8, b'\0')
        struct.pack_into('<HH', data, p + 0x74, 1354, 1114)
    struct.pack_into('<HHI', data, notes, 100, 200, 0)
    struct.pack_into('<HHI', data, notes + 0x34, 1340, 1150, 0)
    return bytes(data)


def make_wed_and_tis(pvrz=True, width=40, height=30):
    cells = width * height
    ov_off = 0x20
    sec_off = ov_off + 24
    tm_off = sec_off + 20
    lut_off = tm_off + cells * 10
    poly_off = lut_off + cells * 2
    # 9 wall polygons: 7 elevator chain/grate polygons + 2 brazier polygons that must survive
    wall_boxes = [
        (1417, 1502, 1084, 1163),  # brazier (keep)
        (1274, 1294, 771, 1000),   # top chain (remove)
        (1263, 1282, 793, 1053),   # upper center chain (remove)
        (1263, 1283, 1030, 1330),  # lower center chain (remove)
        (1033, 1054, 924, 1161),   # left chain (remove)
        (1501, 1523, 884, 1165),   # right chain (remove)
        (1287, 1540, 978, 1195),   # right grate rail (remove)
        (1020, 1287, 978, 1185),   # left grate rail (remove)
        (1413, 1447, 1044, 1084),  # stone plinth (keep)
    ]
    wed = bytearray(poly_off + len(wall_boxes) * 18)
    wed[:8] = b'WED V1.3'
    struct.pack_into('<IIIIII', wed, 8, 1, 0, ov_off, sec_off, poly_off, poly_off)
    struct.pack_into('<HH', wed, ov_off, width, height)
    wed[ov_off + 4:ov_off + 12] = b'BD4600\0\0'
    struct.pack_into('<II', wed, ov_off + 16, tm_off, lut_off)
    struct.pack_into('<IIIII', wed, sec_off, len(wall_boxes), poly_off, poly_off, poly_off, poly_off)
    for cell in range(cells):
        struct.pack_into('<HHH', wed, tm_off + cell * 10, cell, 1, 0xFFFF)
        struct.pack_into('<H', wed, lut_off + cell * 2, cell)
    for i, (minx, maxx, miny, maxy) in enumerate(wall_boxes):
        po = poly_off + i * 18
        struct.pack_into('<IIBBHHHH', wed, po, i * 4, 4, 1, 255, minx, maxx, miny, maxy)

    stride = 12 if pvrz else 5120
    tis = bytearray(24 + cells * stride)
    tis[:8] = b'TIS V1  '
    struct.pack_into('<IIII', tis, 8, cells, stride, 24, 64)
    if pvrz:
        for i in range(cells):
            struct.pack_into('<iii', tis, 24 + i * 12, 50, (i % 16) * 64, (i // 16) * 64)
    return bytes(wed), bytes(tis)


def make_sr_bmp():
    # Minimal 4-bit BMP: 54-byte header + 64-byte palette + 16 pixel bytes
    pix_off = 54 + 64
    bmp = bytearray(pix_off + 16)
    bmp[0:2] = b'BM'
    struct.pack_into('<I', bmp, 0x0A, pix_off)
    struct.pack_into('<H', bmp, 0x1C, 4)
    # Mix of stone (7), metal grate (4), obstacle (8), lava (c)
    bmp[pix_off:pix_off + 4] = bytes([0x44, 0x47, 0x74, 0x8C])
    bmp[pix_off + 4:pix_off + 8] = bytes([0x84, 0x4D, 0x77, 0xCC])
    return bytes(bmp)


@unittest.skipUnless(WEIDU.is_file(), 'real WeiDU unavailable; set WEIDU_EXE')
class PortalInstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='csr285-portal-')
        self.addCleanup(self.temp.cleanup)
        self.game = Path(self.temp.name)
        write_fake_game(self.game)
        self.override = self.game / 'override'
        additions = {
            'action': '''120 StartCutSceneEx(S:CutScene*,I:Evaluate*BOOLEAN)
133 ClearAllActions()
63 Wait(I:Time*)
272 CreateVisualEffect(S:Object*,P:Location*)
191 LeaveAreaLUA(S:Area*,S:Parchment*,P:Location*,I:Direction*)
267 LeaveAreaLUAPanic(S:Area*,S:Parchment*,P:Location*,I:Direction*)
138 SetDialogue(S:DialogFile*)
169 DestroySelf()
252 CreateCreatureObject(S:ResRef*,O:Object*,I:Usage1*,I:Usage2*,I:Usage3*)
7 CreateCreature(S:NewObject*,P:Location*,I:Face*DIR)
241 Calm(O:Target*)
198 StartDialogueNoSet(O:Object*)
160 ApplySpell(O:Target*,I:Spell*Spell)
173 AddJournalEntry(I:Entry*,I:Type*Jourtype)
151 DisplayString(O:Object*,I:StrRef*)
347 DisplayStringPointLog(P:Location*,I:StrRef*)
228 CutSceneId(O:Object*)
115 SetGlobalTimer(S:Name*,S:Area*,I:Time*GTimes)
''',
            'trigger': '''0x0052 Opened(O:Object*)
0x0053 Closed(O:Object*)
0x0070 Clicked(O:Object*)
0x4018 Range(O:Object*,I:Range*)
0x4034 GlobalLT(S:Name*,S:Area*,I:Value*)
0x4037 StateCheck(O:Object*,I:State*STATE)
0x4054 NumInPartyLT(I:Num*)
0x407A InMyArea(O:Object*)
0x40D5 NearLocation(O:Object*,I:PointX*,I:PointY*,I:Range*)
0x408F GlobalTimerExpired(S:Name*,S:Area*)
''',
            'object': (
                ''.join(f'{20 + i} Player{i}\n' for i in range(2, 7))
                + ''.join(f'{40 + i} Player{i}Fill\n' for i in range(1, 7))
            ),
            'ea': '0 ANYONE\n2 PC\n',
            'state': '0x00000FC0 STATE_REALLY_DEAD\n',
        }
        for name, lines in additions.items():
            path = self.override / (name + '.ids')
            existing = path.read_text() if path.is_file() else ''
            path.write_text(existing + lines)
        (self.override / 'bd4600.are').write_bytes(area())
        (self.override / 'ddoorh.vvc').write_bytes(b'PORTAL VFX SENTINEL')
        (self.override / 'unrelated.itm').write_bytes(b'FOREIGN ITEM SENTINEL')
        (self.game / 'weidu.log').write_text('')
        (self.game / 'fixture').mkdir()
        (self.game / 'chriz-sod-remix/lib').mkdir(parents=True)
        (self.game / 'chriz-sod-remix/dlg').mkdir(parents=True)
        shutil.copy2(ROOT / 'chriz-sod-remix/lib/overwrite.tpa', self.game / 'chriz-sod-remix/lib/overwrite.tpa')
        shutil.copy2(ROOT / 'chriz-sod-remix/lib/comp285_portal.tpa',
                     self.game / 'chriz-sod-remix/lib/comp285_portal.tpa')
        shutil.copy2(ROOT / 'chriz-sod-remix/lib/comp285_visuals.tpa',
                     self.game / 'chriz-sod-remix/lib/comp285_visuals.tpa')
        shutil.copy2(ROOT / 'chriz-sod-remix/dlg/csr285pt.d',
                     self.game / 'chriz-sod-remix/dlg/csr285pt.d')
        for language in ('english', 'schinese'):
            folder = Path('chriz-sod-remix/languages') / language
            (self.game / folder).mkdir(parents=True)
            for filename in ('csr285pt.tra', 'setup.tra'):
                shutil.copy2(ROOT / folder / filename, self.game / folder / filename)
        shutil.copytree(ROOT / 'chriz-sod-remix/art/portal',
                        self.game / 'chriz-sod-remix/art/portal')
        (self.game / 'fixture/setup-fixture.tp2').write_text('''BACKUP ~fixture/backup~
AUTHOR ~fixture~
BEGIN ~fixtures~
COMPILE ~fixture/bdelev01.baf~ ~fixture/bdcut56.baf~ ~fixture/bd4700.baf~ ~fixture/bd4600.baf~
''')

    def run_weidu(self, *args):
        return subprocess.run([str(WEIDU), *args, '--game', str(self.game),
                               '--use-lang', 'en_US', '--no-exit-pause'],
                              cwd=self.game, capture_output=True, encoding='utf-8', errors='backslashreplace', timeout=45)

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('FATAL ERROR', result.stdout + result.stderr)
        self.assertNotIn('WARNING', (result.stdout + result.stderr).upper())

    def fixture(self, activation=ACTIVATION, arrival=ARRIVAL):
        for name, text in [('bdelev01', FOREIGN + GATHER + activation),
                           ('bdcut56', arrival), ('bd4700', AREA_ENTRY + FOREIGN),
                           ('bd4600', FOREIGN)]:
            (self.game / 'fixture' / f'{name}.baf').write_text(text)
        self.assert_ok(self.run_weidu('fixture/setup-fixture.tp2', '--force-install-list', '0'))

    def install(self, name='portal', include_visuals=False, language=0):
        vis_inc = 'INCLUDE ~chriz-sod-remix/lib/comp285_visuals.tpa~\nLAF csr285_visuals_preflight END\nLAF csr285_visuals_install END\n' if include_visuals else ''
        (self.game / f'{name}.tp2').write_text(f'''BACKUP ~{name}-backup~
AUTHOR ~fixture~
LANGUAGE ~English~ ~english~ ~chriz-sod-remix/languages/english/setup.tra~
LANGUAGE ~Simplified Chinese~ ~schinese~ ~chriz-sod-remix/languages/schinese/setup.tra~
BEGIN ~portal~
{vis_inc}INCLUDE ~chriz-sod-remix/lib/comp285_portal.tpa~
LAF csr285_portal_preflight END
LAF csr285_portal_install END
''')
        return self.run_weidu(f'{name}.tp2', '--language', str(language), '--force-install-list', '0')

    def test_simplified_chinese_portal_dialog_and_prompts(self):
        self.fixture()
        self.assert_ok(self.install(language=1))
        tlk = (self.game / 'lang/en_us/dialog.tlk').read_bytes()
        for phrase in ('玄武岩高台', '单向传送门', '现在要启动传送门吗', '立刻穿过传送门',
                       '做好准备再来', '必须先集合队伍'):
            self.assertIn(phrase.encode('utf-8'), tlk)
        self.assertNotIn(b'One-Way Portal', tlk)

    def decompile(self, script='bdelev01'):
        out = self.game / f'decompiled-{script}'
        if out.exists():
            shutil.rmtree(out)
        out.mkdir()
        self.assert_ok(self.run_weidu(str(self.override / f'{script}.bcs'), '--out', str(out)))
        return (out / f'{script}.baf').read_text()

    def decompile_dlg(self, dlg='csr285pt'):
        out = self.game / f'decompiled-{dlg}'
        if out.exists():
            shutil.rmtree(out)
        out.mkdir()
        self.assert_ok(self.run_weidu(str(self.override / f'{dlg}.dlg'), '--out', str(out)))
        return (out / f'{dlg}.d').read_text()

    def assert_activation(self):
        script = compact(self.decompile('bdelev01'))
        self.assertIn(compact(FOREIGN + GATHER), script)
        self.assertNotIn('"BDCUT55"', script)
        self.assertEqual(script.count('CREATECREATURE("CSR285PT",[1278.1120],0)'), 1)
        self.assertIn('SETGLOBAL("CSR285_PORTAL_ASK","BD4600",1)', script)

        go = compact(self.decompile('csr285go'))
        self.assertEqual(go.count('STARTCUTSCENEEX("BDCUT56",FALSE)'), 1)
        self.assertIn('SETGLOBAL("BD_HELLEVATOR","GLOBAL",5)', go)
        self.assertIn('SETGLOBAL("BD_PLOT","GLOBAL",560)', go)
        self.assertIn('CREATEVISUALEFFECT("DDOORH",[1278.1120])', go)

        pr = compact(self.decompile('csr285pr'))
        self.assertEqual(pr.count('CREATECREATURE("CSR285PT",[1278.1120],0)'), 1)
        self.assertIn('CLICKED([ANYONE])', pr)

        dlg = compact(self.decompile_dlg('csr285pt'))
        self.assertIn('STARTCUTSCENEEX("CSR285GO",FALSE)', dlg)
        self.assertIn('SETGLOBAL("CSR285_PORTAL_ASK","BD4600",0)', dlg)
        self.assertIn('SETGLOBAL("CSR285_PORTAL_ASK","BD4600",2)', dlg)

        area_scr = compact(self.decompile('bd4600'))
        self.assertIn('SETGLOBAL("CSR285_PORTAL_HINT","BD4600",1)', area_scr)
        self.assertIn(compact(FOREIGN), area_scr)

    def test_portal_animations_region_dialog_and_idempotency(self):
        self.fixture()
        before = {p.name: p.read_bytes() for p in self.override.iterdir()}
        self.assert_ok(self.install())
        self.assert_activation()

        after = (self.override / 'bd4600.are').read_bytes()
        # Door01 sound cleared
        self.assertEqual(after[0xf4 + 0xc8 + 0x58:0xf4 + 0xc8 + 0x68], bytes(16))
        # 15 portal animations added (12 glyphs + swirl + standing portal + plinth rune)
        ac, aoff = struct.unpack_from('<II', after, 0xac)
        self.assertEqual(ac, 15)
        bams = [after[aoff + i * 0x4c + 0x28:aoff + i * 0x4c + 0x30].split(b'\0', 1)[0] for i in range(ac)]
        self.assertEqual(bams.count(b'SPSCHGI'), 13)
        self.assertIn(b'BDETHER', bams)
        self.assertIn(b'SPDIMNDR', bams)
        # Clickable center portal region added with travel cursor (28) and CSR285PR script
        rc, roff = struct.unpack_from('<HI', after, 0x5a)
        self.assertEqual(rc, 1)
        self.assertEqual(after[roff:roff + 12], b'CSR285Portal')
        self.assertEqual(struct.unpack_from('<H', after, roff + 0x20)[0], 1)
        self.assertEqual(struct.unpack_from('<I', after, roff + 0x34)[0], 28)
        self.assertEqual(after[roff + 0x7c:roff + 0x84], b'CSR285PR')

        # Unrelated files preserved
        for name, data in before.items():
            if name not in {'bdelev01.bcs', 'bd4600.are', 'bd4600.bcs'}:
                self.assertEqual((self.override / name).read_bytes(), data, name)

        # Second install is byte-for-byte idempotent across the entire override tree
        patched = tree(self.override)
        self.assert_ok(self.install('second'))
        self.assertEqual(tree(self.override), patched)

    def test_changed_activation_is_overwritten(self):
        self.fixture(activation=ACTIVATION.replace('"bdcut55"', '"foreign"'))
        self.assert_ok(self.install())
        self.assert_activation()

    def test_missing_activation_is_created(self):
        self.fixture(activation='')
        self.assert_ok(self.install())
        self.assert_activation()

    def test_duplicate_activation_is_replaced_once(self):
        self.fixture(activation=ACTIVATION + ACTIVATION)
        self.assert_ok(self.install())
        self.assert_activation()

    def test_unowned_arrival_is_preserved(self):
        self.fixture(arrival=ARRIVAL.replace('    StartCutSceneEx', '    StartCutSceneEx("bdcut57",FALSE)\n    StartCutSceneEx'))
        before = (self.override / 'bdcut56.bcs').read_bytes()
        self.assert_ok(self.install())
        self.assert_activation()
        self.assertEqual((self.override / 'bdcut56.bcs').read_bytes(), before)

    def test_missing_switch_and_label_are_created(self):
        self.fixture()
        source = bytearray(area())
        struct.pack_into('<I', source, 0xa4, 0)
        struct.pack_into('<I', source, 0xc8, 0)
        (self.override / 'bd4600.are').write_bytes(source)
        self.assert_ok(self.install())
        result = (self.override / 'bd4600.are').read_bytes()
        self.assertEqual(struct.unpack_from('<I', result, 0xa4)[0], 1)
        door = struct.unpack_from('<I', result, 0xa8)[0]
        self.assertEqual(result[door + 0x80:door + 0x88], b'BDELEV01')
        self.assertEqual(struct.unpack_from('<I', result, 0xc8)[0], 1)
        self.assertEqual(struct.unpack_from('<H', result, 0x80)[0], 21)
        self.assert_activation()
        before = tree(self.override)
        self.assert_ok(self.install('second'))
        self.assertEqual(tree(self.override), before)

    def test_malformed_area_does_not_block_the_portal_script(self):
        self.fixture()
        (self.override / 'bd4600.are').write_bytes(b'AREAV1.0')
        self.assert_ok(self.install())
        self.assertEqual((self.override / 'bd4600.are').read_bytes(), b'AREAV1.0')
        self.assert_activation()

    def test_visuals_pvrz_wall_removal_searchmap_and_idempotency(self):
        self.fixture()
        wed, tis = make_wed_and_tis(pvrz=True)
        (self.override / 'bd4600.wed').write_bytes(wed)
        (self.override / 'bd4600.tis').write_bytes(tis)
        (self.override / 'bd4600sr.bmp').write_bytes(make_sr_bmp())
        self.assert_ok(self.install(include_visuals=True))

        # PVRZ pages 90 & 91 copied (case-insensitive check for Linux/Windows WeiDU)
        ov_upper = {p.name.upper() for p in self.override.iterdir()}
        self.assertIn('B460090.PVRZ', ov_upper)
        self.assertIn('B460091.PVRZ', ov_upper)
        # Exactly 175 tiles point to pages 90 or 91
        patched_tis = (self.override / 'bd4600.tis').read_bytes()
        tc = struct.unpack_from('<I', patched_tis, 8)[0]
        p_new = [i for i in range(tc) if struct.unpack_from('<i', patched_tis, 24 + i * 12)[0] in (90, 91)]
        self.assertEqual(len(p_new), 175)

        # 7 elevator chain/grate wall polygons zeroed; 2 brazier/plinth polygons intact
        patched_wed = (self.override / 'bd4600.wed').read_bytes()
        sec_off = struct.unpack_from('<I', patched_wed, 0x14)[0]
        pc, poff = struct.unpack_from('<II', patched_wed, sec_off)
        active_walls = [i for i in range(pc) if struct.unpack_from('<I', patched_wed, poff + i * 18 + 4)[0] > 0]
        self.assertEqual(active_walls, [0, 8])

        # Searchmap metal grate nibbles (4) converted to stone (7); obstacles (8/c/d) preserved
        sr = (self.override / 'bd4600sr.bmp').read_bytes()
        pix_off = struct.unpack_from('<I', sr, 0x0A)[0]
        self.assertEqual(sr[pix_off:pix_off + 8], bytes([0x77, 0x77, 0x77, 0x8C, 0x87, 0x7D, 0x77, 0xCC]))

        # Byte-for-byte idempotent on reinstall
        first_tree = tree(self.override)
        self.assert_ok(self.install('second', include_visuals=True))
        self.assertEqual(tree(self.override), first_tree)

    def test_visuals_palette_tis_fallback(self):
        self.fixture()
        wed, tis = make_wed_and_tis(pvrz=False)
        (self.override / 'bd4600.wed').write_bytes(wed)
        (self.override / 'bd4600.tis').write_bytes(tis)
        self.assert_ok(self.install(include_visuals=True))
        ov_upper = {p.name.upper() for p in self.override.iterdir()}
        self.assertNotIn('B460090.PVRZ', ov_upper)
        self.assertNotIn('B460091.PVRZ', ov_upper)
        patched_tis = (self.override / 'bd4600.tis').read_bytes()
        self.assertNotEqual(patched_tis, tis)


if __name__ == '__main__':
    unittest.main()
