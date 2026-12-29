"""Install the actual public 256 entry across all composed production libraries.

Every resource is a synthetic fixture; no installed game is used or modified.
The source-world fixture is compiled by WeiDU before recording the baseline.
"""
from __future__ import annotations

from pathlib import Path
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_comp256_ai import write_ai_fixture, run_weidu
from test_comp256_creatures import creature, item, ITEMS, book, u
import test_comp256_world as world_fixtures
from test_comp256_text import dialogue, item as bwoosh_item
from test_comp256_visuals import wed, tis
from test_comp291_installer import WEIDU, tree
from test_comp256_timer import write_timer_ids


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_TP2 = 'chriz-sod-remix/setup-chriz-sod-remix.tp2'


@unittest.skipUnless(WEIDU.is_file(), 'real WeiDU unavailable; set WEIDU_EXE')
class PublicBridgeInstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='csr256-public-')
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name)
        write_ai_fixture(self.game)
        # Unix WeiDU expects lowercase physical source filenames. Keep the
        # tracked art filenames intact and normalize only this disposable copy.
        if os.name != 'nt':
            for source in (self.game/'chriz-sod-remix/art/bridge').iterdir():
                if source.name != source.name.lower():
                    source.rename(source.with_name(source.name.lower()))
        self.override = self.game/'override'
        world = world_fixtures.BridgeWorldTests()
        world.setUp()
        self.addCleanup(world.doCleanups)
        world.fixture()
        for file in world.override.glob('*.ids'):
            target = self.override/file.name
            current = target.read_text() if target.exists() else 'IDS V1.0\n'
            additions = [line for line in file.read_text().splitlines()
                         if line and not line.startswith('IDS') and line not in current.splitlines()]
            target.write_text(current+'\n'+'\n'.join(additions)+'\n')
        for name in ('bd2000.are', 'bd2000.bcs'):
            shutil.copy2(world.override/name, self.override/name)
        (self.override/'bdbence.bcs').write_bytes(b'SC\nSC\n')
        # Public controller stage 1 displays its warning in the log.
        action = self.override/'action.ids'
        action.write_text(action.read_text()+'262 DisplayStringNoName(O:Object*,I:StrRef*)\n')
        write_timer_ids(self.game)
        for ref in ('BDOLONEI BDCRUE45 BDELFIRL BDELFIRM BDELFIRG '
                    'ELEARL01 ELEAR01 ELEARG01').split():
            (self.override/(ref+'.cre').lower()).write_bytes(creature(
                cls=1 if ref == 'BDOLONEI' else 2,
                hp=52 if ref == 'BDOLONEI' else 108,
                immunity=ref.startswith('ELEAR') or ref in ('BDELFIRM', 'BDELFIRG')))
        for ref in ITEMS:
            (self.override/(ref+'.itm').lower()).write_bytes(item(fire=ref.startswith('FIRE')))
        (self.override/'bdphosse.dlg').write_bytes(dialogue())
        (self.override/'bdbwoosh.itm').write_bytes(bwoosh_item())
        for name in ('BD2000', 'BD2000N'):
            (self.override/(name+'.wed').lower()).write_bytes(wed(name))
            (self.override/(name+'.tis').lower()).write_bytes(tis())
        # This old stopgap donor is never altered by the replacement component.
        (self.override/'bdkegx.cre').write_bytes(creature(hp=25))

    def run_public(self, *args):
        return subprocess.run([str(WEIDU), PUBLIC_TP2, *args,
                               '--game', str(self.game), '--language', '0',
                               '--use-lang', 'en_US', '--no-exit-pause', '--skip-at-view'],
                              cwd=self.game, capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=90)

    def success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertIn('SUCCESSFULLY INSTALLED', result.stdout)
        self.assertFalse((self.game/'-').exists(), 'Preflight must not write a literal dash file')

    def script_blocks(self, ref):
        result = run_weidu(self.game, str(self.override/(ref+'.bcs')))
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        source = (self.game/(ref+'.baf')).read_text().upper()
        return re.findall(r'IF\n.*?\nEND', source, re.S)

    def install_legacy_bridge(self):
        """Install the actual composed 256 without its newly added clock calls.

        This edits only a disposable copy of installer source. WeiDU creates
        the old installed component/log, so 258 exercises its real append path.
        """
        path = self.game/'chriz-sod-remix/lib/comp256.tpa'
        original = path.read_text()
        legacy, includes = re.subn(r'^INCLUDE ~(?:chriz-sod-remix|%csr_root%)/lib/comp256_timer\.tpa~\s*$',
                                  '', original, flags=re.M)
        legacy, calls = re.subn(r'LAF csr256_timer_(?:preflight|install)\b.*?\bEND',
                               '', legacy, flags=re.S)
        self.assertEqual(1, includes)
        self.assertEqual(2, calls)
        path.write_text(legacy)
        try:
            self.success(self.run_public('--force-install-list', '256'))
        finally:
            path.write_text(original)
        self.assertFalse((self.override/'csr26end.bcs').exists())
        self.assertNotIn('CSR256_CLOCK', '\n'.join(self.script_blocks('bd2000')))

    def test_clock_append_requires_base_component_before_any_write(self):
        before = tree(self.override)
        result = self.run_public('--force-install-list', '258')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertIn('SKIPPING:', result.stdout)
        self.assertIn('Install component 256', result.stdout)
        self.assertNotIn('#258', (self.game/'weidu.log').read_text())
        self.assertEqual(before, tree(self.override))

    def test_clock_append_after_fresh_base_is_byte_exact_noop(self):
        self.success(self.run_public('--force-install-list', '256'))
        before = tree(self.override)
        self.assertIn('CSR26END.BCS', before)
        tlk = (self.game/'lang/en_us/dialog.tlk').read_bytes()
        self.success(self.run_public('--force-install-list', '258'))
        self.assertEqual(before, tree(self.override))
        self.assertEqual(tlk, (self.game/'lang/en_us/dialog.tlk').read_bytes())
        self.assertIn('#258', (self.game/'weidu.log').read_text())
        result = self.run_public('--force-uninstall-list', '258')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(before, tree(self.override))

    def test_clock_append_upgrades_real_legacy_install_without_rebuilding_encounter(self):
        self.install_legacy_bridge()
        before = tree(self.override)
        self.success(self.run_public('--force-install-list', '258'))
        after = tree(self.override)
        self.assertEqual({'BD2000.BCS'}, {name for name in before if before[name] != after[name]})
        self.assertEqual({'CSR26END.BCS'}, set(after) - set(before))
        source = '\n'.join(self.script_blocks('bd2000'))
        self.assertIn('CSR256_CLOCK', source)
        self.assertIn('CSR256_DUE', source)
        log = (self.game/'weidu.log').read_text()
        self.assertIn('#256', log)
        self.assertIn('#258', log)
        result = self.run_public('--force-uninstall-list', '258')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(before, tree(self.override))

    def test_foreign_failure_helper_is_overwritten(self):
        (self.override/'csr26end.bcs').write_bytes(b'FOREIGN COLLAPSE HELPER')
        self.success(self.run_public('--force-install-list', '256'))
        self.assertIn('GAMEOVER(', '\n'.join(self.script_blocks('csr26end')))

    def test_default_scripts_only_differ_from_challenge_by_sequencer_blocks(self):
        self.success(self.run_public('--force-install-list', '256'))
        self.assertNotIn('#257', (self.game/'weidu.log').read_text())
        for role in ('f', 'c'):
            standard = self.script_blocks(f'csr26{role}ma')
            challenge = self.script_blocks(f'csr26{role}mx')
            # Challenge adds 19 blocks on Fire (1 reserve + 6 state-3 fire + 6 legacy v0.6.19
            # state-1 fire + 6 ESC2 Flame Arrow siblings) and 25 on Control (+ 6 ESC1 Malison siblings).
            # Standard blocks stay verbatim unchanged.
            pure_seq = [b for b in challenge if 'CSR256_SEQUENCE' in b]
            expected_count = 19 if role == 'f' else 25
            self.assertEqual(len(pure_seq), expected_count, role)
            self.assertFalse(any('CSR256_SEQUENCE' in b for b in standard))
            self.assertFalse(any('CSR256_ESC' in b for b in standard))
            self.assertEqual(standard, [b for b in challenge if b not in pure_seq])
            mage = (self.override/f'csr26{role}mi.cre').read_bytes()
            self.assertEqual(mage[0x248:0x250], f'CSR26{role.upper()}MA'.encode())
        fire = '\n'.join(self.script_blocks('csr26fma'))
        self.assertIn('SPELLRES("SPWI305","CSR256F1")', fire)
        self.assertIn('SEE(NEARESTENEMYOF(MYSELF))', fire)

    def test_challenge_changes_only_two_insane_script_pointers_and_uninstalls_exactly(self):
        self.success(self.run_public('--force-install-list', '256'))
        before = tree(self.override)
        original = {role: (self.override/f'csr26{role}mi.cre').read_bytes()
                    for role in ('f', 'c')}
        self.success(self.run_public('--force-install-list', '257'))
        changed = {key for key in before if before[key] != tree(self.override)[key]}
        self.assertEqual(changed, {'CSR26FMI.CRE', 'CSR26CMI.CRE'})
        self.assertEqual(set(tree(self.override)), set(before))
        for role in ('f', 'c'):
            expected = bytearray(original[role])
            expected[0x248:0x250] = f'CSR26{role.upper()}MX'.encode()
            self.assertEqual((self.override/f'csr26{role}mi.cre').read_bytes(), expected)
        result = self.run_public('--force-uninstall-list', '257')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(tree(self.override), before)
        self.assertIn('#256', (self.game/'weidu.log').read_text())

    def test_challenge_requires_base_component_before_any_write(self):
        before = tree(self.override)
        result = self.run_public('--force-install-list', '257')
        # WeiDU reports an unmet REQUIRE_COMPONENT as a successful skip.
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertIn('SKIPPING:', result.stdout)
        self.assertIn('Install component 256', result.stdout)
        self.assertNotIn('#257', (self.game/'weidu.log').read_text())
        self.assertEqual(tree(self.override), before)

    def test_challenge_writes_both_pointers_despite_changed_second_mage(self):
        self.success(self.run_public('--force-install-list', '256'))
        path = self.override/'csr26cmi.cre'
        mage = bytearray(path.read_bytes())
        mage[0x248:0x250] = b'FOREIGNX'
        path.write_bytes(mage)
        before = {role: (self.override/f"csr26{role}mi.cre").read_bytes() for role in ("f", "c")}
        tlk = (self.game/'lang/en_us/dialog.tlk').read_bytes()
        result = self.run_public('--force-install-list', '257')
        self.success(result)
        for role in ('f', 'c'):
            actual = (self.override/f'csr26{role}mi.cre').read_bytes()
            expected = bytearray(before[role])
            expected[0x248:0x250] = f'CSR26{role.upper()}MX'.encode()
            self.assertEqual(actual, expected)
        self.assertEqual((self.game/'lang/en_us/dialog.tlk').read_bytes(), tlk)

    def test_foreign_challenge_script_is_overwritten(self):
        (self.override/'csr26cmx.bcs').write_bytes(b'FOREIGN AI')
        self.success(self.run_public('--force-install-list', '256'))
        self.assertIn('CSR256_SEQUENCE', '\n'.join(self.script_blocks('csr26cmx')))

    def test_public_install_and_uninstall_restore_all_original_resources(self):
        original = tree(self.override)
        source_wed = (self.override/'bd2000.wed').read_bytes()
        self.success(self.run_public('--force-install-list', '256'))
        log = (self.game/'weidu.log').read_text()
        self.assertIn('#256', log)
        self.assertNotIn('#255', log)
        for name in ('csr26fma.bcs', 'csr26cma.bcs', 'csr26mel.bcs',
                     'CSR256FM.CRE', 'CSR256CM.CRE', 'CSR256G1.CRE',
                     'CSR26E1G.CRE', 'CSR26F1G.CRE', 'B200090.PVRZ', 'B2000N90.PVRZ'):
            self.assertTrue((self.override/name.lower()).is_file(), name)
        fire = (self.override/'csr256fm.cre').read_bytes()
        self.assertEqual(book(fire)['SPWI305'], 1)
        self.assertEqual(book(fire)['SPWI408'], 2)
        self.assertEqual(book(fire)['SPWI212'], 3)
        self.assertEqual(u(fire, 0x14), 1000)
        self.assertEqual((self.override/'bd2000.wed').read_bytes(), source_wed)
        self.assertEqual(original['BDKEGX.CRE'], tree(self.override)['BDKEGX.CRE'])
        result = self.run_public('--force-uninstall-list', '256')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(tree(self.override), original)

    def test_old_255_stays_installed_and_unchanged_when_256_is_appended(self):
        self.success(self.run_public('--force-install-list', '255'))
        before = tree(self.override)
        old_barrel = (self.override/'bdkegx.cre').read_bytes()
        self.assertEqual(struct.unpack_from('<HH', old_barrel, 0x24), (120, 120))
        self.success(self.run_public('--force-install-list', '256'))
        log = (self.game/'weidu.log').read_text()
        self.assertIn('#255', log)
        self.assertIn('#256', log)
        self.assertEqual((self.override/'bdkegx.cre').read_bytes(), old_barrel)
        result = self.run_public('--force-uninstall-list', '256')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(tree(self.override), before)
        self.assertIn('#255', (self.game/'weidu.log').read_text())

    def test_owned_texture_collision_is_overwritten_by_public_install(self):
        (self.override/'b2000n90.pvrz').write_bytes(b'FOREIGN NIGHT TEXTURE PAGE')
        self.success(self.run_public('--force-install-list', '256'))
        # The tracked source: setUp lowercases the disposable copy on Linux.
        self.assertEqual((self.override/'b2000n90.pvrz').read_bytes(),
                         (ROOT/'chriz-sod-remix/art/bridge/CSR256N.PVRZ').read_bytes())
        self.assertTrue((self.override/'csr26fmi.cre').exists())

    def test_challenge_recreates_missing_owned_mage_and_ai(self):
        self.success(self.run_public('--force-install-list', '256'))
        (self.override/'csr26cmi.cre').unlink()
        (self.override/'csr26cmx.bcs').unlink()
        self.success(self.run_public('--force-install-list', '257'))
        mage = (self.override/'csr26cmi.cre').read_bytes()
        self.assertEqual(mage[0x234], 14)
        self.assertEqual(mage[0x248:0x250], b'CSR26CMX')
        self.assertIn('CSR256_SEQUENCE', '\n'.join(self.script_blocks('csr26cmx')))

    def test_challenge_sequencers_yield_when_bridge_seq_off_global_is_set(self):
        self.success(self.run_public('--force-install-list', '256'))
        self.success(self.run_public('--force-install-list', '257'))
        pos_off = re.compile(r'(?m)^[ \t]*GLOBAL\("CBR_CHM_BRIDGE_SEQ_OFF","GLOBAL",1\)$')
        neg_off = re.compile(r'(?m)^[ \t]*!GLOBAL\("CBR_CHM_BRIDGE_SEQ_OFF","GLOBAL",1\)$')
        for role in ('f', 'c'):
            blocks = self.script_blocks(f'csr26{role}mx')
            mark_blocks = [b for b in blocks if 'SETGLOBAL("CSR256_SEQUENCE","LOCALS",3)' in b.upper()]
            fire_blocks = [b for b in blocks if 'GLOBAL("CSR256_SEQUENCE","LOCALS",3)' in b.upper() and 'REALLYFORCESPELLRES(' in b.upper()]
            legacy_fire_blocks = [b for b in blocks if 'GLOBAL("CSR256_SEQUENCE","LOCALS",1)' in b.upper() and 'REALLYFORCESPELLRES(' in b.upper()]
            escrow_blocks = [b for b in blocks if 'INCREMENTGLOBAL("CSR256_ESC' in b.upper()]
            self.assertEqual(1, len(mark_blocks), role)
            self.assertEqual(6, len(fire_blocks), role)
            self.assertEqual(6, len(legacy_fire_blocks), role)
            self.assertEqual(6 if role == 'f' else 12, len(escrow_blocks), role)
            # Live escrow removes all 3 slots at reservation and sets escrow counters for ordinary-eligible slots.
            mu = mark_blocks[0].upper()
            self.assertEqual(3, mu.count('HAVESPELLRES('), role)
            self.assertEqual(3, mu.count('REMOVESPELLRES('), role)
            self.assertIn('SETGLOBAL("CSR256_ESC2","LOCALS",1)', mu, role)
            self.assertEqual(role == 'c', 'SETGLOBAL("CSR256_ESC1","LOCALS",1)' in mu, role)
            self.assertNotIn('CONTINUE()', mu, role)
            self.assertIsNotNone(neg_off.search(mu), role)
            self.assertIsNone(pos_off.search(mu), role)
            # Legacy v0.6.19 already-paid state 1 fires without requiring or removing slots.
            for lb in legacy_fire_blocks:
                lu = lb.upper()
                self.assertIsNotNone(neg_off.search(lu), role)
                self.assertIsNone(pos_off.search(lu), role)
                self.assertEqual(0, lu.count('HAVESPELLRES('), role)
                self.assertEqual(0, lu.count('REMOVESPELLRES('), role)
            # State-3 firing already paid at reservation; it zeroes escrow locals without removing again.
            for fb in fire_blocks:
                fu = fb.upper()
                self.assertIsNotNone(neg_off.search(fu), role)
                self.assertIsNone(pos_off.search(fu), role)
                self.assertEqual(0, fu.count('HAVESPELLRES('), role)
                self.assertEqual(0, fu.count('REMOVESPELLRES('), role)
                self.assertIn('SETGLOBAL("CSR256_ESC2","LOCALS",0)', fu, role)
                self.assertEqual(role == 'c', 'SETGLOBAL("CSR256_ESC1","LOCALS",0)' in fu, role)
            # Escrowed fallback sibling blocks allow positive CBR_CHM_BRIDGE_SEQ_OFF=1, !DifficultyGT(HARD), or state 2.
            for eb in escrow_blocks:
                eu = eb.upper()
                self.assertIsNotNone(pos_off.search(eu), role)
                self.assertIsNone(neg_off.search(eu), role)
                self.assertIn('!DIFFICULTYGT(HARD)', eu, role)
                self.assertIn('GLOBAL("CSR256_SEQUENCE","LOCALS",2)', eu, role)
                self.assertIn('SETGLOBAL("CSR256_SEQUENCE","LOCALS",2)', eu, role)
                self.assertIn('SPELLNODECRES(', eu, role)
                self.assertNotIn('REALLYFORCESPELLRES(', eu, role)
                self.assertNotIn('CSR256_USED', eu, role)
                self.assertNotIn('CSR256_SPARE_FA', eu, role)
                self.assertNotIn('CSR256_SPARE_SL', eu, role)

    def test_257_is_independent_of_incoming_cre_counts_when_spell_ids_alias_changes(self):
        # S P3 #3: compare two independently prepared pre-257 game directories so
        # WeiDU cannot restore an earlier backup. Dir B unprepares 1 SPWI303 before
        # 257 is ever installed.
        self.success(self.run_public('--force-install-list', '256'))
        self.assertEqual(2, book((self.override/'csr26fmi.cre').read_bytes())['SPWI303'])
        ids_a = self.override/'spell.ids'
        ids_a.write_text(ids_a.read_text().replace('2302 WIZARD_REMOVE_MAGIC',
                                                   '2303 WIZARD_REMOVE_MAGIC'))
        self.success(self.run_public('--force-install-list', '257'))
        self.assertEqual(2, book((self.override/'csr26fmi.cre').read_bytes())['SPWI303'])
        script_a = (self.override/'csr26fmx.bcs').read_bytes()

        other = PublicBridgeInstallerTests()
        other.setUp()
        self.addCleanup(other.doCleanups)
        other.success(other.run_public('--force-install-list', '256'))
        ids_b = other.override/'spell.ids'
        ids_b.write_text(ids_b.read_text().replace('2302 WIZARD_REMOVE_MAGIC',
                                                   '2303 WIZARD_REMOVE_MAGIC'))
        cre_path = other.override/'csr26fmi.cre'
        cre = bytearray(cre_path.read_bytes())
        _mio, _mic, mem_off, mem_cnt = struct.unpack_from('<IIII', cre, 0x2a8)
        for i in range(mem_cnt):
            entry = mem_off + i * 12
            if cre[entry:entry+8].split(b'\0', 1)[0].upper() == b'SPWI303':
                struct.pack_into('<H', cre, entry + 8, 0)
                break
        cre_path.write_bytes(cre)
        def ready_count(raw: bytes, target: bytes) -> int:
            _mio, _mic, moff, mcnt = struct.unpack_from('<IIII', raw, 0x2a8)
            return sum(
                1 for idx in range(mcnt)
                if raw[moff + idx * 12:moff + idx * 12 + 8].split(b'\0', 1)[0].upper() == target
                and (struct.unpack_from('<H', raw, moff + idx * 12 + 8)[0] & 1) != 0
            )

        self.assertEqual(1, ready_count(cre_path.read_bytes(), b'SPWI303'))
        other.success(other.run_public('--force-install-list', '257'))
        self.assertEqual(script_a, (other.override/'csr26fmx.bcs').read_bytes())
        self.assertEqual(1, ready_count(cre_path.read_bytes(), b'SPWI303'))

        blocks = self.script_blocks('csr26fmx')
        stage0 = [b for b in blocks if 'SETGLOBAL("CSR256_SEQUENCE","LOCALS",4)' in b.upper()]
        cancel = [b for b in blocks if 'SETGLOBAL("CSR256_SEQUENCE","LOCALS",2)' in b.upper() and 'GLOBAL("CSR256_SEQUENCE","LOCALS",4)' in b.upper()]
        reserve = [b for b in blocks if 'SETGLOBAL("CSR256_SEQUENCE","LOCALS",3)' in b.upper()]
        fire = [b for b in blocks if 'GLOBAL("CSR256_SEQUENCE","LOCALS",3)' in b.upper() and 'REALLYFORCESPELLRES(' in b.upper()]
        self.assertEqual(1, len(stage0))
        self.assertEqual(1, len(cancel))
        self.assertEqual(1, len(reserve))
        self.assertEqual(6, len(fire))
        self.assertIn('SETGLOBAL("CSR256_EDUP","LOCALS",1)', reserve[0].upper())
        # Simulate disabling from start, spending 1 of 2 copies, then re-enabling:
        # staged probe checks multiplicity (0 -> 4 -> 2), leaves SPWI710 intact,
        # and delivers the remaining 1 copy via escrowed SpellNoDecRES without double-firing.
        from test_comp256_ai import Decisions
        script = (self.game/'csr26fmx.baf').read_text()
        m = Decisions(script, role='fire')
        m.difficulty = 5
        m.book.update(SPWI710=1, SPWI303=2)
        m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
        self.assertEqual([('SPWI303', 'PLAYER1')], m.casts())
        self.assertEqual(1, m.book['SPWI303'])
        m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
        m.time = 7
        m.step()
        self.assertEqual(4, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(0, m.book['SPWI303'])
        self.assertEqual(1, m.book['SPWI710'])
        m.step()
        self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, m.book['SPWI710'])
        actions = m.step()
        self.assertEqual([('SpellNoDecRES', 'SPWI303', 'PLAYER1')],
                         [a for a in actions if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
        self.assertEqual(1, m.book['SPWI710'])
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_EDUP')])

    def test_257_keeps_sequencer_ai_active_when_existing_cre_has_unprepared_or_missing_copy(self):
        # We Overwrite: unprepared or missing entries on an incoming owned CRE must
        # never alter or disable the decided challenge AI.
        for case in ('unprepared_sequencer', 'unprepared_aliased_payload', 'deleted_sequencer_and_payload'):
            with self.subTest(case=case):
                self.setUp()
                self.success(self.run_public('--force-install-list', '256'))
                cre_path = self.override/'csr26fmi.cre'
                cre = bytearray(cre_path.read_bytes())
                mem_info_off, mem_info_cnt, mem_off, mem_cnt = struct.unpack_from('<IIII', cre, 0x2a8)
                if case == 'unprepared_sequencer':
                    for i in range(mem_cnt):
                        entry = mem_off + i * 12
                        if cre[entry:entry+8].split(b'\0', 1)[0].upper() == b'SPWI710':
                            struct.pack_into('<H', cre, entry + 8, 0)
                            break
                    cre_path.write_bytes(cre)
                elif case == 'unprepared_aliased_payload':
                    for i in range(mem_cnt):
                        entry = mem_off + i * 12
                        if cre[entry:entry+8].split(b'\0', 1)[0].upper() == b'SPWI303':
                            struct.pack_into('<H', cre, entry + 8, 0)
                            break
                    cre_path.write_bytes(cre)
                    ids = self.override/'spell.ids'
                    ids.write_text(ids.read_text().replace('2302 WIZARD_REMOVE_MAGIC',
                                                          '2303 WIZARD_REMOVE_MAGIC'))
                else:
                    # Remove SPWI710 and one SPWI303 memorized record entirely and update info slices.
                    entries = [
                        (i, bytes(cre[mem_off + i * 12:mem_off + (i + 1) * 12]))
                        for i in range(mem_cnt)
                    ]
                    dropped = set()
                    dropped_303 = False
                    for i, raw in entries:
                        name = raw[:8].split(b'\0', 1)[0].upper()
                        if name == b'SPWI710':
                            dropped.add(i)
                        elif name == b'SPWI303' and not dropped_303:
                            dropped.add(i)
                            dropped_303 = True
                    self.assertEqual(2, len(dropped))
                    kept = [raw for i, raw in entries if i not in dropped]
                    index_map = {}
                    new_i = 0
                    for i in range(mem_cnt):
                        if i not in dropped:
                            index_map[i] = new_i
                            new_i += 1
                    for info_i in range(mem_info_cnt):
                        info = mem_info_off + info_i * 16
                        idx, num = struct.unpack_from('<II', cre, info + 8)
                        surviving = [index_map[i] for i in range(idx, idx + num) if i in index_map]
                        struct.pack_into('<II', cre, info + 8, surviving[0] if surviving else 0, len(surviving))
                    cre[mem_off:mem_off + mem_cnt * 12] = b''.join(kept)
                    struct.pack_into('<I', cre, 0x2b4, len(kept))
                    for ptr in (0x2a0, 0x2a8, 0x2b8, 0x2bc, 0x2c4):
                        off = struct.unpack_from('<I', cre, ptr)[0]
                        if off > mem_off:
                            struct.pack_into('<I', cre, ptr, off - len(dropped) * 12)
                    cre_path.write_bytes(cre)
                    ids = self.override/'spell.ids'
                    ids.write_text(ids.read_text().replace('2302 WIZARD_REMOVE_MAGIC',
                                                          '2303 WIZARD_REMOVE_MAGIC'))
                self.success(self.run_public('--force-install-list', '257'))
                blocks = self.script_blocks('csr26fmx')
                mark = [b for b in blocks if 'SETGLOBAL("CSR256_SEQUENCE","LOCALS",3)' in b.upper()]
                fire = [b for b in blocks if 'GLOBAL("CSR256_SEQUENCE","LOCALS",3)' in b.upper() and 'REALLYFORCESPELLRES(' in b.upper()]
                self.assertEqual(1, len(mark))
                self.assertEqual(6, len(fire))
                self.assertNotIn('FALSE()', mark[0].upper())
                for fb in fire:
                    self.assertNotIn('FALSE()', fb.upper())
                # Exercise the actual ready counts directly before testing restored copies.
                from test_comp256_ai import Decisions, at
                script = (self.game/'csr26fmx.baf').read_text()
                if case == 'unprepared_sequencer':
                    m_actual = Decisions(script, role='fire')
                    m_actual.difficulty = 5
                    m_actual.actors['PLAYER1'].position = at(25)
                    m_actual.book.update(SPWI710=0, SPWI302=1, SPWI303=2)
                    m_actual.step()
                    self.assertEqual(0, m_actual.variables.get(('LOCALS', 'CSR256_SEQUENCE'), 0))
                    m = Decisions(script, role='fire')
                    m.difficulty = 5
                    m.actors['PLAYER1'].position = at(25)
                    m.book.update(SPWI710=1, SPWI302=1, SPWI303=1)
                    m.step()
                    self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    fired = m.step()
                    self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                                     [a[1:] for a in fired if a[0] == 'ReallyForceSpellRES'])
                    self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                else:
                    if case == 'deleted_sequencer_and_payload':
                        # Actual zero-ready deleted-slot configuration (SPWI710=0, SPWI303=1):
                        # never reserves or fires sequencer; ordinary Flame Arrow still casts cleanly.
                        m_zero = Decisions(script, role='fire')
                        m_zero.difficulty = 5
                        m_zero.actors['PLAYER1'].position = at(25)
                        m_zero.book.update(SPWI710=0, SPWI303=1)
                        z = m_zero.step()
                        self.assertEqual(0, m_zero.variables.get(('LOCALS', 'CSR256_SEQUENCE'), 0))
                        self.assertEqual([('SpellRES', 'SPWI303', 'PLAYER1')],
                                         [a for a in z if a[0] in ('SpellRES', 'ReallyForceSpellRES')])
                        self.assertEqual(0, m_zero.book['SPWI303'])
                    # With SPWI710=1 and only 1 ready SPWI303, staged probe falls back cleanly
                    # without spending SPWI710 and delivers the escrowed SPWI303.
                    m_actual = Decisions(script, role='fire')
                    m_actual.difficulty = 5
                    m_actual.actors['PLAYER1'].position = at(25)
                    m_actual.book.update(SPWI710=1, SPWI303=1)
                    m_actual.step()
                    self.assertEqual(4, m_actual.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    self.assertEqual(0, m_actual.book['SPWI303'])
                    self.assertEqual(1, m_actual.book['SPWI710'])
                    m_actual.step()
                    self.assertEqual(2, m_actual.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    fb = m_actual.step()
                    self.assertEqual([('SpellNoDecRES', 'SPWI303', 'PLAYER1')],
                                     [a for a in fb if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
                    self.assertEqual(1, m_actual.book['SPWI710'])
                    self.assertEqual(0, m_actual.variables[('LOCALS', 'CSR256_EDUP')])
                    # Once both copies are ready, the full aliased sequencer fires cleanly.
                    m = Decisions(script, role='fire')
                    m.difficulty = 5
                    m.actors['PLAYER1'].position = at(25)
                    m.book.update(SPWI710=1, SPWI303=2)
                    m.step()
                    self.assertEqual(4, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    m.step()
                    self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    fired = m.step()
                    self.assertEqual([('SPWI303', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                                     [a[1:] for a in fired if a[0] == 'ReallyForceSpellRES'])
                    self.assertEqual(0, m.book['SPWI710'])
                    self.assertEqual(0, m.book['SPWI303'])
                    self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    self.assertEqual(0, m.variables[('LOCALS', 'CSR256_EDUP')])

    def test_257_breach_aliased_to_remove_magic_does_not_steal_reserved_copy(self):
        self.success(self.run_public('--force-install-list', '256'))
        self.assertEqual(1, book((self.override/'csr26fmi.cre').read_bytes())['SPWI513'])
        ids = self.override/'spell.ids'
        ids.write_text(ids.read_text().replace('2302 WIZARD_REMOVE_MAGIC',
                                              '2513 WIZARD_REMOVE_MAGIC'))
        self.success(self.run_public('--force-install-list', '257'))
        self.script_blocks('csr26fmx')
        from test_comp256_ai import Decisions, STATS, at
        script = (self.game/'csr26fmx.baf').read_text()
        m = Decisions(script, role='fire')
        m.difficulty = 5
        m.book.update(SPWI710=1, SPWI513=1, SPWI303=1)
        # Position outside fallback AoE friendly-fire radius (16+4=20) yet inside range 30.
        m.actors['PLAYER1'].position = at(25)
        m.actors['PLAYER1'].stats[STATS['STONESKINS']] = 4
        # Pass 1: escrows state 3; Breach cannot steal sole SPWI513.
        pass1 = m.step()
        self.assertEqual([], [a for a in pass1 if a[0] in ('ReallyForceSpellRES', 'SpellRES')])
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC1')])
        self.assertEqual(0, m.book['SPWI513'])
        # Pass 2: sequencer fires (SPWI513, SPWI303) cleanly.
        pass2 = m.step()
        self.assertEqual([('SPWI513', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in pass2 if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual([], [a for a in pass2 if a[0] == 'SpellRES'])
        self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC1')])
        # Once disabled from start, Breach casts normally against a protected target.
        m2 = Decisions(script, role='fire')
        m2.difficulty = 5
        m2.book.update(SPWI710=1, SPWI513=1, SPWI303=1)
        m2.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
        m2.actors['PLAYER1'].position = at(25)
        m2.actors['PLAYER1'].stats[STATS['STONESKINS']] = 4
        self.assertEqual([('SPWI513', 'PLAYER1')], m2.casts())
        self.assertEqual(0, m2.book['SPWI513'])

    def test_257_defense_renewal_aliased_to_remove_magic_does_not_steal_reserved_copy(self):
        self.success(self.run_public('--force-install-list', '256'))
        self.assertEqual(2, book((self.override/'csr26fmi.cre').read_bytes())['SPWI408'])
        ids = self.override/'spell.ids'
        ids.write_text(ids.read_text().replace('2302 WIZARD_REMOVE_MAGIC',
                                              '2408 WIZARD_REMOVE_MAGIC'))
        self.success(self.run_public('--force-install-list', '257'))
        self.script_blocks('csr26fmx')
        from test_comp256_ai import Decisions, at
        script = (self.game/'csr26fmx.baf').read_text()
        m = Decisions(script, role='fire', prepared=False)
        m.difficulty = 5
        m.book.update(SPWI710=1, SPWI408=2, SPWI212=1, SPWI114=1, SPWI418=1, SPWI319=1, SPWI303=1)
        m.actors['PLAYER1'].position = at(4)
        # Pass 1: live escrow reserves 1 SPWI408 (leaving 1 live spare, no Continue()).
        p1 = m.step()
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_PREP')])
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC1')])
        self.assertEqual(1, m.book['SPWI408'])
        self.assertEqual([], [a for a in p1 if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
        # Pass 2: opening prep sets CSR256_PREP=1 and CSR256_PSPLIT=1.
        m.step()
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PREP')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PSPLIT')])
        # Pass 3: PP1 spends the 1 live spare SPWI408, leaving escrowed copy intact.
        m.step()
        self.assertEqual(0, m.book['SPWI408'])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC1')])
        # Drop Stoneskin so defense renewal wants SPWI408; target moves to at(25) and sequencer fires.
        m.me.stats.clear()
        m.actors['PLAYER1'].position = at(25)
        p4 = m.step()
        self.assertEqual([('SPWI408', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in p4 if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual([], [a for a in p4 if a[0] in ('SpellRES', 'SpellNoDecRES')])
        self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC1')])
        # S P2 #11 regression: legacy v0.6.19 save loaded at PREP=1, SEQUENCE=1, PSPLIT=0
        # with 6 active Stoneskins and 1 spare SPWI408 must skip CSR256_PP1, preserve
        # the spare, and release the legacy sequencer immediately.
        from test_comp256_ai import STATS
        m_leg = Decisions(script, role='fire', prepared=True)
        m_leg.difficulty = 5
        m_leg.variables[('LOCALS', 'CSR256_SEQUENCE')] = 1
        m_leg.me.stats[STATS['STONESKINS']] = 6
        m_leg.book.update(SPWI408=1)
        m_leg.actors['PLAYER1'].position = at(25)
        leg_actions = m_leg.step()
        self.assertEqual([('SPWI408', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in leg_actions if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(1, m_leg.book['SPWI408'])
        self.assertEqual(2, m_leg.variables[('LOCALS', 'CSR256_SEQUENCE')])
        pp_blocks = [b for b in self.script_blocks('csr26fmx') if 'CSR256_PP1' in b.upper()]
        self.assertTrue(pp_blocks)
        for pb in pp_blocks:
            self.assertIn('GLOBAL("CSR256_PSPLIT","LOCALS",1)', pb.upper())
        # Control check: when disabled after opening prep already ran, defense renewal casts SPWI408 normally.
        m2 = Decisions(script, role='fire')
        m2.difficulty = 5
        m2.book.update(SPWI710=1, SPWI408=1, SPWI303=1)
        m2.variables[('LOCALS', 'CSR256_PSPLIT')] = 1
        m2.variables[('LOCALS', 'CSR256_PP1')] = 1
        m2.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
        m2.actors['PLAYER1'].position = at(4)
        self.assertEqual([('SPWI408', 'MYSELF')], m2.casts())
        self.assertEqual(0, m2.book['SPWI408'])

    def test_257_aliased_shield_and_fireshield_without_spare_copy_preserve_sequencer(self):
        from test_comp256_ai import Decisions, at
        for alias_fireshield in (False, True):
            with self.subTest(alias_fireshield=alias_fireshield):
                self.setUp()
                self.success(self.run_public('--force-install-list', '256'))
                self.assertEqual(1, book((self.override/'csr26fmi.cre').read_bytes())['SPWI114'])
                ids = self.override/'spell.ids'
                text = ids.read_text().replace('2302 WIZARD_REMOVE_MAGIC', '2114 WIZARD_REMOVE_MAGIC')
                if alias_fireshield:
                    text = text.replace('2418 WIZARD_FIRE_SHIELD_RED', '2114 WIZARD_FIRE_SHIELD_RED')
                ids.write_text(text)
                self.success(self.run_public('--force-install-list', '257'))
                self.script_blocks('csr26fmx')
                script = (self.game/'csr26fmx.baf').read_text()

                # Sequencers ON on Insane: live escrow reserves sole SPWI114 before opening prep.
                m = Decisions(script, role='fire', prepared=False)
                m.difficulty = 5
                m.book.update(SPWI710=1, SPWI408=2, SPWI212=3, SPWI114=1, SPWI319=1, SPWI303=1)
                if not alias_fireshield:
                    m.book['SPWI418'] = 1
                m.actors['PLAYER1'].position = at(25)
                m.step()
                self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC1')])
                self.assertEqual(0, m.book['SPWI114'])
                m.step()
                self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PREP')])
                self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PSPLIT')])
                p3 = m.step()
                self.assertEqual([('SPWI114', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                                 [a[1:] for a in p3 if a[0] == 'ReallyForceSpellRES'])
                self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC1')])

                # Sequencers OFF on Insane (and Hard with toggle off): SPWI114 is forced AT MOST ONCE.
                for difficulty, seq_off in ((5, 1), (4, 0)):
                    with self.subTest(difficulty=difficulty, seq_off=seq_off):
                        m2 = Decisions(script, role='fire', prepared=False)
                        m2.difficulty = difficulty
                        m2.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = seq_off
                        m2.book.update(SPWI710=1, SPWI408=2, SPWI212=3, SPWI114=1, SPWI319=1, SPWI303=1)
                        if not alias_fireshield:
                            m2.book['SPWI418'] = 1
                        m2.step()
                        m2.step()
                        m2.step()
                        forced_114 = [a for a in m2.actions if a[:2] == ('ReallyForceSpellRES', 'SPWI114')]
                        removed_114 = [a for a in m2.actions if a[:2] == ('RemoveSpellRES', 'SPWI114')]
                        self.assertEqual(1, len(forced_114))
                        self.assertEqual(1, len(removed_114))
                        self.assertEqual(0, m2.book['SPWI114'])

    def test_257_aliased_shield_and_fireshield_with_two_copies_keeps_one_for_sequencer(self):
        from test_comp256_ai import Decisions, at
        ids = self.override/'spell.ids'
        ids.write_text(ids.read_text().replace('2418 WIZARD_FIRE_SHIELD_RED', '2114 WIZARD_FIRE_SHIELD_RED'))
        self.success(self.run_public('--force-install-list', '256'))
        self.assertEqual(2, book((self.override/'csr26fmi.cre').read_bytes())['SPWI114'])
        ids.write_text(ids.read_text().replace('2302 WIZARD_REMOVE_MAGIC', '2114 WIZARD_REMOVE_MAGIC'))
        self.success(self.run_public('--force-install-list', '257'))
        self.script_blocks('csr26fmx')
        script = (self.game/'csr26fmx.baf').read_text()

        m = Decisions(script, role='fire', prepared=False)
        m.difficulty = 5
        m.book.update(SPWI710=1, SPWI408=2, SPWI212=3, SPWI114=2, SPWI319=1, SPWI303=1)
        m.actors['PLAYER1'].position = at(25)
        m.step()
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC1')])
        self.assertEqual(1, m.book['SPWI114'])
        m.step()
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PREP')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PSPLIT')])
        m.step()
        self.assertEqual(0, m.book['SPWI114'])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC1')])
        p4 = m.step()
        self.assertEqual([('SPWI114', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in p4 if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(0, m.book['SPWI114'])
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC1')])

        # When disabled, both copies of SPWI114 are cast sequentially (never more than 2).
        m2 = Decisions(script, role='fire', prepared=False)
        m2.difficulty = 5
        m2.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
        m2.book.update(SPWI710=1, SPWI408=2, SPWI212=3, SPWI114=2, SPWI319=1, SPWI303=1)
        m2.step()
        m2.step()
        m2.step()
        self.assertEqual(2, sum(1 for a in m2.actions if a[:2] == ('ReallyForceSpellRES', 'SPWI114')))
        self.assertEqual(2, sum(1 for a in m2.actions if a[:2] == ('RemoveSpellRES', 'SPWI114')))
        self.assertEqual(0, m2.book['SPWI114'])

    def test_257_aliased_shield_two_memorized_one_ready_preserves_sequencer(self):
        from test_comp256_ai import Decisions, at
        ids = self.override/'spell.ids'
        ids.write_text(ids.read_text().replace('2418 WIZARD_FIRE_SHIELD_RED', '2114 WIZARD_FIRE_SHIELD_RED'))
        self.success(self.run_public('--force-install-list', '256'))
        self.assertEqual(2, book((self.override/'csr26fmi.cre').read_bytes())['SPWI114'])
        # Clear the prepared bit on the second SPWI114 entry (2 memorized, 1 ready).
        cre_path = self.override/'csr26fmi.cre'
        cre = bytearray(cre_path.read_bytes())
        _mio, _mic, mem_off, mem_cnt = struct.unpack_from('<IIII', cre, 0x2a8)
        seen_114 = 0
        for i in range(mem_cnt):
            entry = mem_off + i * 12
            if cre[entry:entry+8].split(b'\0', 1)[0].upper() == b'SPWI114':
                seen_114 += 1
                if seen_114 == 2:
                    struct.pack_into('<H', cre, entry + 8, 0)
                    break
        self.assertEqual(2, seen_114)
        cre_path.write_bytes(cre)
        ids.write_text(ids.read_text().replace('2302 WIZARD_REMOVE_MAGIC', '2114 WIZARD_REMOVE_MAGIC'))
        self.success(self.run_public('--force-install-list', '257'))
        blocks = self.script_blocks('csr26fmx')
        prep_init = [b for b in blocks if 'GLOBAL("CSR256_PREP","LOCALS",0)' in b.upper() and 'CSR256_PFALL' not in b.upper()]
        self.assertEqual(1, len(prep_init))
        self.assertNotIn('SPWI114', prep_init[0].upper())
        script = (self.game/'csr26fmx.baf').read_text()

        # Challenge Mode ON: live escrow reserves sole ready SPWI114 before opening prep.
        m = Decisions(script, role='fire', prepared=False)
        m.difficulty = 5
        m.book.update(SPWI710=1, SPWI408=2, SPWI212=3, SPWI114=1, SPWI319=1, SPWI303=1)
        m.actors['PLAYER1'].position = at(25)
        m.step()
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC1')])
        self.assertEqual(0, m.book['SPWI114'])
        m.step()
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PREP')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PSPLIT')])
        p3 = m.step()
        self.assertEqual([('SPWI114', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in p3 if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC1')])

        # Challenge Mode OFF: sole ready SPWI114 is forced exactly once.
        m2 = Decisions(script, role='fire', prepared=False)
        m2.difficulty = 5
        m2.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
        m2.book.update(SPWI710=1, SPWI408=2, SPWI212=3, SPWI114=1, SPWI319=1, SPWI303=1)
        m2.step()
        m2.step()
        m2.step()
        self.assertEqual(1, sum(1 for a in m2.actions if a[:2] == ('ReallyForceSpellRES', 'SPWI114')))
        self.assertEqual(1, sum(1 for a in m2.actions if a[:2] == ('RemoveSpellRES', 'SPWI114')))
        self.assertEqual(0, m2.book['SPWI114'])

    def test_257_unprepared_opening_protfire_keeps_combat_ai_and_sequencer_active(self):
        from test_comp256_ai import Decisions, at
        self.success(self.run_public('--force-install-list', '256'))
        cre_path = self.override/'csr26fmi.cre'
        cre = bytearray(cre_path.read_bytes())
        _mio, _mic, mem_off, mem_cnt = struct.unpack_from('<IIII', cre, 0x2a8)
        cleared = 0
        for i in range(mem_cnt):
            entry = mem_off + i * 12
            if cre[entry:entry+8].split(b'\0', 1)[0].upper() == b'SPWI319':
                struct.pack_into('<H', cre, entry + 8, 0)
                cleared += 1
        self.assertEqual(1, cleared)
        cre_path.write_bytes(cre)
        self.success(self.run_public('--force-install-list', '257'))
        self.script_blocks('csr26fmx')
        script = (self.game/'csr26fmx.baf').read_text()
        m = Decisions(script, role='fire', prepared=False)
        m.difficulty = 5
        m.actors['PLAYER1'].position = at(25)
        m.book.update(SPWI408=2, SPWI212=3, SPWI114=1, SPWI418=1, SPWI710=1, SPWI302=1, SPWI303=2)
        for _ in range(6):
            m.step()
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PREP')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PSPLIT')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PFALL')])
        self.assertEqual(1, m.book['SPWI408'])
        self.assertEqual(2, m.book['SPWI212'])
        self.assertEqual(0, m.book['SPWI114'])
        self.assertEqual(0, m.book['SPWI418'])
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        fired = m.step()
        self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in fired if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])


if __name__ == '__main__':
    unittest.main()
