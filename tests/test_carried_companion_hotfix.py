"""End-to-end tests for v0.6.18 carried-companion continuity and standalone hotfix ZIP."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import struct
import subprocess
import unittest
import zipfile

from test_comp285_installer import EffectiveResources, InstallerFixture, ROOT, WEIDU
from test_khalid_continuity_installer import dialog_states

SOURCE = os.environ.get("CSR198_SOURCE_GAME")
HOTFIX_ZIP = ROOT / "dist" / "CSR_COMPANION_HOTFIX-v0.6.18-fix3-windows.zip"

COPY_RESOURCES = (
    "bd0010.bcs bd0020.bcs bd0101.bcs bd0102.bcs bd0103.bcs bd0104.bcs bd0108.bcs "
    "bd0109.bcs bd0110.bcs bd0111.bcs bd1000.bcs bd2000.bcs bd2100.bcs bd3000.bcs "
    "bd7000.bcs bd7100.bcs bdbaldur.bcs bdparty.bcs bdcut24.bcs bdban037.bcs "
    "bdban103.bcs bdvoghil.bcs bdkhalid.bcs bdfritz.bcs bdcut04.bcs cutskip.bcs "
    "bdbarghe.dlg bdbf1.dlg bdbf2.dlg bdbfort.dlg bdjaheir.dlg bdjegg.dlg "
    "bdkhalid.dlg bdneera.dlg dynahj.dlg edwinj.dlg baelothj.dlg bdpfaug.dlg bdtroll2.dlg "
    "bdvoghil.dlg bdwynan.dlg bdsafana.dlg bdfritz.dlg bdrasaad.dlg bdsharte.dlg "
    "bddialog.2da worldmap.wmp "
    "bd0120.are bd0102.are bd0110.are bd0109.are bd0104.are bd1000.are bd2000.are "
    "yeslic5.cre branwe5.cre ajanti6.cre coran5.cre garric6.cre kagain6.cre "
    "alora6.cre xan6.cre kivan6.cre sharte6.cre tiax6.cre skie6.cre "
    "bdcoran.cre bdgarric.cre bdtiax.cre bdskie.cre bdbfort.cre "
    "faldor5.cre quayle6.cre eldoth5.cre xzar6.cre montar6.cre"
).split()

NEW_CAMP_POINTS = {
    "bd1000sr.bmp": (
        ("khalid", 630, 3450),
        ("jaheira", 690, 3450),
        ("dorn", 210, 3600),
        ("neera", 775, 3685),
        ("faldorn", 510, 3450),
        ("quayle", 570, 3450),
        ("eldoth", 750, 3450),
        ("xzar", 810, 3450),
        ("montaron", 870, 3450),
    ),
    "bd7100sr.bmp": (
        ("faldorn", 570, 3215),
        ("quayle", 630, 3215),
        ("eldoth", 690, 3215),
        ("xzar", 750, 3215),
        ("montaron", 810, 3215),
    ),
    "bd3000sr.bmp": (
        ("faldorn", 1105, 1510),
        ("quayle", 1105, 1565),
        ("eldoth", 1365, 1565),
        ("xzar", 1235, 1620),
        ("montaron", 1410, 1565),
    ),
}


def read_source_bmp(game: Path, filename: str) -> bytes:
    loose = game / "override" / filename
    if loose.is_file():
        return loose.read_bytes()
    stem = Path(filename).stem.upper().encode("ascii")
    key = (game / "chitin.key").read_bytes()
    bif_count, res_count, bif_table, res_table = struct.unpack_from("<4I", key, 8)
    for i in range(res_count):
        raw_name, res_type, locator = struct.unpack_from("<8sHI", key, res_table + i * 14)
        if res_type == 1 and raw_name.rstrip(b"\0").upper() == stem:
            bif_idx, ordinal = locator >> 20, locator & 0xFFFFF
            _, off, length, _ = struct.unpack_from("<IIHH", key, bif_table + bif_idx * 12)
            rel = key[off:off + length].rstrip(b"\0").decode("ascii").replace("\\", "/")
            with (game / rel).open("rb") as stream:
                _, _, tbl = struct.unpack_from("<3I", stream.read(20), 8)
                stream.seek(tbl + ordinal * 16)
                _, payload_off, payload_size, _, _ = struct.unpack("<3I2H", stream.read(16))
                stream.seek(payload_off)
                return stream.read(payload_size)
    raise FileNotFoundError(filename)


def sr_pixel(bmp: bytes, x: int, y: int) -> int:
    data_off = struct.unpack_from("<I", bmp, 0x0A)[0]
    width, height = struct.unpack_from("<ii", bmp, 0x12)
    bpp = struct.unpack_from("<H", bmp, 0x1C)[0]
    cx, cy = x // 16, y // 12
    row = (height - 1 - cy) if height > 0 else cy
    row_bytes = ((width * bpp + 31) // 32) * 4
    base = data_off + row * row_bytes
    if bpp == 4:
        byte = bmp[base + cx // 2]
        return (byte >> 4) if cx % 2 == 0 else (byte & 0x0F)
    if bpp == 8:
        return bmp[base + cx]
    raise AssertionError(f"Unsupported BMP bpp: {bpp}")


def seed_eet_game(fixture: InstallerFixture, source: Path) -> EffectiveResources:
    res = EffectiveResources(source)
    res.copy_ids(fixture.override)
    shutil.copyfile(source / "lang/en_us/dialog.tlk", fixture.game / "lang/en_us/dialog.tlk")
    (fixture.override / "eet.flag").write_text("disposable EET fixture", encoding="ascii")
    for name in COPY_RESOURCES:
        picked = None
        for comp in ("110", "115", "198", "210"):
            bak = source / f"weidu_external/backup/chriz-sod-remix/{comp}/{name}"
            if bak.is_file():
                picked = bak.read_bytes()
                break
        if picked is None:
            picked = res.read(name)
        (fixture.override / name).write_bytes(picked)
    for opt in ("khalij.dlg", "bdkhalij.dlg", "jaheiraj.dlg"):
        if not (fixture.override / opt).is_file():
            for comp in ("115", "110"):
                bak = source / f"weidu_external/backup/chriz-sod-remix/{comp}/{opt}"
                if bak.is_file():
                    (fixture.override / opt).write_bytes(bak.read_bytes())
                    break
            else:
                try:
                    (fixture.override / opt).write_bytes(res.read(opt))
                except FileNotFoundError:
                    pass
    return res


def assert_carried_invariants(test: unittest.TestCase, fixture: InstallerFixture, *, has_210: bool = True) -> None:
    site_expectations = {
        "bd0101.bcs": ("CSR_SOD_MET_SAFANA", "CSR_SOD_MET_DYNAHEIR", "CSR_SOD_MET_MINSC", "CSR_SOD_MET_VICONIA"),
        "bd0108.bcs": ("CSR_SOD_MET_MINSC", "CSR_SOD_MET_DYNAHEIR"),
        "bd0110.bcs": ("CSR_SOD_MET_SAFANA",),
        "bd0111.bcs": ("CSR_SOD_MET_RASAAD",),
        "bd1000.bcs": ("CSR_SOD_MET_EDWIN", "CSR_SOD_MET_BAELOTH"),
        "bd2000.bcs": ("CSR_SOD_MET_KHALID", "CSR_SOD_MET_DORN"),
        "bd2100.bcs": ("CSR_SOD_MET_NEERA",),
        "bd7000.bcs": ("CSR_SOD_MET_RASAAD",),
        "bd7100.bcs": ("CSR_SOD_MET_JAHEIRA",),
    }
    for script, markers in site_expectations.items():
        text = fixture.decompile(script)
        for marker in markers:
            test.assertIn(marker, text, f"{script} missing {marker}")
        if script != "bd0110.bcs":
            test.assertGreaterEqual(text.count("!InPartyAllowDead("), len(markers) * 2, script)
    test.assertIn('SetGlobal("BD_SPAWN_SAFANA","BD0110",2)', fixture.decompile("bd0110.bcs"))

    bdbaldur = fixture.decompile("bdbaldur.bcs")
    for key in (
        "MINSC", "DYNAHEIR", "SAFANA", "VICONIA", "RASAAD",
        "EDWIN", "BAELOTH", "DORN", "NEERA", "KHALID", "JAHEIRA",
    ):
        test.assertIn(f'"CSR_SOD_MET_{key}"', bdbaldur)
    test.assertNotIn('"bd_joined"', bdbaldur)
    for row_id in range(1, 18):
        test.assertIn(f'"CSR198_{row_id:02d}_PICK"', bdbaldur)
    for row_id in range(13, 18):
        test.assertFalse((fixture.override / f"c198{row_id:02d}.cre").exists())
        test.assertTrue((fixture.override / f"c198{row_id:02d}.bcs").is_file())
        test.assertTrue((fixture.override / f"c198{row_id:02d}.dlg").is_file())
    for dv in ("faldorn", "quayle", "eldoth", "xzar", "montaron"):
        test.assertNotIn(f'BeenInParty("{dv}")', bdbaldur)

    bdparty = fixture.decompile("bdparty.bcs")
    for name in ("dorn", "jaheira", "khalid", "neera"):
        test.assertIn(f'Name("{name}",Myself)', bdparty)
    test.assertGreaterEqual(bdparty.count('!Global("CBM_OldCamp","MYAREA",1)'), 4)
    test.assertGreaterEqual(bdparty.count('EscapeAreaMove("bd1000"'), 4)

    bd1000 = fixture.decompile("bd1000.bcs")
    test.assertIn('"CSR110_C1_DONE"', bd1000)
    for key in ("KHALID", "JAHEIRA", "DORN", "NEERA", "EDWIN", "BAELOTH", "RASAAD"):
        test.assertIn(f'"CSR110_C1_{key}"', bd1000)
    if has_210:
        test.assertIn('Global("CSR_SOD_MET_RASAAD","GLOBAL",1)', bd1000)

    bd7100 = fixture.decompile("bd7100.bcs")
    test.assertIn('"CSR110_C2_DONE"', bd7100)
    for key in ("KHALID", "JAHEIRA", "DORN", "NEERA"):
        test.assertIn(f'"CSR110_C2_{key}"', bd7100)

    bd2000 = fixture.decompile("bd2000.bcs")
    test.assertIn('!AreaCheck("BD2000")', bd2000)
    test.assertIn('GlobalLT("bd_npc_camp_chapter","GLOBAL",3)', bd2000)
    test.assertIn('Global("CSR_SOD_MET_KHALID","GLOBAL",1)', bd2000)
    test.assertIn('setglobal("bd_bridgefort_plot","global",7)', bd2000.lower())

    bdcut24 = fixture.decompile("bdcut24.bcs").lower()
    test.assertIn('globalgt("bd_bridgefort_plot","global",0)', bdcut24)
    test.assertIn('endcutscenemode()', bdcut24)

    rasaad = dialog_states((fixture.override / "bdrasaad.dlg").read_bytes())
    test.assertIn('global("csr_sod_met_rasaad","global",1)', rasaad[100].trigger)
    test.assertIn('global("csr_sod_met_rasaad","global",1)', rasaad[103].trigger)

    for script_id in range(1, 18):
        code = f"c198{script_id:02d}"
        bcs_text = fixture.decompile(f"{code}.bcs")
        test.assertIn('"CSR198_BOOT"', bcs_text)
        test.assertIn('"CSR198_GO_CAMP"', bcs_text)
        dlg_name = "csr198sk" if script_id == 12 else code
        states = dialog_states((fixture.override / f"{dlg_name}.dlg").read_bytes())
        test.assertTrue(any('global("csr198_boot","locals",1)' in s.trigger for s in states), dlg_name)
        test.assertTrue(any('setglobal("csr198_go_camp","locals",1)' in t.action for s in states for t in s.transitions), dlg_name)
        test.assertFalse(any('setglobal("bd_joined","locals",1)' in t.action for s in states for t in s.transitions), dlg_name)

    bdjaheir = dialog_states((fixture.override / "bdjaheir.dlg").read_bytes())
    test.assertEqual(4, len(bdjaheir[25].transitions))
    test.assertTrue(any('isvalidforpartydialogue("khalid")' in t.trigger and t.destination == "khalij" for t in bdjaheir[104].transitions))
    test.assertTrue(any('isvalidforpartydialogue("khalid")' in t.trigger and t.destination == "khalij" for t in bdjaheir[105].transitions))
    test.assertTrue(any('!global("csr_jh_carry","global",1)' in t.trigger and t.state >= 109 for t in bdjaheir[77].transitions))

    khalij = dialog_states((fixture.override / "khalij.dlg").read_bytes())
    spellstone_routes = {
        ("bdwynan", 4): False,
        ("bdwynan", 7): False,
        ("bdbf2", 3): False,
    }
    for dlg_name in ("bdbf1.dlg", "bdbf2.dlg", "bdwynan.dlg", "dynahj.dlg", "edwinj.dlg", "baelothj.dlg"):
        states = dialog_states((fixture.override / dlg_name).read_bytes())
        for st in states:
            for t in st.transitions:
                test.assertFalse(
                    t.destination == "bdkhalid" and t.state in (72, 73, 74),
                    f"{dlg_name} still targets BDKHALID {t.state}",
                )
                if t.destination == "khalij" and t.state >= 272:
                    for nxt in khalij[t.state].transitions:
                        key = (nxt.destination, nxt.state)
                        if key in spellstone_routes:
                            spellstone_routes[key] = True
    test.assertTrue(all(spellstone_routes.values()), f"missing Spellstone KHALIJ routes: {spellstone_routes}")

    bdpfaug = dialog_states((fixture.override / "bdpfaug.dlg").read_bytes())
    test.assertIn('!inpartyallowdead("viconia")', bdpfaug[0].trigger)
    test.assertIn('!isvalidforpartydialogue("viconia")', bdpfaug[0].trigger)

    bdtroll2 = dialog_states((fixture.override / "bdtroll2.dlg").read_bytes())
    test.assertIn('!inpartyallowdead("dorn")', bdtroll2[0].transitions[1].trigger)
    test.assertIn('!isvalidforpartydialogue("dorn")', bdtroll2[0].transitions[1].trigger)


@unittest.skipUnless(WEIDU.is_file() and SOURCE, "set CSR198_SOURCE_GAME for copied-resource fixtures")
class CarriedCompanionFullInstallTests(InstallerFixture):
    def setUp(self):
        super().setUp()
        self.source = Path(SOURCE)
        self.resources = seed_eet_game(self, self.source)

    def test_camp_coordinates_are_walkable(self):
        for bmp_name, points in NEW_CAMP_POINTS.items():
            bmp = read_source_bmp(self.source, bmp_name)
            for who, x, y in points:
                with self.subTest(area=bmp_name, who=who, point=(x, y)):
                    self.assertEqual(1, sr_pixel(bmp, x, y))

    def test_components_110_115_198_210_install_cleanly(self):
        (self.game / "weidu.log").write_text(
            "".join(
                f"~CHRIZ-SOD-REMIX/SETUP-CHRIZ-SOD-REMIX.TP2~ #0 #{comp} // fixture prerequisite\n"
                for comp in (140, 150, 185, 197)
            ),
            encoding="utf-8",
        )
        result = self.run_weidu(
            "chriz-sod-remix/setup-chriz-sod-remix.tp2",
            "--force-install-list", "110", "115", "198", "210",
        )
        self.assert_success(result)
        self.assertNotIn("WARNING:", result.stdout + result.stderr)
        assert_carried_invariants(self, self, has_210=True)


@unittest.skipUnless(WEIDU.is_file() and SOURCE and HOTFIX_ZIP.is_file(), "requires built hotfix ZIP and CSR198_SOURCE_GAME")
class StandaloneHotfixZipTests(InstallerFixture):
    def setUp(self):
        super().setUp()
        self.source = Path(SOURCE)
        seed_eet_game(self, self.source)

    def test_zip_installs_preserves_comments_repeats_idempotently_and_uninstalls(self):
        # Seed a realistic prior CEBG 0.1.2 install with weidu.log comments.
        (self.game / "weidu.log").write_text(
            "".join(
                f"~CHRIZ-SOD-REMIX/SETUP-CHRIZ-SOD-REMIX.TP2~ #0 #{comp} // fixture prerequisite\n"
                for comp in (140, 150, 185, 197)
            ),
            encoding="utf-8",
        )
        self.assert_success(self.run_weidu(
            "chriz-sod-remix/setup-chriz-sod-remix.tp2",
            "--force-install-list", "110", "115", "198", "210",
        ))
        log_path = self.game / "weidu.log"
        log_before = log_path.read_text(encoding="utf-8")
        self.assertIn("// SoD remix: keep all companions at SoD start:", log_before)

        override_before = {p.name.casefold(): p.read_bytes() for p in self.override.iterdir() if p.is_file()}
        worldmap_before = override_before["worldmap.wmp"]

        with zipfile.ZipFile(HOTFIX_ZIP) as zf:
            names = set(zf.namelist())
            for required in (
                "setup-csr_companion_hotfix.exe",
                "Install-Patch.bat",
                "Uninstall-Patch.bat",
                "README.md",
                "WEIDU-LICENSE.txt",
                "CSR_COMPANION_HOTFIX/setup-csr_companion_hotfix.tp2",
            ):
                self.assertIn(required, names)
            zf.extractall(self.game)

        hotfix_exe = self.game / "setup-csr_companion_hotfix.exe"
        cmd = [
            str(hotfix_exe), "--noautoupdate", "--no-exit-pause", "--skip-at-view",
            "--language", "0", "--use-lang", "en_us",
        ]
        res1 = subprocess.run([*cmd, "--force-install-list", "100"], cwd=self.game, capture_output=True, text=True, timeout=180)
        self.assertEqual(0, res1.returncode, res1.stdout + res1.stderr)
        self.assertNotIn("WARNING:", res1.stdout + res1.stderr)
        log_after = log_path.read_text(encoding="utf-8")
        self.assertIn("// SoD remix: keep all companions at SoD start:", log_after)
        self.assertIn("// SoD Remix v0.6.18-fix3 Hotfix:", log_after)
        self.assertEqual(worldmap_before, (self.override / "worldmap.wmp").read_bytes())
        assert_carried_invariants(self, self, has_210=True)

        override_after_first = {p.name.casefold(): p.read_bytes() for p in self.override.iterdir() if p.is_file()}
        res2 = subprocess.run([*cmd, "--force-install-list", "100"], cwd=self.game, capture_output=True, text=True, timeout=180)
        self.assertEqual(0, res2.returncode, res2.stdout + res2.stderr)
        override_after_second = {p.name.casefold(): p.read_bytes() for p in self.override.iterdir() if p.is_file()}
        self.assertEqual(override_after_first, override_after_second)

        res_un = subprocess.run([*cmd, "--force-uninstall-list", "100"], cwd=self.game, capture_output=True, text=True, timeout=180)
        self.assertEqual(0, res_un.returncode, res_un.stdout + res_un.stderr)
        override_uninstalled = {p.name.casefold(): p.read_bytes() for p in self.override.iterdir() if p.is_file()}
        self.assertEqual(override_before, override_uninstalled)
        active_before = [line for line in log_before.splitlines() if line.strip() and not line.lstrip().startswith("//")]
        active_after = [line for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.lstrip().startswith("//")]
        self.assertEqual(active_before, active_after)

    def test_v1_to_fix2_upgrade_and_subfolder_batch_install_restore_bdcut24(self):
        # Simulate a prior v1 hotfix install where arrival.baf omitted the Bridgefort re-entry block
        # and weidu.log carries setup-chriz-sod-remix without #115 explicit trigger other than CS115SAA/CSR115AD.
        (self.game / "weidu.log").write_text(
            "".join(
                f"~CHRIZ-SOD-REMIX/SETUP-CHRIZ-SOD-REMIX.TP2~ #0 #{comp} // fixture prerequisite\n"
                for comp in (110, 140, 150, 185, 197, 198, 210)
            ),
            encoding="utf-8",
        )
        with zipfile.ZipFile(HOTFIX_ZIP) as zf:
            zf.extractall(self.game)
        # Create CS115SAA.BCS as left by an earlier #115 install and simulate v1 arrival.baf missing EndCutSceneMode
        arrival_path = self.game / "CSR_COMPANION_HOTFIX/payload/baf/csr115/arrival.baf"
        v2_arrival = arrival_path.read_text(encoding="utf-8")
        v1_only_arrival = v2_arrival.split('  OR(2)\n    GlobalGT("bd_bridgefort_plot","global",0)')[0].rstrip().rsplit("\nIF\n", 1)[0] + "\n"
        arrival_path.write_text(v1_only_arrival, encoding="utf-8")
        (self.override / "cs115saa.bcs").write_bytes((self.override / "bdcut24.bcs").read_bytes())

        hotfix_exe = self.game / "setup-csr_companion_hotfix.exe"
        cmd = [
            str(hotfix_exe), "--noautoupdate", "--no-exit-pause", "--skip-at-view",
            "--language", "0", "--use-lang", "en_us", "--force-install-list", "100",
        ]
        res_v1 = subprocess.run(cmd, cwd=self.game, capture_output=True, text=True, timeout=180)
        self.assertEqual(0, res_v1.returncode, res_v1.stdout + res_v1.stderr)
        self.assertNotIn(b"122OB", (self.override / "bdcut24.bcs").read_bytes())

        # Simulate Windows "Extract All..." extracting fix3 into a subfolder inside game root, then running Install-Patch.bat
        subfolder = self.game / "CSR_COMPANION_HOTFIX-v0.6.18-fix3-windows"
        subfolder.mkdir()
        with zipfile.ZipFile(HOTFIX_ZIP) as zf:
            zf.extractall(subfolder)
        env = {**os.environ, "CSR_HOTFIX_NOPAUSE": "1"}
        res_bat = subprocess.run(
            ["cmd", "/c", str(subfolder / "Install-Patch.bat")],
            cwd=subfolder,
            env=env,
            capture_output=True,
            text=True,
            timeout=180,
        )
        self.assertEqual(0, res_bat.returncode, res_bat.stdout + res_bat.stderr)
        self.assertIn("[VERIFIED] Bridgefort Wardstone re-entry fix is active in override\\bdcut24.bcs.", res_bat.stdout)
        self.assertIn("SUCCESS! (v0.6.18-fix3)", res_bat.stdout)
        self.assertIn(b"122OB", (self.override / "bdcut24.bcs").read_bytes())
        self.assertIn('globalgt("bd_bridgefort_plot","global",0)', self.decompile("bdcut24.bcs").lower())

    def test_hotfix_updates_installed_comp256_bridge_lockdown_and_repeats_idempotently(self):
        (self.game / "weidu.log").write_text(
            "".join(
                f"~CHRIZ-SOD-REMIX/SETUP-CHRIZ-SOD-REMIX.TP2~ #0 #{comp} // fixture prerequisite\n"
                for comp in (110, 115, 140, 150, 185, 197, 198, 210, 256)
            ),
            encoding="utf-8",
        )
        with zipfile.ZipFile(HOTFIX_ZIP) as zf:
            zf.extractall(self.game)
        hotfix_exe = self.game / "setup-csr_companion_hotfix.exe"
        cmd = [
            str(hotfix_exe), "--noautoupdate", "--no-exit-pause", "--skip-at-view",
            "--language", "0", "--use-lang", "en_us", "--force-install-list", "100",
        ]
        res1 = subprocess.run(cmd, cwd=self.game, capture_output=True, text=True, timeout=180)
        self.assertEqual(0, res1.returncode, res1.stdout + res1.stderr)
        self.assertNotIn("WARNING:", res1.stdout + res1.stderr)
        bd2000 = self.decompile("bd2000.bcs")
        for token in (
            "AddAreaFlag(NOTRAVEL)",
            "AddAreaFlag(NOREST)",
            "RemoveAreaFlag(NOTRAVEL)",
            "RemoveAreaFlag(NOREST)",
            'TriggerActivation("TranBD2100",FALSE)',
            'TriggerActivation("Teleport_outside",FALSE)',
            'TriggerActivation("Tranbd2010",FALSE)',
            'TriggerActivation("TranBD2100",TRUE)',
            'TriggerActivation("Teleport_outside",TRUE)',
            'TriggerActivation("Tranbd2010",TRUE)',
            "StartCutSceneMode()",
            '"CSR256_GO_FALLBACK"',
        ):
            self.assertIn(token, bd2000)
        csr26end = self.decompile("csr26end.bcs")
        self.assertIn("GameOver(", csr26end)
        self.assertNotIn("EndCutSceneMode()", csr26end)

        override_first = {p.name.casefold(): p.read_bytes() for p in self.override.iterdir() if p.is_file()}
        res2 = subprocess.run(cmd, cwd=self.game, capture_output=True, text=True, timeout=180)
        self.assertEqual(0, res2.returncode, res2.stdout + res2.stderr)
        override_second = {p.name.casefold(): p.read_bytes() for p in self.override.iterdir() if p.is_file()}
        self.assertEqual(override_first, override_second)


if __name__ == "__main__":
    unittest.main()
