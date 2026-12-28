"""Real WeiDU compilation and decisions from the resulting encounter scripts.

All writes go to disposable synthetic games. The decision runner interprets the
compiled/decompiled BAF conditions; it is not a second hand-written AI policy.
It models availability, priorities and spending, not engine spell effects/pathing.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research/scripts'))
from test_comp291_installer import WEIDU, ROOT, MOD, write_fake_game, tree

SPELLS = {
    'stoneskin': ('WIZARD_STONE_SKIN', 2408, 4),
    'mirrorimage': ('WIZARD_MIRROR_IMAGE', 2212, 2),
    'shield': ('WIZARD_SHIELD', 2114, 1),
    'fireshield': ('WIZARD_FIRE_SHIELD_RED', 2418, 4),
    'protfire': ('WIZARD_PROTECTION_FROM_FIRE', 2319, 4),
    'spiritarmor': ('WIZARD_SPIRIT_ARMOR', 2414, 4),
    'minordeflect': ('WIZARD_MINOR_SPELL_DEFLECTION', 2318, 3),
    'haste': ('WIZARD_HASTE', 2305, 3),
    'fireball': ('WIZARD_FIREBALL', 2304, 3),
    'flamearrow': ('WIZARD_FLAME_ARROW', 2303, 3),
    'slow': ('WIZARD_SLOW', 2312, 3),
    'glitterdust': ('WIZARD_GLITTERDUST', 2224, 2),
    'grease': ('WIZARD_GREASE', 2101, 1),
    'breach': ('WIZARD_BREACH', 2513, 5),
    'malison': ('WIZARD_GREATER_MALISON', 2412, 4),
    'magicmissile': ('WIZARD_MAGIC_MISSILE', 2112, 1),
    'dispel': ('WIZARD_DISPEL_MAGIC', 2302, 3),
    'sequencer': ('WIZARD_SPELL_SEQUENCER', 2710, 7),
}

ACTION_IDS = '''IDS V1.0
0 NoAction()
22 MoveToObject(O:Target*)
63 SmallWait(I:Time*)
198 StartDialogueNoSet(O:Target*)
23 MoveToPoint(P:Point*)
30 SetGlobal(S:Name*,S:Area*,I:Value*)
31 SpellRES(S:RES*,O:Target*)
34 UseItem(S:Object*,O:Target*)
36 Continue()
86 SetInterrupt(I:State*Boolean)
109 IncrementGlobal(S:Name*,S:Area*,I:Value*)
115 SetGlobalTimer(S:Name*,S:Area*,I:Time*GTimes)
134 AttackReevaluate(O:Target*,I:ReevaluationPeriod*)
147 RemoveSpellRES(S:RES*)
181 ReallyForceSpellRES(S:RES*,O:Target*)
191 SpellNoDecRES(S:RES*,O:Target*)
245 SaveObjectLocation(S:Area*,S:Global*,O:Object*)
297 MoveToSavedLocation(S:Global*,S:Area*)
'''
TRIGGER_IDS = '''IDS V1.0
0x400B Allegiance(O:Object*,I:Allegience*EA)
0x400E General(O:Object*,I:General*GENERAL)
0x400D Exists(O:Object*)
0x400F Global(S:Name*,S:Area*,I:Value*)
0x4011 HPGT(O:Object*,I:HitPoints*)
0x4018 Range(O:Object*,I:Range*)
0x401C See(O:Object*)
0x402D HPPercentLT(O:Object*,I:HitPoints*)
0x4031 HaveSpellRES(S:Spell*)
0x4034 GlobalGT(S:Name*,S:Area*,I:Value*)
0x4035 GlobalLT(S:Name*,S:Area*,I:Value*)
0x4083 CombatCounter(I:Number*)
0x4043 IsValidForPartyDialogue(O:Object*)
0x4037 StateCheck(O:Object*,I:State*STATE)
0x4041 GlobalTimerNotExpired(S:Name*,S:Area*)
0x4045 CheckStatGT(O:Object*,I:Value*,I:StatNum*STATS)
0x4046 CheckStatLT(O:Object*,I:Value*,I:StatNum*STATS)
0x4061 HasItem(S:ResRef*,O:Object*)
0x407E AreaCheck(S:ResRef*)
0x4089 OR(I:OrCount*)
0x40CB InMyArea(O:Object*)
0x40D1 DifficultyGT(I:Amount*DIFFLEV)
0x40E0 NextTriggerObject(O:Object*)
0x40E2 CheckSpellState(O:Object*,I:State*SPLSTATE)
0x40E3 NearLocation(O:Object*,I:PointX*,I:PointY*,I:Range*)
'''
STATE = {'STATE_SILENCED': 0x1000, 'STATE_SLOWED': 0x10000,
         'STATE_BLIND': 0x40000, 'STATE_MIRRORIMAGE': 0x40000000}
STATS = {'RESISTFIRE': 14, 'RESISTMAGIC': 18, 'SPELLFAILUREMAGE': 51,
         'SANCTUARY': 63, 'STONESKINS': 88, 'WIZARD_SPELL_DEFLECTION': 116,
         'WIZARD_PROTECTION_FROM_MAGIC_WEAPONS': 128}


def spell_bytes(level: int, cast_range: int = 30, projectile: int = 0) -> bytes:
    data = bytearray(0x72 + 0x28)
    data[:8] = b'SPL V1  '
    struct.pack_into('<H', data, 0x1c, 1)
    struct.pack_into('<I', data, 0x34, level)
    struct.pack_into('<IHIHH', data, 0x64, 0x72, 1, len(data), 0, 0)
    data[0x72 + 0xc] = 4
    struct.pack_into('<HH', data, 0x72 + 0xe, cast_range, 1)
    struct.pack_into('<H', data, 0x72 + 0x26, projectile)
    return bytes(data)


def write_ai_fixture(game: Path, *, vanilla: bool = False) -> None:
    write_fake_game(game)
    (game / "weidu.log").write_text("")
    ids = {'action': ACTION_IDS, 'trigger': TRIGGER_IDS,
           'object': 'IDS V1.0\n1 Myself\n10 LastAttackerOf\n12 NearestEnemyOf\n' +
                     ''.join(f'{20+n} Player{n}\n' for n in range(1, 7)),
           'ea': 'IDS V1.0\n0 ANYONE\n2 PC\n255 ENEMY\n',
           'general': 'IDS V1.0\n0 ANYONE\n1 HUMANOID\n5 ELEMENTAL\n',
           'state': 'IDS V1.0\n' + ''.join(f'{v} {k}\n' for k, v in STATE.items()),
           'stats': 'IDS V1.0\n' + ''.join(f'{v} {k}\n' for k, v in STATS.items()),
           'difflev': 'IDS V1.0\n1 EASIEST\n2 EASY\n3 NORMAL\n4 HARD\n5 HARDEST\n',
           'projectl': 'IDS V1.0\n37 FIREBALL\n100 GREASE\n157 INAREAPA\n158 DISPELAO\n',
           'splstate': 'IDS V1.0\n71 GLITTERDUST\n',
           'gtimes': 'IDS V1.0\n6 ONE_ROUND\n', 'spell': 'IDS V1.0\n'}
    for short, (symbol, number, level) in SPELLS.items():
        if vanilla and short == 'stoneskin':
            number = 2415
        if vanilla and short == 'protfire':
            level = 3
        ids['spell'] += f'{number} {symbol}\n'
        (game / 'override' / f'spwi{number-2000}.spl').write_bytes(
            spell_bytes(level, 20 if short in ('grease', 'haste') else 30,
                        {'fireball': 38, 'grease': 101, 'haste': 158, 'dispel': 159}.get(short, 0)))
    ids['spell'] += '2302 WIZARD_REMOVE_MAGIC\n'
    for name, radius in [('fireball', 256), ('grease', 110), ('inareapa', 256), ('dispelao', 190)]:
        pro = bytearray(0x300)
        pro[:8] = b'PRO V1.0'
        struct.pack_into('<H', pro, 8, 3)
        struct.pack_into('<H', pro, 0x206, radius)
        if name == 'inareapa':
            struct.pack_into('<H', pro, 0x200, 0xc0)
        if name == 'dispelao':
            struct.pack_into('<H', pro, 0x200, 0x40)
        (game / 'override' / f'{name}.pro').write_bytes(pro)
    for name, contents in ids.items():
        (game / 'override' / f'{name}.ids').write_text(contents, encoding='ascii')
    shutil.copytree(MOD, game / 'chriz-sod-remix')
    (game / 'test.tp2').write_text('''BACKUP ~backup~ AUTHOR ~test~ BEGIN ~AI fixture~
INCLUDE ~chriz-sod-remix/lib/comp256_spells.tpa~
INCLUDE ~chriz-sod-remix/lib/comp256_ai.tpa~
LAM csr256_spells_preflight
OUTER_SET csr256_home_x=1500
OUTER_SET csr256_home_y=1950
OUTER_SET csr256_leash=18
// This decision fixture exercises the optional challenge's full spell policy.
// Public installer tests separately prove the default has no sequencer blocks.
LAF csr256_ai_install INT_VAR challenge=1 END
PRINT ~RESOLVED %csr256_stoneskin_res% %csr256_protfire_level%~
PRINT ~DISPEL %csr256_dispel_symbol% %csr256_dispel_res% FRIENDS %csr256_dispel_friends%~
''', encoding='ascii')


def run_weidu(game: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(WEIDU), *args, '--game', str(game),
                           '--use-lang', 'en_US', '--no-exit-pause'], cwd=game,
                          capture_output=True, text=True, encoding='utf-8',
                          errors='replace', timeout=60)


@unittest.skipUnless(WEIDU.is_file(), 'real WeiDU unavailable; set WEIDU_EXE')
class SpellAndCompilationTests(unittest.TestCase):
    def test_dispel_policy_selects_distinct_installed_symbols_with_or_without_sr(self):
        for sr in (False, True):
            with self.subTest(sr=sr), tempfile.TemporaryDirectory() as d:
                game = Path(d)
                write_ai_fixture(game)
                ids = game / 'override/spell.ids'
                ids.write_text(ids.read_text().replace('2302 WIZARD_REMOVE_MAGIC',
                                                      '2326 WIZARD_REMOVE_MAGIC'))
                # Deliberately divergent identities prove the branch, even when
                # real installs alias both names to the same resource.
                (game / 'override/spwi326.spl').write_bytes(spell_bytes(3, 30, 159))
                if sr:
                    (game / 'weidu.log').write_text('~SPELL_REV/SETUP-SPELL_REV.TP2~ #0 #0 // fixture marker\n')
                result = run_weidu(game, 'test.tp2', '--force-install-list', '0')
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                expected = 'WIZARD_DISPEL_MAGIC SPWI302' if sr else 'WIZARD_REMOVE_MAGIC SPWI326'
                self.assertIn(f'DISPEL {expected} FRIENDS 0', result.stdout)
                self.assertEqual(0, run_weidu(game, str(game/'override/csr26fma.bcs')).returncode)
                script = (game/'csr26fma.baf').read_text().upper()
                self.assertIn(f'REALLYFORCESPELLRES("{expected.split()[-1]}"', script)

    def test_innate_sequencer_header_and_ally_affecting_dispel_are_supported(self):
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            write_ai_fixture(game)
            seq = game / 'override/spwi710.spl'
            data = bytearray(seq.read_bytes())
            struct.pack_into('<H', data, 0x1c, 4)
            seq.write_bytes(data)
            pro = game / 'override/dispelao.pro'
            data = bytearray(pro.read_bytes())
            struct.pack_into('<I', data, 0x200, 0)
            pro.write_bytes(data)
            result = run_weidu(game, 'test.tp2', '--force-install-list', '0')
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn('FRIENDS 1', result.stdout)
            self.assertEqual(0, run_weidu(game, str(game/'override/csr26fma.bcs')).returncode)
            script = (game/'csr26fma.baf').read_text()
            reserve = [block for block in Decisions(script).blocks
                       if any('SETGLOBAL("CSR256_SEQUENCE","LOCALS",3)' in a.upper() for a in block[1])]
            release = [block for block in Decisions(script).blocks
                       if any('SETGLOBAL("CSR256_SEQUENCE","LOCALS",2)' in a.upper() for a in block[1])
                       and not any('INCREMENTGLOBAL("CSR256_ESC' in a.upper() for a in block[1])]
            firing_release = [b for b in release if any('GLOBAL("CSR256_SEQUENCE","LOCALS",3)' in c.upper() for c in b[0])]
            legacy_release = [b for b in release if any('GLOBAL("CSR256_SEQUENCE","LOCALS",1)' in c.upper() for c in b[0])]
            self.assertEqual(1, len(reserve))
            res_conds, res_acts = reserve[0]
            self.assertEqual(3, sum(1 for c in res_conds if c.strip().upper().startswith('HAVESPELLRES(')))
            self.assertEqual(3, sum(1 for a in res_acts if a.strip().upper().startswith('REMOVESPELLRES(')))
            self.assertTrue(any('SETGLOBAL("CSR256_ESC2","LOCALS",1)' in a.upper() for a in res_acts), res_acts)
            self.assertFalse(any('CONTINUE()' == a.strip().upper() for a in res_acts), res_acts)
            self.assertEqual(6, len(firing_release))
            self.assertEqual(6, len(legacy_release))
            for conditions, actions in firing_release:
                # Even the fire-immune elementals must be protected from a
                # friendly dispel, independently of Fireball's safety checks.
                self.assertTrue(any('CSR256F1' in c for c in conditions))
                self.assertTrue(any('CSR256F2' in c for c in conditions))
                self.assertEqual(0, sum(1 for c in conditions if 'HAVESPELLRES(' in c.upper()))
                self.assertEqual(0, sum(1 for a in actions if 'REMOVESPELLRES(' in a.upper()))
                self.assertTrue(any('SETGLOBAL("CSR256_ESC2","LOCALS",0)' in a.upper() for a in actions), actions)
            # Ordinary Flame Arrow blocks stay unguarded; escrowed siblings deliver
            # the removed copy via interruptible SpellNoDecRES without dispel_safety.
            payload_blocks = [block for block in Decisions(script).blocks
                              if any(a.strip().upper().startswith('SPELLRES("SPWI303"') for a in block[1])]
            escrow_blocks = [block for block in Decisions(script).blocks
                             if any('INCREMENTGLOBAL("CSR256_ESC2","LOCALS",-1)' in a.upper() for a in block[1])]
            self.assertEqual(6, len(payload_blocks))
            self.assertEqual(6, len(escrow_blocks))
            for conds, acts in payload_blocks:
                self.assertFalse(any('CBR_CHM_BRIDGE_SEQ_OFF' in c.upper() for c in conds), conds)
                self.assertFalse(any('CSR256_USED' in c.upper() for c in conds), conds)
            for conds, acts in escrow_blocks:
                self.assertTrue(any('!HAVESPELLRES("SPWI303")' in c.upper() for c in conds), conds)
                self.assertTrue(any('OR(3)' in c.upper() for c in conds), conds)
                self.assertTrue(any('GLOBALGT("CSR256_ESC2","LOCALS",0)' in c.upper() for c in conds), conds)
                self.assertFalse(any('CSR256F1' in c.upper() for c in conds), conds)
                self.assertTrue(any('SETGLOBAL("CSR256_SEQUENCE","LOCALS",2)' in a.upper() for a in acts), acts)
                self.assertTrue(any(a.strip().upper().startswith('SPELLNODECRES("SPWI303"') for a in acts), acts)
                self.assertFalse(any('REALLYFORCESPELLRES(' in a.upper() for a in acts), acts)
            self.assertNotIn('CSR256_SPARE_FA', script.upper())
            self.assertNotIn('CSR256_SPARE_SL', script.upper())
            self.assertNotIn('CSR256_USED', script.upper())
            # Sole live set with ally blocking dispel_safety: pass 1 escrows without
            # Continue() or spending SPWI303; pass 2 stays blocked in state 3 while
            # CSR256F1 remains inside dispel_safety; pass 3 releases once clear.
            m = Decisions(script, role='fire')
            m.difficulty = 5
            m.actors['PLAYER1'].position = at(25)
            m.book.update(SPWI710=1, SPWI302=1, SPWI303=1)
            m.actors['CSR256F1'] = Actor(position=at(25), general=5)
            p1 = m.step()
            self.assertEqual([], [a for a in p1 if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
            self.assertEqual(0, m.book['SPWI303'])
            p2 = m.step()
            self.assertEqual([], [a for a in p2 if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
            del m.actors['CSR256F1']
            p3 = m.step()
            self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                             [a[1:] for a in p3 if a[0] == 'ReallyForceSpellRES'])
            self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC2')])

    def test_duplicate_spell_ids_dispel_and_flamearrow_enforce_multiplicity(self):
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            write_ai_fixture(game)
            ids = game / 'override/spell.ids'
            ids.write_text(ids.read_text().replace('2302 WIZARD_REMOVE_MAGIC',
                                                  '2303 WIZARD_REMOVE_MAGIC'))
            result = run_weidu(game, 'test.tp2', '--force-install-list', '0')
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual(0, run_weidu(game, str(game / 'override/csr26fma.bcs')).returncode)
            script = (game / 'csr26fma.baf').read_text()
            self.assertNotIn('CSR256_SPARE_FA', script.upper())
            self.assertNotIn('CSR256_SPARE_SL', script.upper())
            self.assertNotIn('CSR256_USED', script.upper())
            # Live escrow staged probe for aliased payload pair: 0 -> 4 -> 3 (plus 4 -> 2 shortfall/cancel).
            blocks = Decisions(script).blocks
            stage0_blocks = [b for b in blocks if any('SETGLOBAL("CSR256_SEQUENCE","LOCALS",4)' in a.upper() for a in b[1])]
            cancel_blocks = [b for b in blocks if any('SETGLOBAL("CSR256_SEQUENCE","LOCALS",2)' in a.upper() for a in b[1]) and any('GLOBAL("CSR256_SEQUENCE","LOCALS",4)' in c.upper() for c in b[0])]
            reserve_blocks = [b for b in blocks if any('SETGLOBAL("CSR256_SEQUENCE","LOCALS",3)' in a.upper() for a in b[1])]
            fire_blocks = [b for b in blocks if any('SETGLOBAL("CSR256_SEQUENCE","LOCALS",2)' in a.upper() for a in b[1]) and any('GLOBAL("CSR256_SEQUENCE","LOCALS",3)' in c.upper() for c in b[0])]
            escrow_blocks = [b for b in blocks if any('INCREMENTGLOBAL("CSR256_EDUP","LOCALS",-1)' in a.upper() for a in b[1])]
            self.assertEqual(1, len(stage0_blocks))
            self.assertEqual(1, len(cancel_blocks))
            self.assertEqual(1, len(reserve_blocks))
            self.assertEqual(6, len(fire_blocks))
            self.assertEqual(6, len(escrow_blocks))
            self.assertEqual(1, sum(1 for a in stage0_blocks[0][1] if a.strip().upper() == 'REMOVESPELLRES("SPWI303")'))
            self.assertFalse(any('REMOVESPELLRES("SPWI710")' in a.upper() for a in stage0_blocks[0][1]))
            self.assertFalse(any('CONTINUE()' == a.strip().upper() for a in stage0_blocks[0][1]))
            self.assertTrue(any('SETGLOBAL("CSR256_EDUP","LOCALS",1)' in a.upper() for a in stage0_blocks[0][1]))
            self.assertTrue(any('OR(4)' in c.upper() for c in cancel_blocks[0][0]))
            self.assertFalse(any('CONTINUE()' == a.strip().upper() for a in cancel_blocks[0][1]))
            self.assertTrue(any('GLOBAL("CSR256_SEQUENCE","LOCALS",4)' in c.upper() for c in reserve_blocks[0][0]))
            self.assertEqual(1, sum(1 for a in reserve_blocks[0][1] if a.strip().upper() == 'REMOVESPELLRES("SPWI303")'))
            self.assertEqual(1, sum(1 for a in reserve_blocks[0][1] if a.strip().upper() == 'REMOVESPELLRES("SPWI710")'))
            self.assertTrue(any('SETGLOBAL("CSR256_EDUP","LOCALS",1)' in a.upper() for a in reserve_blocks[0][1]))
            self.assertFalse(any('CONTINUE()' == a.strip().upper() for a in reserve_blocks[0][1]))
            for conds, acts in fire_blocks:
                self.assertEqual(0, sum(1 for c in conds if 'HAVESPELLRES(' in c.upper()))
                self.assertEqual(0, sum(1 for a in acts if 'REMOVESPELLRES(' in a.upper()))
                self.assertTrue(any('SETGLOBAL("CSR256_EDUP","LOCALS",0)' in a.upper() for a in acts))
            for conds, acts in escrow_blocks:
                self.assertFalse(any('CSR256G1' in c.upper() for c in conds))
                self.assertTrue(any('GLOBALGT("CSR256_EDUP","LOCALS",0)' in c.upper() for c in conds))
                self.assertTrue(any(a.strip().upper().startswith('SPELLNODECRES("SPWI303"') for a in acts), acts)
            # If only 1 ready copy exists at runtime when reserve triggers, staged probe
            # leaves SPWI710 intact and delivers the escrowed SPWI303 via SpellNoDecRES.
            m0 = Decisions(script, role='fire')
            m0.difficulty = 5
            m0.actors['PLAYER1'].position = at(25)
            m0.book.update(SPWI710=1, SPWI303=1)
            m0.step()
            self.assertEqual(4, m0.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(0, m0.book['SPWI303'])
            self.assertEqual(1, m0.book['SPWI710'])
            self.assertEqual(1, m0.variables[('LOCALS', 'CSR256_EDUP')])
            m0.step()
            self.assertEqual(2, m0.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, m0.book['SPWI710'])
            fb = m0.step()
            self.assertEqual([('SpellNoDecRES', 'SPWI303', 'PLAYER1')],
                             [a for a in fb if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(1, m0.book['SPWI710'])
            self.assertEqual(0, m0.variables[('LOCALS', 'CSR256_EDUP')])
            # Disable sequencers from start -> spend 2 copies leaving 1 -> re-enable:
            # staged probe checks multiplicity (0 -> 4 -> 2), leaves SPWI710 intact,
            # and delivers the final SPWI303 via escrowed SpellNoDecRES without double-firing.
            m = Decisions(script, role='fire')
            m.difficulty = 5
            m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            m.book.update(SPWI710=1, SPWI303=3)
            self.assertEqual([('SPWI303', 'PLAYER1')], m.casts())
            m.time = 7
            self.assertEqual([('SPWI303', 'PLAYER1')], m.casts())
            self.assertEqual(1, m.book['SPWI303'])
            m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
            m.time = 14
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
            # Reserve 0 -> 4 -> 3 with 3 copies (book=1, EDUP=1; Dispel stays sequencer-only),
            # then disable: Fire spends 1 book Flame Arrow + 1 escrowed EDUP Flame Arrow (total 2).
            m2 = Decisions(script, role='fire')
            m2.difficulty = 5
            m2.book.update(SPWI710=1, SPWI303=3)
            m2.me.state = STATE['STATE_SILENCED']
            m2.step()
            self.assertEqual(4, m2.variables[('LOCALS', 'CSR256_SEQUENCE')])
            m2.step()
            self.assertEqual(3, m2.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, m2.book['SPWI303'])
            self.assertEqual(1, m2.variables[('LOCALS', 'CSR256_EDUP')])
            m2.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            m2.me.state = 0
            self.assertEqual([('SPWI303', 'PLAYER1')], m2.casts())
            self.assertEqual(3, m2.variables[('LOCALS', 'CSR256_SEQUENCE')])
            m2.time = 7
            esc_actions = m2.step()
            self.assertEqual([('SpellNoDecRES', 'SPWI303', 'PLAYER1')],
                             [a for a in esc_actions if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(2, m2.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(0, m2.variables[('LOCALS', 'CSR256_EDUP')])
            m2.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
            m2.time = 14
            actions2 = m2.step()
            self.assertEqual(2, m2.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual([], [a for a in actions2 if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            # S P2 #15 regression: reach state 4 with 2 ready SPWI303 + 1 SPWI710,
            # then disable sequencers with an ally inside dispel_safety -> cancel 4 -> 2
            # commits without Continue(), then ordinary Flame Arrow and escrowed copy cast.
            m3 = Decisions(script, role='fire')
            m3.difficulty = 5
            m3.book.update(SPWI710=1, SPWI303=2)
            m3.actors['CSR256G1'] = Actor(position=at(12))
            m3.step()
            self.assertEqual(4, m3.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, m3.book['SPWI303'])
            self.assertEqual(1, m3.variables[('LOCALS', 'CSR256_EDUP')])
            m3.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            cancel = m3.step()
            self.assertEqual([], [a for a in cancel if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(2, m3.variables[('LOCALS', 'CSR256_SEQUENCE')])
            immediate = m3.step()
            self.assertEqual([('SpellRES', 'SPWI303', 'PLAYER1')],
                             [a for a in immediate if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(0, m3.book['SPWI303'])
            m3.time = 7
            esc_after = m3.step()
            self.assertEqual([('SpellNoDecRES', 'SPWI303', 'PLAYER1')],
                             [a for a in esc_after if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(0, m3.variables[('LOCALS', 'CSR256_EDUP')])

    def test_aliased_haste_and_flamearrow_do_not_double_cast_or_steal_reserved_copy(self):
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            write_ai_fixture(game)
            ids = game / 'override/spell.ids'
            ids.write_text(ids.read_text().replace('2305 WIZARD_HASTE',
                                                  '2303 WIZARD_HASTE'))
            result = run_weidu(game, 'test.tp2', '--force-install-list', '0')
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual(0, run_weidu(game, str(game / 'override/csr26fma.bcs')).returncode)
            script = (game / 'csr26fma.baf').read_text()
            # Exact required copy (no spares): live escrow runs before Haste, so neither
            # Haste nor Flame Arrow may steal the reserved copy.
            m = Decisions(script, role='fire')
            m.difficulty = 5
            m.book.update(SPWI710=1, SPWI302=1, SPWI303=1)
            m.actors['CSR256F1'] = Actor(position=at(6))
            m.actors['CSR256F2'] = Actor(position=at(7))
            pass1 = m.step()
            self.assertEqual([], [a for a in pass1 if a[0] in ('ReallyForceSpellRES', 'SpellRES')])
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
            self.assertEqual(0, m.variables.get(('LOCALS', 'CSR256_HASTE'), 0))
            self.assertEqual(0, m.book['SPWI303'])
            pass2 = m.step()
            self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                             [a[1:] for a in pass2 if a[0] == 'ReallyForceSpellRES'])
            self.assertEqual([], [a for a in pass2 if a[0] == 'SpellRES'])
            self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC2')])
            self.assertEqual(0, m.book['SPWI303'])
            # S P2 #13 regression: re-enabling sequencers with 1 copy of aliased
            # Haste/Flame Arrow + eligible allies reserves 0 -> 3 with no Continue(),
            # so Haste never evaluates against the queued RemoveSpellRES in the same pass.
            m_re = Decisions(script, role='fire')
            m_re.difficulty = 5
            m_re.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            m_re.book.update(SPWI710=1, SPWI302=1, SPWI303=1)
            m_re.actors['CSR256F1'] = Actor(position=at(6))
            m_re.actors['CSR256F2'] = Actor(position=at(7))
            m_re.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
            re1 = m_re.step()
            self.assertEqual([], [a for a in re1 if a[0] in ('ReallyForceSpellRES', 'SpellRES', 'SpellNoDecRES')])
            self.assertEqual(3, m_re.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, m_re.variables[('LOCALS', 'CSR256_ESC2')])
            self.assertEqual(0, m_re.variables.get(('LOCALS', 'CSR256_HASTE'), 0))
            self.assertEqual(0, m_re.book['SPWI303'])
            re2 = m_re.step()
            self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                             [a[1:] for a in re2 if a[0] == 'ReallyForceSpellRES'])
            self.assertEqual(2, m_re.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(0, m_re.variables[('LOCALS', 'CSR256_ESC2')])
            # With 3 copies, pass 1 escrows 1 (no Continue()), pass 2 Haste spends 1
            # live spare, pass 3 fires sequencer, pass 4 spends final live spare.
            m2 = Decisions(script, role='fire')
            m2.difficulty = 5
            m2.book.update(SPWI710=1, SPWI302=1, SPWI303=3)
            m2.actors['CSR256F1'] = Actor(position=at(6))
            m2.actors['CSR256F2'] = Actor(position=at(7))
            s0 = m2.step()
            self.assertEqual([], [a for a in s0 if a[0] in ('ReallyForceSpellRES', 'SpellRES', 'SpellNoDecRES')])
            self.assertEqual(3, m2.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(2, m2.book['SPWI303'])
            s1 = m2.step()
            self.assertEqual([('ReallyForceSpellRES', 'SPWI303', 'CSR256F1')],
                             [a for a in s1 if a[0] in ('ReallyForceSpellRES', 'SpellRES', 'SpellNoDecRES')])
            self.assertEqual(1, m2.book['SPWI303'])
            self.assertEqual(1, m2.variables[('LOCALS', 'CSR256_HASTE')])
            s2 = m2.step()
            self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                             [a[1:] for a in s2 if a[0] == 'ReallyForceSpellRES'])
            self.assertEqual(2, m2.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, m2.book['SPWI303'])
            m2.time = 6
            s3 = m2.step()
            self.assertEqual([('SpellRES', 'SPWI303', 'PLAYER1')],
                             [a for a in s3 if a[0] in ('ReallyForceSpellRES', 'SpellRES', 'SpellNoDecRES')])
            self.assertEqual(0, m2.book['SPWI303'])

            # Verify regular challenge=0 opening prep actually compiles with challenge=0
            # and deduplicates aliased Shield/Fire Shield when only 1 copy exists.
            ids.write_text(ids.read_text().replace('2418 WIZARD_FIRE_SHIELD_RED',
                                                  '2114 WIZARD_FIRE_SHIELD_RED'))
            tp2 = game / 'test.tp2'
            tp2.write_text(tp2.read_text().replace('challenge=1', 'challenge=0'), encoding='ascii')
            result2 = run_weidu(game, 'test.tp2', '--force-install-list', '0')
            self.assertEqual(0, result2.returncode, result2.stdout + result2.stderr)
            self.assertEqual(0, run_weidu(game, str(game / 'override/csr26fma.bcs')).returncode)
            dup_script = (game / 'csr26fma.baf').read_text()
            self.assertNotIn('CSR256_SEQUENCE', dup_script.upper())
            dm = Decisions(dup_script, role='fire', prepared=False)
            dm.book.update(SPWI408=2, SPWI212=3, SPWI114=1, SPWI319=1)
            dm.step()
            dm.step()
            self.assertEqual(1, sum(1 for a in dm.actions if a[:2] == ('ReallyForceSpellRES', 'SPWI114')))
            self.assertEqual(1, sum(1 for a in dm.actions if a[:2] == ('RemoveSpellRES', 'SPWI114')))
            self.assertEqual(0, dm.book['SPWI114'])

    def test_triple_aliased_sequencer_resref_stages_without_overspend(self):
        with tempfile.TemporaryDirectory() as d:
            game = Path(d)
            write_ai_fixture(game)
            ids = game / 'override/spell.ids'
            text = ids.read_text()
            text = text.replace('2302 WIZARD_REMOVE_MAGIC', '2710 WIZARD_REMOVE_MAGIC')
            text = text.replace('2303 WIZARD_FLAME_ARROW', '2710 WIZARD_FLAME_ARROW')
            ids.write_text(text)
            result = run_weidu(game, 'test.tp2', '--force-install-list', '0')
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual(0, run_weidu(game, str(game / 'override/csr26fma.bcs')).returncode)
            script = (game / 'csr26fma.baf').read_text()
            for copies, expected_seq_states, expected_fires, expected_book, expected_ord_after in (
                (4, (4, 5, 3, 2), [('SPWI710', 'PLAYER1'), ('SPWI710', 'PLAYER1')], 1, [('SpellRES', 'SPWI710', 'PLAYER1')]),
                (3, (4, 5, 3, 2), [('SPWI710', 'PLAYER1'), ('SPWI710', 'PLAYER1')], 0, []),
                (2, (4, 5, 2), [], 0, [('SpellNoDecRES', 'SPWI710', 'PLAYER1')]),
                (1, (4, 2), [], 0, [('SpellNoDecRES', 'SPWI710', 'PLAYER1')]),
            ):
                with self.subTest(copies=copies):
                    m = Decisions(script, role='fire')
                    m.difficulty = 5
                    m.actors['PLAYER1'].position = at(25)
                    m.book.update(SPWI710=copies)
                    states = []
                    for _ in range(len(expected_seq_states)):
                        m.step()
                        states.append(m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    self.assertEqual(expected_seq_states, tuple(states))
                    self.assertEqual(expected_book, m.book['SPWI710'])
                    self.assertEqual(expected_fires, [a[1:] for a in m.actions if a[0] == 'ReallyForceSpellRES'])
                    m.time = 6
                    after = m.step()
                    self.assertEqual(expected_ord_after, [a for a in after if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
                    self.assertEqual(0, m.book['SPWI710'])
            # State-5 cancellation regressions while the 3rd copy remains ready (Fire SPWI710):
            for difficulty, seq_off in ((5, 1), (4, 0)):
                with self.subTest(role='fire_state5_cancel', difficulty=difficulty, seq_off=seq_off):
                    m = Decisions(script, role='fire')
                    m.difficulty = 5
                    m.actors['PLAYER1'].position = at(25)
                    m.book.update(SPWI710=3)
                    m.step()
                    self.assertEqual(4, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    m.step()
                    self.assertEqual(5, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    self.assertEqual(1, m.book['SPWI710'])
                    self.assertEqual(1, m.variables[('LOCALS', 'CSR256_EDUP')])
                    m.difficulty = difficulty
                    m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = seq_off
                    cancelled = m.step()
                    self.assertEqual([], [a for a in cancelled if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
                    self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                    self.assertEqual(1, m.book['SPWI710'])
                    self.assertEqual(1, m.variables[('LOCALS', 'CSR256_EDUP')])
                    ord_cast = m.step()
                    self.assertEqual([('SpellRES', 'SPWI710', 'PLAYER1')],
                                     [a for a in ord_cast if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
                    self.assertEqual(0, m.book['SPWI710'])
                    m.time = 6
                    esc_cast = m.step()
                    self.assertEqual([('SpellNoDecRES', 'SPWI710', 'PLAYER1')],
                                     [a for a in esc_cast if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
                    self.assertEqual(0, m.variables[('LOCALS', 'CSR256_EDUP')])
            # Same state-5 cancellation regressions for Control triple-aliased to SPWI412:
            with tempfile.TemporaryDirectory() as dc:
                cgame = Path(dc)
                write_ai_fixture(cgame)
                cids = cgame / 'override/spell.ids'
                ctext = cids.read_text()
                ctext = ctext.replace('2312 WIZARD_SLOW', '2412 WIZARD_SLOW')
                ctext = ctext.replace('2710 WIZARD_SPELL_SEQUENCER', '2412 WIZARD_SPELL_SEQUENCER')
                cids.write_text(ctext)
                cresult = run_weidu(cgame, 'test.tp2', '--force-install-list', '0')
                self.assertEqual(0, cresult.returncode, cresult.stdout + cresult.stderr)
                self.assertEqual(0, run_weidu(cgame, str(cgame / 'override/csr26cma.bcs')).returncode)
                cscript = (cgame / 'csr26cma.baf').read_text()
                for difficulty, seq_off in ((5, 1), (4, 0)):
                    with self.subTest(role='control_state5_cancel', difficulty=difficulty, seq_off=seq_off):
                        mc = Decisions(cscript, role='control')
                        mc.difficulty = 5
                        mc.actors['PLAYER1'].position = at(25)
                        mc.book.update(SPWI412=3)
                        mc.step()
                        self.assertEqual(4, mc.variables[('LOCALS', 'CSR256_SEQUENCE')])
                        mc.step()
                        self.assertEqual(5, mc.variables[('LOCALS', 'CSR256_SEQUENCE')])
                        self.assertEqual(1, mc.book['SPWI412'])
                        self.assertEqual(2, mc.variables[('LOCALS', 'CSR256_EDUP')])
                        mc.difficulty = difficulty
                        mc.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = seq_off
                        cancelled = mc.step()
                        self.assertEqual([], [a for a in cancelled if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
                        self.assertEqual(2, mc.variables[('LOCALS', 'CSR256_SEQUENCE')])
                        self.assertEqual(1, mc.book['SPWI412'])
                        self.assertEqual(2, mc.variables[('LOCALS', 'CSR256_EDUP')])
                        ord_cast = mc.step()
                        self.assertEqual([('SpellRES', 'SPWI412', 'PLAYER1')],
                                         [a for a in ord_cast if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
                        self.assertEqual(0, mc.book['SPWI412'])
                        self.assertEqual(1, mc.variables[('LOCALS', 'CSR256_MALISON')])
                        mc.time = 6
                        esc_cast = mc.step()
                        self.assertEqual([('SpellNoDecRES', 'SPWI412', 'PLAYER1')],
                                         [a for a in esc_cast if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
                        self.assertEqual(1, mc.variables[('LOCALS', 'CSR256_EDUP')])

    def test_installed_and_vanilla_spell_identities_compile_without_scs(self):
        for vanilla in (False, True):
            with self.subTest(vanilla=vanilla), tempfile.TemporaryDirectory() as d:
                game = Path(d)
                write_ai_fixture(game, vanilla=vanilla)
                original = tree(game / 'override')
                result = run_weidu(game, 'test.tp2', '--force-install-list', '0')
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                expected = 'SPWI415' if vanilla else 'SPWI408'
                self.assertIn(f'RESOLVED {expected} {3 if vanilla else 4}', result.stdout)
                for name in ('csr26fma', 'csr26cma', 'csr26mel'):
                    self.assertTrue((game / 'override' / f'{name}.bcs').is_file())
                current = tree(game / 'override')
                for path, digest in original.items():
                    self.assertEqual(digest, current[path], path)

    def test_changed_spell_metadata_and_owned_scripts_do_not_block_compilation(self):
        for fault in ('missing', 'level', 'effects', 'symbol', 'ability', 'projectile', 'collision'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as d:
                game = Path(d)
                write_ai_fixture(game)
                path = game / 'override/spwi408.spl'
                if fault == 'missing':
                    path.unlink()
                elif fault == 'collision':
                    (game / 'override/csr26fma.bcs').write_bytes(b'foreign sentinel')
                elif fault == 'projectile':
                    path = game / 'override/grease.pro'
                    data = bytearray(path.read_bytes())
                    struct.pack_into('<I', data, 0x2c, 0x8000)  # rectangular
                    path.write_bytes(data)
                elif fault == 'symbol':
                    path = game / 'override/spell.ids'
                    path.write_text(path.read_text().replace('WIZARD_STONE_SKIN', 'NO_STONESKIN'))
                else:
                    data = bytearray(path.read_bytes())
                    if fault == 'level':
                        struct.pack_into('<I', data, 0x34, 0)
                    elif fault == 'ability':
                        struct.pack_into('<H', data, 0x72 + 0x10, 14)
                    else:
                        struct.pack_into('<H', data, 0x72 + 0x1e, 1)
                    path.write_bytes(data)
                original = tree(game / 'override')
                result = run_weidu(game, 'test.tp2', '--force-install-list', '0')
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertNotIn('WARNING', (result.stdout + result.stderr).upper())
                current = tree(game / 'override')
                for name in ('csr26fma', 'csr26cma', 'csr26mel'):
                    self.assertTrue((game / 'override' / f'{name}.bcs').is_file())
                for name, digest in original.items():
                    if name.lower() != 'csr26fma.bcs':
                        self.assertEqual(digest, current[name], name)


def arguments(text: str) -> list[str]:
    """Split a BAF call without losing nested object selectors/overrides."""
    output, start, depth, quoted = [], 0, 0, False
    for i, char in enumerate(text):
        if char == '"':
            quoted = not quoted
        if not quoted:
            depth += (char == '(') - (char == ')')
            if char == ',' and depth == 0:
                output.append(text[start:i].strip())
                start = i + 1
    if text[start:].strip():
        output.append(text[start:].strip())
    return output


def call(text: str) -> tuple[str, list[str]]:
    match = re.fullmatch(r'(\w+)\((.*)\)', text.strip())
    if not match:
        raise AssertionError(f'Unsupported BAF call: {text}')
    return match[1], arguments(match[2])


def atom(text: str):
    text = text.strip()
    if text.startswith('"'):
        return text[1:-1].upper()
    constants = dict(STATE, **STATS, ENEMY=255, PC=2, HUMANOID=1,
                     NORMAL=3, HARD=4, TRUE=1, FALSE=0, ONE_ROUND=6, GLITTERDUST=71)
    if text in constants:
        return constants[text]
    try:
        return int(text, 0)
    except ValueError:
        return text.upper()


def at(x: float, y: float = 0) -> tuple[float, float]:
    return 1500 + 16*x, 1950 + 12*y


@dataclass
class Actor:
    position: tuple[float, float] = (1500, 1950)
    hp: int = 52
    hp_percent: int = 100
    ea: int = 255
    area: str = 'BD2000'
    visible: bool = True
    state: int = 0
    general: int = 1
    stats: Counter = field(default_factory=Counter)
    spell_states: set = field(default_factory=set)


class Decisions:
    """A bounded interpreter for the *decompiled production* script subset.

    Spell() consumption is modeled at cast start. Interrupted casts deliver no
    effects; exact engine interruption timing and moving targets need native QA.
    Unknown conditions/actions fail the test instead of silently succeeding.
    """
    def __init__(self, baf: str, role: str = 'fire', prepared: bool = True):
        source = re.sub(r'//[^\n]*', '', baf)
        self.blocks = [(c.strip().splitlines(), a.strip().splitlines())
                       for c, a in re.findall(
                           r'\bIF\s+(.*?)\bTHEN\s+RESPONSE\s+#100\s+(.*?)\bEND',
                           source, re.S)]
        self.actors = {'MYSELF': Actor(), 'PLAYER1': Actor(position=at(12), ea=2)}
        self.actors['CSR256FM' if role == 'fire' else 'CSR256CM'] = self.actors['MYSELF']
        self.variables = {('BD2000', 'CSR256_STAGE'): 2,
                          ('LOCALS', 'CSR256_PREP'): int(prepared)}
        self.timers = {}
        self.time = 0
        self.difficulty = 3
        self.book = Counter()
        self.items = Counter(POTN52=1)
        self.actions = []
        self.interrupted = False
        self.interruptible = True
        self.saved = {}

    @property
    def me(self):
        return self.actors['MYSELF']

    @staticmethod
    def distance(a: Actor, b: Actor) -> float:
        return math.hypot((a.position[0]-b.position[0])/16,
                          (a.position[1]-b.position[1])/12)

    def actor(self, name: str, context: Actor | None = None) -> Actor | None:
        if name.upper() == 'MYSELF':
            return context or self.me
        if name.startswith('NearestEnemyOf('):
            reference = self.actor(call(name)[1][0], context)
            enemies = [a for a in self.actors.values()
                       if a.hp > 0 and a.ea == 2 and a.area == reference.area]
            return min(enemies, key=lambda a: self.distance(reference, a), default=None)
        if name.startswith('LastAttackerOf('):
            return self.actors.get('LASTATTACKER')
        return self.actors.get(str(atom(name)).upper())

    def condition(self, text: str, context: Actor | None = None) -> bool:
        text = text.strip()
        if text.startswith('!'):
            return not self.condition(text[1:], context)
        fn, args = call(text)
        values = [atom(a) for a in args]
        actor = self.actor(args[0], context) if args else None
        source = context or self.me
        if fn == 'TriggerOverride':
            return actor is not None and self.condition(args[1], actor)
        if fn == 'Global':
            return self.variables.get((values[1], values[0]), 0) == values[2]
        if fn == 'GlobalLT':
            return self.variables.get((values[1], values[0]), 0) < values[2]
        if fn == 'GlobalGT':
            return self.variables.get((values[1], values[0]), 0) > values[2]
        if fn == 'GlobalTimerNotExpired':
            return self.timers.get((values[1], values[0]), 0) > self.time
        if fn == 'AreaCheck':
            return source.area == values[0]
        if fn == 'DifficultyGT':
            return self.difficulty > values[0]
        if fn == 'HaveSpellRES':
            return self.book[values[0]] > 0
        if fn == 'HasItem':
            return self.items[values[0]] > 0
        if fn == 'Exists':
            return actor is not None
        if actor is None:
            return False
        if fn == 'Allegiance':
            return actor.ea == values[1]
        if fn == 'General':
            return actor.general == values[1]
        if fn == 'HPGT':
            return actor.hp > values[1]
        if fn == 'HPPercentLT':
            return actor.hp_percent < values[1]
        if fn == 'See':
            return actor.visible and actor.hp > 0 and actor.area == source.area
        if fn == 'InMyArea':
            return actor.area == source.area
        if fn == 'Range':
            return actor.area == source.area and self.distance(source, actor) <= values[1]
        if fn == 'NearLocation':
            return self.distance(actor, Actor(position=(values[1], values[2]))) <= values[3]
        if fn == 'StateCheck':
            return bool(actor.state & values[1])
        if fn == 'CheckSpellState':
            return values[1] in actor.spell_states
        if fn in ('CheckStatGT', 'CheckStatLT'):
            stat = actor.stats[values[2]]
            return stat > values[1] if fn.endswith('GT') else stat < values[1]
        raise AssertionError(f'Unsupported condition: {text}')

    def conditions(self, lines: list[str]) -> bool:
        i = 0
        accepted = True
        while i < len(lines):
            fn, args = call(lines[i].strip().lstrip('!'))
            if fn == 'OR':
                count = int(args[0])
                accepted &= any(self.condition(s) for s in lines[i+1:i+1+count])
                i += count + 1
            else:
                accepted &= self.condition(lines[i])
                i += 1
        return accepted

    def effect(self, resource: str, target: Actor):
        # Minimal observable defense markers, independent of priority logic.
        if resource == 'SPWI408':
            target.stats[STATS['STONESKINS']] = 6
        if resource == 'SPWI212':
            target.state |= STATE['STATE_MIRRORIMAGE']
        if resource == 'SPWI318':
            target.stats[STATS['WIZARD_SPELL_DEFLECTION']] = 1
        if resource == 'SPWI312':
            target.state |= STATE['STATE_SLOWED']

    def act(self, text: str):
        fn, args = call(text.strip())
        values = [atom(a) for a in args]
        self.actions.append((fn, *values))
        pending_vars = getattr(self, '_pending_vars', None)
        if fn == 'SetGlobal':
            op = ('set', (values[1], values[0]), values[2])
            if pending_vars is None:
                self.variables[op[1]] = op[2]
            else:
                pending_vars.append(op)
        elif fn == 'IncrementGlobal':
            op = ('inc', (values[1], values[0]), values[2])
            if pending_vars is None:
                self.variables[op[1]] = self.variables.get(op[1], 0) + op[2]
            else:
                pending_vars.append(op)
        elif fn == 'SetGlobalTimer':
            self.timers[(values[1], values[0])] = self.time + values[2]
        elif fn == 'SetInterrupt':
            self.interruptible = bool(values[0])
        elif fn in ('RemoveSpellRES', 'SpellRES'):
            pending_book = getattr(self, '_pending_book', None)
            if pending_book is None:
                if self.book[values[0]] <= 0:
                    raise AssertionError(f'Spell spent without a copy: {text}')
                self.book[values[0]] -= 1
            else:
                pending_book.append((values[0], text))
            if fn == 'SpellRES' and not self.interrupted:
                self.effect(values[0], self.actor(args[1]))
        elif fn == 'SpellNoDecRES':
            if not self.interrupted:
                self.effect(values[0], self.actor(args[1]))
        elif fn == 'ReallyForceSpellRES':
            self.effect(values[0], self.actor(args[1]))
        elif fn == 'SaveObjectLocation':
            self.saved[(values[0], values[1])] = self.actor(args[2]).position
        elif fn == 'UseItem':
            self.items[values[0]] -= 1
        elif fn not in ('Continue', 'AttackReevaluate', 'MoveToPoint', 'MoveToSavedLocation', 'SmallWait'):
            raise AssertionError(f'Unsupported action: {text}')

    def step(self) -> list[tuple]:
        start = len(self.actions)
        pending_vars: list[tuple[str, tuple[str, str], int]] = []
        pending_book: list[tuple[str, str]] = []
        self._pending_vars = pending_vars
        self._pending_book = pending_book
        try:
            for conditions, actions in self.blocks:
                if self.conditions(conditions):
                    for action in actions:
                        self.act(action)
                    if not any(a.strip() == 'Continue()' for a in actions):
                        break
        finally:
            self._pending_vars = None
            self._pending_book = None
        for res, text in pending_book:
            if self.book[res] <= 0:
                raise AssertionError(f'Spell spent without a copy: {text}')
            self.book[res] -= 1
        for kind, key, value in pending_vars:
            if kind == 'set':
                self.variables[key] = value
            else:
                self.variables[key] = self.variables.get(key, 0) + value
        return self.actions[start:]

    def casts(self):
        return [action[1:] for action in self.step() if action[0] in ('SpellRES', 'SpellNoDecRES')]


@unittest.skipUnless(WEIDU.is_file(), 'real WeiDU unavailable; set WEIDU_EXE')
class CompiledDecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='csr256-decisions-')
        cls.addClassCleanup(cls.temp.cleanup)
        game = Path(cls.temp.name)
        write_ai_fixture(game)
        result = run_weidu(game, 'test.tp2', '--force-install-list', '0')
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        cls.baf = {}
        for name in ('csr26fma', 'csr26cma', 'csr26mel'):
            result = run_weidu(game, str(game / 'override' / f'{name}.bcs'), '--out', str(game))
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)
            cls.baf[name] = (game / f'{name}.baf').read_text()

    def fire(self, **kwargs):
        return Decisions(self.baf['csr26fma'], **kwargs)

    def control(self, **kwargs):
        return Decisions(self.baf['csr26cma'], role='control', **kwargs)

    def test_preparation_is_once_only_and_spends_exact_reserved_allocation(self):
        for role, make, extras in [('fire', self.fire, ('SPWI418', 'SPWI319')),
                                   ('control', self.control, ('SPWI414', 'SPWI318'))]:
            with self.subTest(role=role):
                model = make(prepared=False)
                model.variables[('BD2000', 'CSR256_STAGE')] = 1
                model.book.update(SPWI408=2, SPWI212=3, SPWI114=1)
                model.book.update(extras)
                if role == 'control':
                    model.book['SPWI318'] += 1
                model.step()
                self.assertEqual(1, model.book['SPWI408'])
                self.assertEqual(2, model.book['SPWI212'])
                self.assertEqual(0, model.book['SPWI114'])
                self.assertEqual(int(role == 'control'), model.book['SPWI318'])
                self.assertTrue(model.interruptible)
                self.assertEqual(model.me.position, model.saved[('LOCALS', 'CSR256_HOME')])
                self.assertEqual(5, sum(a[0] == 'RemoveSpellRES' for a in model.actions))
                self.assertEqual([], model.step())

    def test_missing_or_unprepared_opening_buff_does_not_lock_combat_ai(self):
        # Fire without SPWI319 reserves (no Continue()), sets PFALL/PSPLIT, casts 4 buffs, and fires.
        m = self.fire(prepared=False)
        m.difficulty = 5
        m.book.update(SPWI408=2, SPWI212=3, SPWI114=1, SPWI418=1, SPWI710=1, SPWI302=1, SPWI303=2)
        m.step()
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_PREP')])
        m.step()
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PREP')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PSPLIT')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_PFALL')])
        self.assertEqual(m.me.position, m.saved[('LOCALS', 'CSR256_HOME')])
        for _ in range(4):
            m.step()
        self.assertEqual(1, m.book['SPWI408'])
        self.assertEqual(2, m.book['SPWI212'])
        self.assertEqual(0, m.book['SPWI114'])
        self.assertEqual(0, m.book['SPWI418'])
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        fired = m.step()
        self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in fired if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])

        # Fire with all opening buffs missing still advances immediately to combat.
        m_none = self.fire(prepared=False)
        m_none.difficulty = 5
        m_none.book.update(SPWI710=1, SPWI302=1, SPWI303=2)
        m_none.step()
        self.assertEqual(3, m_none.variables[('LOCALS', 'CSR256_SEQUENCE')])
        m_none.step()
        self.assertEqual(1, m_none.variables[('LOCALS', 'CSR256_PREP')])
        self.assertEqual(1, m_none.variables[('LOCALS', 'CSR256_PSPLIT')])
        self.assertEqual(1, m_none.variables[('LOCALS', 'CSR256_PFALL')])
        fired_none = m_none.step()
        self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in fired_none if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(2, m_none.variables[('LOCALS', 'CSR256_SEQUENCE')])

        # Control without SPWI318 reserves, casts its 4 remaining buffs, and fires.
        mc = self.control(prepared=False)
        mc.difficulty = 5
        mc.book.update(SPWI408=2, SPWI212=3, SPWI114=1, SPWI414=1, SPWI710=1, SPWI412=1, SPWI312=3)
        for _ in range(6):
            mc.step()
        self.assertEqual(1, mc.variables[('LOCALS', 'CSR256_PREP')])
        self.assertEqual(1, mc.variables[('LOCALS', 'CSR256_PSPLIT')])
        self.assertEqual(3, mc.variables[('LOCALS', 'CSR256_SEQUENCE')])
        fired_c = mc.step()
        self.assertEqual([('SPWI412', 'PLAYER1'), ('SPWI312', 'PLAYER1')],
                         [a[1:] for a in fired_c if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(2, mc.variables[('LOCALS', 'CSR256_SEQUENCE')])

    def test_defense_beats_haste_both_recasts_share_timer_and_reserves_run_out(self):
        m = self.fire()
        m.book.update(SPWI408=1, SPWI212=2, SPWI305=1)
        m.actors['PLAYER1'].position = at(4)
        m.actors['CSR256G1'] = Actor(position=at(6))
        m.actors['CSR256G2'] = Actor(position=at(7))
        self.assertEqual([('SPWI408', 'MYSELF')], m.casts())
        m.time = 6
        m.me.stats[STATS['STONESKINS']] = 0
        self.assertNotIn(('SPWI212', 'MYSELF'), m.casts())
        # Haste may use the free cast interval at t=6; renewal stays on t=7.
        m.time = 13
        self.assertEqual([('SPWI212', 'MYSELF')], m.casts())
        m.time = 20
        self.assertNotIn(('SPWI212', 'MYSELF'), m.casts())  # intact images
        m.me.state = 0
        self.assertEqual([('SPWI212', 'MYSELF')], m.casts())
        m.time = 27
        m.me.state = 0
        self.assertEqual([], m.casts())
        self.assertEqual(0, m.book['SPWI408'])
        self.assertEqual(0, m.book['SPWI212'])

    def test_intact_skins_are_not_renewed_and_stage_is_required(self):
        m = self.fire()
        m.book.update(SPWI408=1, SPWI212=2)
        m.me.stats[STATS['STONESKINS']] = 5
        m.actors['PLAYER1'].position = at(4)
        self.assertEqual([], m.casts())
        m.me.stats.clear()
        for stage in (0, 1, 3):
            m.variables[('BD2000', 'CSR256_STAGE')] = stage
            self.assertEqual([], m.casts())
        self.assertEqual(1, m.book['SPWI408'])

    def test_ward_is_missing_only_finite_and_yields_to_melee_defense(self):
        m = self.control()
        m.book.update(SPWI408=1, SPWI318=1)
        m.actors['PLAYER1'].position = at(4)
        self.assertEqual([('SPWI408', 'MYSELF')], m.casts())
        m.time = 7
        self.assertEqual([('SPWI318', 'MYSELF')], m.casts())
        m.time = 14
        m.me.stats[STATS['WIZARD_SPELL_DEFLECTION']] = 0
        self.assertEqual([], m.casts())

    def test_haste_uses_two_owned_living_hostile_actors_and_late_candidates(self):
        m = self.fire()
        m.book['SPWI305'] = 2
        m.actors['CSR256G1'] = Actor(position=at(2), hp=0)
        m.actors['CSR256G2'] = Actor(position=at(2), ea=2)
        m.actors['CSR256E1'] = Actor(position=at(2), area='AR0602')
        m.actors['CSR256E2'] = Actor(position=at(100))
        m.actors['CSR256F1'] = Actor(position=at(7))
        m.actors['CSR256F2'] = Actor(position=at(8))
        actions = m.step()
        self.assertEqual([('ReallyForceSpellRES', 'SPWI305', 'CSR256F1')],
                         [a for a in actions if a[0] in ('ReallyForceSpellRES', 'SpellRES')])
        self.assertEqual(1, m.book['SPWI305'])
        m.time = 10
        later = m.step()
        self.assertEqual([], [a for a in later if a[0] in ('ReallyForceSpellRES', 'SpellRES')])
        self.assertEqual(1, m.book['SPWI305'])

    def test_previously_hasted_owned_group_is_not_cast_on_again(self):
        m = self.fire()
        m.book['SPWI305'] = 1
        m.variables[('LOCALS', 'CSR256_HASTE')] = 1
        m.actors['CSR256E1'] = Actor(position=at(6))
        m.actors['CSR256E2'] = Actor(position=at(7))
        # SR supplies no unique durable Haste marker; the fresh encounter group
        # is identified by its own successful/attempted cast contract instead.
        self.assertEqual([], m.casts())
        self.assertEqual(1, m.book['SPWI305'])

    def test_control_has_finite_magic_missile_fallback(self):
        m = self.control()
        m.book['SPWI112'] = 1
        self.assertEqual([('SPWI112', 'PLAYER1')], m.casts())
        m.time = 7
        self.assertEqual([], m.casts())

    def test_glitterdust_checks_installed_marker_and_does_not_repeat_same_pc(self):
        m = self.control()
        m.book['SPWI224'] = 2
        m.actors['PLAYER1'].spell_states.add(71)
        m.actors['PLAYER2'] = Actor(position=at(10), ea=2)
        self.assertEqual([('SPWI224', 'PLAYER2')], m.casts())
        m.time = 7
        self.assertEqual([], m.casts())
        self.assertEqual(1, m.book['SPWI224'])

    def test_haste_does_not_count_controller_random_army_or_single_owned_ally(self):
        m = self.fire()
        m.book['SPWI305'] = 1
        for name in ('CSR256CM', 'RANDOM_ARMY', 'BARREL_SPOT', 'CSR256E1'):
            m.actors[name] = Actor(position=at(4))
        self.assertEqual([], m.casts())
        self.assertEqual(1, m.book['SPWI305'])
        self.assertNotIn('STATE_HASTED', self.baf['csr26fma'])

    def test_interrupted_haste_spends_once_without_free_retry_or_double_remove(self):
        m = self.fire()
        m.book['SPWI305'] = 1
        m.actors['CSR256E1'] = Actor(position=at(6))
        m.actors['CSR256E2'] = Actor(position=at(7))
        m.interrupted = True
        self.assertIn(('ReallyForceSpellRES', 'SPWI305', 'CSR256E1'), m.step())
        m.time = 10
        self.assertEqual([], m.casts())
        self.assertEqual(0, m.book['SPWI305'])
        self.assertEqual(1, sum(a[:2] == ('RemoveSpellRES', 'SPWI305') for a in m.actions))

    def test_fireball_skips_unsafe_pc_then_selects_safe_pc_ignoring_fire_elemental(self):
        m = self.fire()
        m.book['SPWI304'] = 1
        m.actors['PLAYER1'].position = at(24)
        m.actors['CSR256G1'] = Actor(position=at(24))
        m.actors['PLAYER2'] = Actor(position=at(0, 26), ea=2)
        m.actors['CSR256F1'] = Actor(position=at(0, 26), general=5)
        self.assertEqual([('SPWI304', 'PLAYER2')], m.casts())
        for friend in ('CSR256FM', 'CSR256CM', 'CSR256G1', 'CSR256G2', 'CSR256E1', 'CSR256E2'):
            with self.subTest(friend=friend):
                m = self.fire()
                m.book.update(SPWI304=1, SPWI303=1)
                m.actors['PLAYER1'].position = at(24)
                m.actors[friend] = Actor(position=at(24))
                self.assertEqual([('SPWI303', 'PLAYER1')], m.casts())
                self.assertEqual(1, m.book['SPWI304'])

    def test_grease_must_be_outside_pursuit_region_and_clear_of_all_eight(self):
        m = self.control()
        m.book['SPWI101'] = 1
        m.me.position = at(12)
        m.actors['PLAYER1'].position = at(24)
        self.assertEqual([], m.casts())  # free of allies but inside expanded leash
        m.actors['PLAYER1'].position = at(29)
        m.actors['CSR256F1'] = Actor(position=at(28), general=5)
        self.assertEqual([], m.casts())  # fire immunity does not imply Grease immunity
        del m.actors['CSR256F1']
        self.assertEqual([('SPWI101', 'PLAYER1')], m.casts())

    def test_breach_checks_protection_and_does_not_mistake_natural_mr_for_buff(self):
        m = self.fire()
        m.book['SPWI513'] = 1
        m.actors['PLAYER1'].stats[STATS['RESISTMAGIC']] = 50
        self.assertEqual([], m.casts())
        m.actors['PLAYER2'] = Actor(position=at(10), ea=2)
        m.actors['PLAYER2'].stats[STATS['STONESKINS']] = 4
        self.assertEqual([('SPWI513', 'PLAYER2')], m.casts())

    def test_malison_difficulty_and_already_slowed_target_selection(self):
        for difficulty, expected in ((3, 'SPWI312'), (4, 'SPWI412'), (5, 'SPWI412')):
            with self.subTest(difficulty=difficulty):
                m = self.control()
                m.difficulty = difficulty
                m.book.update(SPWI412=1, SPWI312=3)
                self.assertEqual([(expected, 'PLAYER1')], m.casts())
        m = self.control()
        m.book['SPWI312'] = 3
        m.actors['PLAYER1'].state = STATE['STATE_SLOWED']
        m.actors['PLAYER2'] = Actor(position=at(15), ea=2)
        self.assertEqual([('SPWI312', 'PLAYER2')], m.casts())

    def test_silence_and_spell_failure_do_not_spend_magic_and_potion_is_once_only(self):
        m = self.fire()
        m.book['SPWI303'] = 2
        m.me.state = STATE['STATE_SILENCED']
        self.assertEqual([], m.casts())
        m.me.hp_percent = 20
        self.assertTrue(any(a[0] == 'UseItem' for a in m.step()))
        m.time = 10
        m.items['POTN52'] = 1
        self.assertFalse(any(a[0] == 'UseItem' for a in m.step()))
        m.me.state = 0
        m.me.stats[STATS['SPELLFAILUREMAGE']] = 100
        self.assertEqual([], m.casts())
        self.assertEqual(2, m.book['SPWI303'])

    def test_displaced_wizard_returns_before_spending_offensive_spells(self):
        m = self.fire()
        m.me.position = at(25)
        m.actors['PLAYER1'].position = at(27)
        m.book['SPWI112'] = 1
        self.assertEqual([('MoveToSavedLocation', 'CSR256_HOME', 'LOCALS')], m.step())
        self.assertEqual(1, m.book['SPWI112'])

    def test_melee_leash_and_guard_interception(self):
        m = Decisions(self.baf['csr26mel'])
        m.actors['PLAYER1'].position = at(30)
        self.assertEqual([], m.step())
        m.me.position = at(20)
        self.assertEqual('MoveToPoint', m.step()[0][0])
        m.me.position = at(0)
        m.actors['CSR256CM'] = Actor(position=at(8))
        m.actors['LASTATTACKER'] = Actor(position=at(9), ea=2)
        self.assertEqual('AttackReevaluate', m.step()[-1][0])

    def test_opening_haste_waits_for_enemy_sight_then_targets_central_elemental(self):
        m = self.fire()
        m.me.position = (1456, 1860)
        m.actors['PLAYER1'].visible = False
        m.book['SPWI305'] = 1
        for name, pos in {'CSR256G1': (1560,1990), 'CSR256G2': (1608,1920),
                          'CSR256E1': (1615,2035), 'CSR256E2': (1680,1965),
                          'CSR256F1': (1544,1944), 'CSR256F2': (1440,1990)}.items():
            m.actors[name] = Actor(position=pos)
        actions = m.step()
        self.assertFalse(any(a[0]=='ReallyForceSpellRES' for a in actions))
        self.assertEqual(1, m.book['SPWI305'])

        self.assertEqual(0, m.variables.get(('LOCALS','CSR256_HASTE'),0))
        m.actors['PLAYER1'].visible = True
        actions = m.step()
        self.assertIn(('ReallyForceSpellRES','SPWI305','CSR256F1'), actions)
        self.assertEqual(1, actions.count(('RemoveSpellRES','SPWI305')))
        self.assertTrue(m.interruptible)
        # Reload-style reconstruction preserves the saved one-shot local.
        loaded = self.fire()
        loaded.variables.update(m.variables)
        loaded.actors = m.actors
        loaded.book['SPWI305'] = 1
        self.assertFalse(any(a[0]=='ReallyForceSpellRES' for a in loaded.step()))

    def test_haste_targets_an_elemental_never_a_guard(self):
        m = self.fire()
        m.book['SPWI305'] = 1
        m.actors['CSR256G1'] = Actor(position=at(4))
        m.actors['CSR256G2'] = Actor(position=at(5))
        self.assertFalse(any(a[0]=='ReallyForceSpellRES' for a in m.step()))
        self.assertEqual(1, m.book['SPWI305'])
        m.actors['CSR256E1'] = Actor(position=at(4))
        self.assertIn(('ReallyForceSpellRES','SPWI305','CSR256E1'),m.step())

    def test_actual_sighting_alerts_blind_mage_without_revealing_target(self):
        guard = Decisions(self.baf['csr26mel'])
        self.assertIn(('SetGlobal','CSR256_ALERT','BD2000',1), guard.step())
        self.assertEqual(guard.actors['PLAYER1'].position,
                         guard.saved[('BD2000','CSR256_SEEN')])
        mage = self.fire()
        mage.variables.update({k:v for k,v in guard.variables.items() if k[0]=='BD2000'})
        mage.actors['PLAYER1'].visible = False
        mage.book['SPWI112'] = 1
        actions = mage.step()
        self.assertIn(('MoveToSavedLocation','CSR256_SEEN','BD2000'), actions)
        self.assertEqual(1, mage.book['SPWI112'])
        self.assertFalse(any(a[0] in ('SpellRES','ReallyForceSpellRES') for a in actions))

    def test_no_shared_alert_for_unseen_or_outside_encounter_target(self):
        for visible, pos in ((False,at(10)), (True,at(30))):
            m = Decisions(self.baf['csr26mel'])
            m.actors['PLAYER1'].visible = visible
            m.actors['PLAYER1'].position = pos
            self.assertEqual([], m.step())
            self.assertNotIn(('BD2000','CSR256_ALERT'), m.variables)

    def test_silenced_stunned_sleeping_or_miscasting_fire_mage_does_not_force_cast_haste(self):
        for label, state, failure in (
            ('sleeping', 0x1, 0),
            ('stunned', 0x8, 0),
            ('helpless', 0x20, 0),
            ('silenced', STATE['STATE_SILENCED'], 0),
            ('spell_failure', 0, 60),
        ):
            with self.subTest(case=label):
                m = self.fire()
                m.book['SPWI305'] = 1
                m.actors['CSR256F1'] = Actor(position=at(6))
                m.actors['CSR256F2'] = Actor(position=at(7))
                m.me.state = state
                m.me.stats[STATS['SPELLFAILUREMAGE']] = failure
                actions = m.step()
                self.assertFalse(any(a[0] in ('ReallyForceSpellRES', 'SpellRES') for a in actions), actions)
                self.assertEqual(1, m.book['SPWI305'])
                self.assertEqual(0, m.variables.get(('LOCALS', 'CSR256_HASTE'), 0))
                m.me.state = 0
                m.me.stats[STATS['SPELLFAILUREMAGE']] = 0
                actions = m.step()
                self.assertIn(('ReallyForceSpellRES', 'SPWI305', 'CSR256F1'), actions)
                self.assertEqual(0, m.book['SPWI305'])

    def test_insane_control_sequence_reserves_and_releases_exactly_once(self):
        m = self.control()
        m.difficulty = 5
        m.book.update(SPWI710=1, SPWI412=1, SPWI312=3)
        # Pass 1 escrows state 3 (no Continue(), removing SPWI710/SPWI412/SPWI312);
        # pass 2 fires the sequencer, leaving 2 live spare Slows in book.
        pass1 = m.step()
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC1')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
        self.assertEqual([('SPWI710',), ('SPWI412',), ('SPWI312',)],
                         [a[1:] for a in pass1 if a[0] == 'RemoveSpellRES'])
        self.assertEqual([], [a for a in pass1 if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
        actions = m.step()
        self.assertEqual([('SPWI412', 'PLAYER1'), ('SPWI312', 'PLAYER1')],
                         [a[1:] for a in actions if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual([], [a for a in actions if a[0] == 'RemoveSpellRES'])
        self.assertEqual(2, m.book['SPWI312'])
        self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC1')])
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC2')])
        self.assertIn(('SmallWait', 1), actions)
        self.assertTrue(m.interruptible)
        for t in (6, 13, 20):
            m.time = t
            self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in m.step()))

    def test_insane_fire_sequence_releases_in_mixed_melee_without_fireball(self):
        m = self.fire()
        m.difficulty = 5
        m.book.update(SPWI710=1, SPWI302=1, SPWI303=2, SPWI304=1)
        m.actors['PLAYER1'].position = at(24)
        m.actors['CSR256G1'] = Actor(position=at(24))
        # Pass 1 escrows state 3 (no Continue(), removing SPWI710/SPWI302/1 SPWI303);
        # pass 2 skips unsafe Fireball and fires the sequencer, leaving 1 live spare Flame Arrow.
        pass1 = m.step()
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
        self.assertEqual([], [a for a in pass1 if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
        actions = m.step()
        self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC2')])
        self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in actions if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(1, m.book['SPWI303'])
        self.assertEqual(1, m.book['SPWI304'])
        self.assertEqual(0, m.book['SPWI302'])
        m.time = 6
        spare = m.step()
        self.assertEqual([('SpellRES', 'SPWI303', 'PLAYER1')],
                         [a for a in spare if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
        self.assertEqual(0, m.book['SPWI303'])
        m.time = 13
        self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in m.step()))

    def test_sole_live_payload_survives_reservation_for_both_mages(self):
        # S P2 #16 regression: compiled from default factory knowledge, a mage with
        # only one live sequencer set must never spend its sole payload ordinarily.
        # Note: default dispelao.pro uses 0x40 enemy-safe flags, so CSR256G1 does not
        # block dispel_safety here; FRIENDS 1 blocking is tested separately in
        # test_innate_sequencer_header_and_ally_affecting_dispel_are_supported.
        fire = self.fire()
        fire.difficulty = 5
        fire.book.update(SPWI710=1, SPWI302=1, SPWI303=1)
        f1 = fire.step()
        self.assertEqual([], [a for a in f1 if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
        self.assertEqual(3, fire.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, fire.variables[('LOCALS', 'CSR256_ESC2')])
        self.assertEqual(0, fire.book['SPWI303'])
        f2 = fire.step()
        self.assertEqual([('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                         [a[1:] for a in f2 if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(2, fire.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(0, fire.variables[('LOCALS', 'CSR256_ESC2')])

        ctrl = self.control()
        ctrl.difficulty = 5
        ctrl.book.update(SPWI710=1, SPWI412=1, SPWI312=1)
        c1 = ctrl.step()
        self.assertEqual([], [a for a in c1 if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
        self.assertEqual(3, ctrl.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, ctrl.variables[('LOCALS', 'CSR256_ESC1')])
        self.assertEqual(1, ctrl.variables[('LOCALS', 'CSR256_ESC2')])
        self.assertEqual(0, ctrl.book['SPWI412'])
        self.assertEqual(0, ctrl.book['SPWI312'])
        c2 = ctrl.step()
        self.assertEqual([('SPWI412', 'PLAYER1'), ('SPWI312', 'PLAYER1')],
                         [a[1:] for a in c2 if a[0] == 'ReallyForceSpellRES'])
        self.assertEqual(2, ctrl.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(0, ctrl.variables[('LOCALS', 'CSR256_ESC1')])
        self.assertEqual(0, ctrl.variables[('LOCALS', 'CSR256_ESC2')])

    def test_interrupted_escrowed_slow_delivers_no_effect_and_spends_escrow(self):
        # S P2 #12 regression: escrowed ordinary combat fallback uses interruptible
        # SpellNoDecRES rather than uninterruptible ReallyForceSpellRES.
        for difficulty, seq_off in ((4, 0), (5, 1)):
            with self.subTest(difficulty=difficulty, seq_off=seq_off):
                m = self.control()
                m.difficulty = 5
                m.book.update(SPWI710=1, SPWI412=1, SPWI312=1)
                m.variables[('LOCALS', 'CSR256_MALISON')] = 1
                m.step()
                self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
                m.difficulty = difficulty
                m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = seq_off
                m.interrupted = True
                actions = m.step()
                self.assertEqual([('SpellNoDecRES', 'SPWI312', 'PLAYER1')],
                                 [a for a in actions if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
                self.assertEqual(0, m.actors['PLAYER1'].state & STATE['STATE_SLOWED'])
                self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC2')])
                self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                self.assertEqual(0, m.book['SPWI312'])

    def test_sequence_requires_insane_and_complete_payload(self):
        for difficulty, seq, malison, slow in ((4, 1, 1, 3), (5, 0, 1, 3), (5, 1, 0, 3), (5, 1, 1, 0)):
            m = self.control()
            m.difficulty = difficulty
            m.book.update(SPWI710=seq, SPWI412=malison, SPWI312=slow)
            actions = m.step()
            self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in actions))
            self.assertFalse(any(a[0] == 'RemoveSpellRES' for a in actions))
            self.assertEqual(seq, m.book['SPWI710'])

    def test_disabled_or_silenced_caster_keeps_stored_sequence_until_available(self):
        for state in (1, 8, 0x20, STATE['STATE_SILENCED']):
            m = self.control()
            m.difficulty = 5
            m.book.update(SPWI710=1, SPWI412=1, SPWI312=1)
            m.me.state = state
            self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in m.step()))
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            m.me.state = 0
            self.assertEqual(2, sum(a[0] == 'ReallyForceSpellRES' for a in m.step()))

    def test_loaded_spent_sequence_does_not_rearm(self):
        m = self.control()
        m.difficulty = 5
        m.variables[('LOCALS', 'CSR256_SEQUENCE')] = 2
        m.book.update(SPWI710=1, SPWI412=1, SPWI312=1)
        actions = m.step()
        self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in actions))
        self.assertEqual(1, m.book['SPWI710'])

    def test_legacy_v0619_state_1_fires_without_reconsuming_slots(self):
        for role, make, expected in (
            ('fire', self.fire, [('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')]),
            ('control', self.control, [('SPWI412', 'PLAYER1'), ('SPWI312', 'PLAYER1')]),
        ):
            with self.subTest(role=role):
                m = make()
                m.difficulty = 5
                m.variables[('LOCALS', 'CSR256_SEQUENCE')] = 1
                # v0.6.19 already removed all 3 reserved spell slots on entering state 1.
                actions = m.step()
                self.assertEqual(expected, [a[1:] for a in actions if a[0] == 'ReallyForceSpellRES'])
                self.assertEqual([], [a for a in actions if a[0] == 'RemoveSpellRES'])
                self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
                m.time = 7
                self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in m.step()))

    def test_control_uses_two_spare_slows_at_range_20_and_reserves_one(self):
        # Simulate Greater Malison range 15 vs Slow range 30 with target at distance 20.
        baf = re.sub(
            r'Range\(Player(\d+),30\)(?=\s*\n\s*!StateCheck\(Player\1,(?:0x00400010|4194320)\)\s*\n\s*!CheckStatGT\(Player\1,0,SANCTUARY\)\s*\n\s*CheckStatLT\(Player\1,100,RESISTMAGIC\)\s*\nTHEN\s*\n\s*RESPONSE #100\s*\n\s*SetGlobal\("CSR256_SEQUENCE","LOCALS",2\))',
            r'Range(Player\1,15)',
            self.baf['csr26cma'],
        )
        m = Decisions(baf, role='control')
        m.difficulty = 5
        m.book.update(SPWI710=1, SPWI412=1, SPWI312=3)
        m.actors['PLAYER1'].position = at(20)
        # Pass 1 reserves state 3 (no Continue()); pass 2 casts live spare Slow #1.
        self.assertEqual([], m.casts())
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
        self.assertEqual(2, m.book['SPWI312'])
        self.assertEqual([('SPWI312', 'PLAYER1')], m.casts())
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
        self.assertEqual(1, m.book['SPWI312'])
        # Clear Slow and advance cooldown: second ordinary Slow uses live spare #2.
        m.time = 7
        m.actors['PLAYER1'].state = 0
        self.assertEqual([('SPWI312', 'PLAYER1')], m.casts())
        self.assertEqual(0, m.book['SPWI312'])
        # Third Slow stays escrowed for the sequencer!
        m.time = 14
        m.actors['PLAYER1'].state = 0
        self.assertEqual([], m.casts())
        self.assertEqual(0, m.book['SPWI312'])
        self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
        self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])

    def test_reserve_disable_spend_reload_reenable_both_mages(self):
        with self.subTest(role='fire', exhaust=False):
            m = self.fire()
            m.difficulty = 5
            m.book.update(SPWI710=1, SPWI302=1, SPWI303=2)
            m.me.state = STATE['STATE_SILENCED']
            self.assertEqual([], m.casts())
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
            # Disable live, clear silence, cast 1 live spare Flame Arrow ordinarily.
            m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            m.me.state = 0
            self.assertEqual([('SPWI303', 'PLAYER1')], m.casts())
            self.assertEqual(0, m.book['SPWI303'])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            # Simulated reload carries variables, timers, clock, and spellbook (physical engine
            # save/reload timer persistence remains native QA). Re-enabling must wait for CSR256_CAST.
            reloaded = self.fire()
            reloaded.difficulty = 5
            reloaded.variables.update(m.variables)
            reloaded.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
            reloaded.timers.update(m.timers)
            reloaded.time = m.time
            reloaded.book.update(m.book)
            self.assertEqual(6, reloaded.timers[('LOCALS', 'CSR256_CAST')])
            wait_actions = reloaded.step()
            self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in wait_actions))
            self.assertEqual(3, reloaded.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(1, reloaded.variables[('LOCALS', 'CSR256_ESC2')])
            reloaded.time = reloaded.timers[('LOCALS', 'CSR256_CAST')]
            actions = reloaded.step()
            self.assertEqual(
                [('SPWI302', 'PLAYER1'), ('SPWI303', 'PLAYER1')],
                [a[1:] for a in actions if a[0] == 'ReallyForceSpellRES'],
            )
            self.assertEqual(2, reloaded.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(0, reloaded.variables[('LOCALS', 'CSR256_ESC2')])
        with self.subTest(role='fire', exhaust=True):
            m = self.fire()
            m.difficulty = 5
            m.book.update(SPWI710=1, SPWI302=1, SPWI303=2)
            m.me.state = STATE['STATE_SILENCED']
            m.step()
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            m.me.state = 0
            self.assertEqual([('SPWI303', 'PLAYER1')], m.casts())
            m.time = 7
            esc_fa = m.step()
            self.assertEqual([('SpellNoDecRES', 'SPWI303', 'PLAYER1')],
                             [a for a in esc_fa if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(0, m.book['SPWI303'])
            self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC2')])
            self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            reloaded = self.fire()
            reloaded.difficulty = 5
            reloaded.variables.update(m.variables)
            reloaded.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
            reloaded.timers.update(m.timers)
            reloaded.time = m.time
            reloaded.book.update(m.book)
            self.assertEqual(13, reloaded.timers[('LOCALS', 'CSR256_CAST')])
            actions = reloaded.step()
            self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in actions))
            self.assertEqual(2, reloaded.variables[('LOCALS', 'CSR256_SEQUENCE')])
        with self.subTest(role='control', natural_malison_reload_expires=True):
            m = self.control()
            m.difficulty = 5
            m.book.update(SPWI710=1, SPWI412=1, SPWI312=3)
            m.me.state = STATE['STATE_SILENCED']
            self.assertEqual([], m.casts())
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            # Disable live, clear silence, cast escrowed Malison, which cancels state 3 -> 2.
            m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            m.me.state = 0
            mal = m.step()
            self.assertEqual([('SpellNoDecRES', 'SPWI412', 'PLAYER1')],
                             [a for a in mal if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_MALISON')])
            self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC1')])
            self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            # State 2 and timer survive into simulated reload; re-enabling cannot fire sequencer.
            reloaded = self.control()
            reloaded.difficulty = 5
            reloaded.variables.update(m.variables)
            reloaded.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
            reloaded.timers.update(m.timers)
            reloaded.time = m.time
            reloaded.book.update(m.book)
            self.assertEqual(6, reloaded.timers[('LOCALS', 'CSR256_CAST')])
            reloaded.actors['PLAYER1'].state = 0
            reloaded.time = 7
            actions = reloaded.step()
            self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in actions))
            self.assertEqual([('SpellRES', 'SPWI312', 'PLAYER1')],
                             [a for a in actions if a[0] == 'SpellRES'])
            self.assertEqual(2, reloaded.variables[('LOCALS', 'CSR256_SEQUENCE')])
        with self.subTest(role='control', natural_malison_expires_before_reload=True):
            m = self.control()
            m.difficulty = 5
            m.book.update(SPWI710=1, SPWI412=1, SPWI312=3)
            m.me.state = STATE['STATE_SILENCED']
            self.assertEqual([], m.casts())
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            m.me.state = 0
            mal = m.step()
            self.assertEqual([('SpellNoDecRES', 'SPWI412', 'PLAYER1')],
                             [a for a in mal if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_MALISON')])
            self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            for idx in range(2):
                m.actors['PLAYER1'].state = 0
                m.time = (idx + 1) * 7
                self.assertEqual([('SPWI312', 'PLAYER1')], m.casts())
            self.assertEqual(0, m.book['SPWI312'])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
            reloaded = self.control()
            reloaded.difficulty = 5
            reloaded.variables.update(m.variables)
            reloaded.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
            reloaded.timers.update(m.timers)
            reloaded.time = m.time
            reloaded.book.update(m.book)
            self.assertEqual(20, reloaded.timers[('LOCALS', 'CSR256_CAST')])
            reloaded.actors['PLAYER1'].state = 0
            reloaded.time = 21
            actions = reloaded.step()
            # Remaining escrowed Slow still casts cleanly via SpellNoDecRES in state 2.
            self.assertEqual([('SpellNoDecRES', 'SPWI312', 'PLAYER1')],
                             [a for a in actions if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(0, reloaded.variables[('LOCALS', 'CSR256_ESC2')])
            self.assertEqual(2, reloaded.variables[('LOCALS', 'CSR256_SEQUENCE')])
        with self.subTest(role='control', exhaust=True):
            m = self.control()
            m.difficulty = 5
            m.book.update(SPWI710=1, SPWI412=1, SPWI312=3)
            m.me.state = STATE['STATE_SILENCED']
            m.step()
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            m.me.state = 0
            mal = m.step()
            self.assertEqual([('SpellNoDecRES', 'SPWI412', 'PLAYER1')],
                             [a for a in mal if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_MALISON')])
            for idx in range(2):
                m.actors['PLAYER1'].state = 0
                m.time = (idx + 1) * 7
                self.assertEqual([('SPWI312', 'PLAYER1')], m.casts())
            m.actors['PLAYER1'].state = 0
            m.time = 21
            slow3 = m.step()
            self.assertEqual([('SpellNoDecRES', 'SPWI312', 'PLAYER1')],
                             [a for a in slow3 if a[0] in ('SpellRES', 'SpellNoDecRES', 'ReallyForceSpellRES')])
            self.assertEqual(0, m.book['SPWI312'])
            self.assertEqual(0, m.variables[('LOCALS', 'CSR256_ESC2')])
            self.assertEqual(2, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            reloaded = self.control()
            reloaded.difficulty = 5
            reloaded.variables.update(m.variables)
            reloaded.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
            reloaded.timers.update(m.timers)
            reloaded.time = m.time
            reloaded.book.update(m.book)
            self.assertEqual(27, reloaded.timers[('LOCALS', 'CSR256_CAST')])
            actions = reloaded.step()
            self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in actions))
            self.assertEqual(2, reloaded.variables[('LOCALS', 'CSR256_SEQUENCE')])
        with self.subTest(role='control', spares_out_of_malison_range_fires=True):
            baf = re.sub(
                r'Range\(Player(\d+),30\)(?=\s*\n\s*!StateCheck\(Player\1,(?:0x00400010|4194320)\)\s*\n\s*!CheckStatGT\(Player\1,0,SANCTUARY\)\s*\n\s*CheckStatLT\(Player\1,100,RESISTMAGIC\)\s*\nTHEN\s*\n\s*RESPONSE #100\s*\n\s*SetGlobal\("CSR256_SEQUENCE","LOCALS",2\))',
                r'Range(Player\1,15)',
                self.baf['csr26cma'],
            )
            baf = re.sub(
                r'Range\(Player(\d+),30\)(?=\s*\n\s*!StateCheck\(Player\1,(?:0x00400010|4194320)\)\s*\n\s*!CheckStatGT\(Player\1,0,SANCTUARY\)\s*\n\s*CheckStatLT\(Player\1,100,RESISTMAGIC\)\s*\n\s*DifficultyGT\(NORMAL\)\s*\n\s*Global\("CSR256_MALISON","LOCALS",0\))',
                r'Range(Player\1,15)',
                baf,
            )
            m = Decisions(baf, role='control')
            m.difficulty = 5
            m.book.update(SPWI710=1, SPWI412=1, SPWI312=3)
            m.actors['PLAYER1'].position = at(20)
            m.me.state = STATE['STATE_SILENCED']
            m.step()
            self.assertEqual(3, m.variables[('LOCALS', 'CSR256_SEQUENCE')])
            m.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 1
            m.me.state = 0
            for idx in range(2):
                m.actors['PLAYER1'].state = 0
                m.time = idx * 7
                self.assertEqual([('SPWI312', 'PLAYER1')], m.casts())
            self.assertEqual(0, m.book['SPWI312'])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC1')])
            self.assertEqual(1, m.variables[('LOCALS', 'CSR256_ESC2')])
            reloaded = Decisions(baf, role='control')
            reloaded.difficulty = 5
            reloaded.variables.update(m.variables)
            reloaded.variables[('GLOBAL', 'CBR_CHM_BRIDGE_SEQ_OFF')] = 0
            reloaded.timers.update(m.timers)
            reloaded.time = m.time
            reloaded.book.update(m.book)
            reloaded.actors['PLAYER1'].position = at(12)
            reloaded.actors['PLAYER1'].state = 0
            self.assertEqual(13, reloaded.timers[('LOCALS', 'CSR256_CAST')])
            wait_actions = reloaded.step()
            self.assertFalse(any(a[0] == 'ReallyForceSpellRES' for a in wait_actions))
            self.assertEqual(3, reloaded.variables[('LOCALS', 'CSR256_SEQUENCE')])
            reloaded.time = reloaded.timers[('LOCALS', 'CSR256_CAST')]
            actions = reloaded.step()
            self.assertEqual(
                [('SPWI412', 'PLAYER1'), ('SPWI312', 'PLAYER1')],
                [a[1:] for a in actions if a[0] == 'ReallyForceSpellRES'],
            )
            self.assertEqual(2, reloaded.variables[('LOCALS', 'CSR256_SEQUENCE')])
            self.assertEqual(0, reloaded.variables[('LOCALS', 'CSR256_ESC1')])
            self.assertEqual(0, reloaded.variables[('LOCALS', 'CSR256_ESC2')])


if __name__ == '__main__':
    unittest.main()
