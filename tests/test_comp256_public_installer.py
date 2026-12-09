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
            sequence = [b for b in challenge if 'CSR256_SEQUENCE' in b]
            self.assertEqual(len(sequence), 7, 'one preparation plus six PC targets')
            self.assertFalse(any('CSR256_SEQUENCE' in b for b in standard))
            self.assertEqual(standard, [b for b in challenge if b not in sequence])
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


if __name__ == '__main__':
    unittest.main()
