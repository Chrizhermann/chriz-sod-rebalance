"""Translation integrity, language parity, and %LANGUAGE% path regression tests."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_bdscry_compat import WEIDU
from test_comp176_installer import PrologueGame


ROOT = Path(__file__).resolve().parents[1]
MOD_DIR = ROOT / "chriz-sod-remix"
LANGUAGES_DIR = MOD_DIR / "languages"
LIB_DIR = MOD_DIR / "lib"
TP2_PATH = MOD_DIR / "setup-chriz-sod-remix.tp2"

UTF8_BOM = b"\xef\xbb\xbf"
HARDCODED_ENGLISH_RE = re.compile(r"languages[/\\]english(?:[/\\]|$)", re.IGNORECASE)
TRA_KEY_RE = re.compile(r"@(\d+)")


def parse_tra_entries(path: Path) -> list[tuple[int, str]]:
    """Read keys and their quoted text and sound references, ignoring comments.

    Keep duplicate keys visible and ignore key-like text inside string literals.
    """
    raw = path.read_bytes()
    if raw.startswith(UTF8_BOM):
        raise ValueError(f"{path.name}: UTF-8 BOM is forbidden")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path.name}: invalid UTF-8 ({exc})") from exc

    entries: list[tuple[int, str]] = []
    i = 0
    n = len(text)

    def skip_ws_and_comments(pos: int) -> int:
        while pos < n:
            ch = text[pos]
            if ch.isspace():
                pos += 1
            elif text.startswith("//", pos):
                nl = text.find("\n", pos + 2)
                pos = n if nl == -1 else nl + 1
            elif text.startswith("/*", pos):
                end = text.find("*/", pos + 2)
                if end == -1:
                    raise ValueError(f"{path.name}: unclosed block comment")
                pos = end + 2
            else:
                break
        return pos

    while i < n:
        i = skip_ws_and_comments(i)
        if i >= n:
            break

        start = i
        if text.startswith("~~~~~", i):
            end = text.find("~~~~~", i + 5)
            if end == -1:
                raise ValueError(f"{path.name}: unclosed ~~~~~ string")
            i = end + 5
        elif text[i] in ("~", '"', "%"):
            delim = text[i]
            end = text.find(delim, i + 1)
            if end == -1:
                raise ValueError(f"{path.name}: unclosed {delim} string")
            i = end + 1
        elif text[i] == "[":
            end = text.find("]", i + 1)
            if end == -1:
                raise ValueError(f"{path.name}: unclosed sound reference [...]")
            i = end + 1
        elif text[i] == "@":
            match = TRA_KEY_RE.match(text, i)
            if match:
                after = skip_ws_and_comments(match.end())
                if after < n and text[after] == "=":
                    entries.append((int(match.group(1)), ""))
                    i = after + 1
                    continue
            i += 1
            continue
        else:
            i += 1
            continue
        if entries:
            key, value = entries[-1]
            entries[-1] = (key, value + text[start:i])

    return entries


def strip_weidu_comments(source: str) -> str:
    """Remove // and /* ... */ comments while preserving string literals and newlines."""
    out: list[str] = []
    i = 0
    n = len(source)
    while i < n:
        if source.startswith("~~~~~", i):
            end = source.find("~~~~~", i + 5)
            stop = n if end == -1 else end + 5
            out.append(source[i:stop])
            i = stop
        elif source[i] in ("~", '"'):
            delim = source[i]
            end = source.find(delim, i + 1)
            stop = n if end == -1 else end + 1
            out.append(source[i:stop])
            i = stop
        elif source.startswith("//", i):
            nl = source.find("\n", i + 2)
            if nl == -1:
                break
            out.append("\n")
            i = nl + 1
        elif source.startswith("/*", i):
            end = source.find("*/", i + 2)
            stop = n if end == -1 else end + 2
            out.append("\n" * source[i:stop].count("\n"))
            i = stop
        else:
            out.append(source[i])
            i += 1
    return "".join(out)


def find_hardcoded_english_tra_paths(source: str) -> list[tuple[int, str]]:
    """Return (1-based line_number, line) for active hardcoded languages/english/ paths."""
    cleaned = strip_weidu_comments(source)
    hits: list[tuple[int, str]] = []
    raw_lines = source.splitlines()
    for line_no, cleaned_line in enumerate(cleaned.splitlines(), start=1):
        if HARDCODED_ENGLISH_RE.search(cleaned_line):
            original = raw_lines[line_no - 1].strip() if line_no <= len(raw_lines) else cleaned_line.strip()
            hits.append((line_no, original))
    return hits


def validate_language_tree(languages_dir: Path) -> list[str]:
    """Validate every language directory under languages_dir against english/."""
    errors: list[str] = []
    english_dir = languages_dir / "english"
    if not english_dir.is_dir():
        return [f"Missing reference language directory: {english_dir}"]

    english_paths = sorted(english_dir.rglob("*.tra"))
    if not english_paths:
        return [f"Reference language directory has no .tra files: {english_dir}"]

    english_keys: dict[str, set[int]] = {}
    for path in english_paths:
        rel = path.relative_to(english_dir).as_posix()
        try:
            keys = [key for key, _ in parse_tra_entries(path)]
        except ValueError as exc:
            errors.append(f"english/{rel}: {exc}")
            continue
        dups = sorted({k for k in keys if keys.count(k) > 1})
        if dups:
            errors.append(f"english/{rel}: duplicate keys {['@' + str(k) for k in dups]}")
        english_keys[rel] = set(keys)

    english_files = {p.relative_to(english_dir).as_posix() for p in english_paths}

    for lang_dir in sorted(p for p in languages_dir.iterdir() if p.is_dir() and p.name != "english"):
        lang = lang_dir.name
        lang_paths = sorted(lang_dir.rglob("*.tra"))
        lang_files = {p.relative_to(lang_dir).as_posix() for p in lang_paths}

        missing_files = sorted(english_files - lang_files)
        extra_files = sorted(lang_files - english_files)
        if missing_files:
            errors.append(f"{lang}: missing .tra files: {missing_files}")
        if extra_files:
            errors.append(f"{lang}: orphaned/extra .tra files: {extra_files}")

        for path in lang_paths:
            rel = path.relative_to(lang_dir).as_posix()
            try:
                keys = [key for key, _ in parse_tra_entries(path)]
            except ValueError as exc:
                errors.append(f"{lang}/{rel}: {exc}")
                continue
            dups = sorted({k for k in keys if keys.count(k) > 1})
            if dups:
                errors.append(f"{lang}/{rel}: duplicate keys {['@' + str(k) for k in dups]}")
            if rel in english_keys:
                key_set = set(keys)
                missing_keys = sorted(english_keys[rel] - key_set)
                extra_keys = sorted(key_set - english_keys[rel])
                if missing_keys:
                    errors.append(
                        f"{lang}/{rel}: missing keys {['@' + str(k) for k in missing_keys]}"
                    )
                if extra_keys:
                    errors.append(
                        f"{lang}/{rel}: extra keys {['@' + str(k) for k in extra_keys]}"
                    )

    return errors


class TranslationIntegrityTests(unittest.TestCase):
    def test_all_language_directories_match_english_and_are_valid_utf8_no_bom(self) -> None:
        errors = validate_language_tree(LANGUAGES_DIR)
        self.assertEqual([], errors, "\n".join(errors))

    def test_translations_preserve_tokens_and_sound_references(self) -> None:
        tokens = re.compile(r"<[A-Z0-9_]+>|%\w+%|\[\w+\]")
        for source in (LANGUAGES_DIR / "english").glob("*.tra"):
            english = dict(parse_tra_entries(source))
            for path in LANGUAGES_DIR.glob("*/" + source.name):
                if path == source:
                    continue
                for key, value in parse_tra_entries(path):
                    with self.subTest(file=path, key=key):
                        self.assertCountEqual(tokens.findall(english[key]), tokens.findall(value))

    def test_skip_menu_labels_fit_lua_long_strings(self) -> None:
        for path in LANGUAGES_DIR.glob("*/csrskip.tra"):
            for key, value in parse_tra_entries(path):
                if 20 <= key <= 38:
                    with self.subTest(file=path, key=key):
                        self.assertNotIn("]=]", value)

    def test_auto_tra_copies_and_celebration_journal_match(self) -> None:
        for folder in (p for p in LANGUAGES_DIR.iterdir() if p.is_dir()):
            files = {p.stem: dict(parse_tra_entries(p)) for p in folder.glob("*.tra")}
            for source, mirror in (
                ("comp150", "csrcncl"), ("comp150", "csrserv"), ("comp160", "csrimoen"),
                ("comp170", "csrkorld"), ("comp180", "csrcele"), ("comp180", "csrnob"),
            ):
                with self.subTest(lang=folder.name, mirror=mirror):
                    self.assertEqual(files[source], files[mirror])
            for key, value in files["jbhint"].items():
                self.assertEqual(files["comp170"][key], value, f"{folder.name}/jbhint.tra @{key}")
            # Both components resolve this text to a TLK index. #180 removes #150's invitation.
            self.assertEqual(files["comp150"][15011], files["comp180"][18036], folder.name)

    def test_no_hardcoded_english_paths_in_lib_tpa(self) -> None:
        violations: list[str] = []
        for tpa in sorted(LIB_DIR.glob("*.tpa")):
            source = tpa.read_text(encoding="utf-8")
            for line_no, line in find_hardcoded_english_tra_paths(source):
                violations.append(f"{tpa.name}:{line_no}: {line}")
        self.assertEqual(
            [],
            violations,
            "Use languages/%LANGUAGE%/... instead of hardcoded languages/english/:\n"
            + "\n".join(violations),
        )

    def test_tp2_uses_auto_tra_placeholder_and_no_hardcoded_load_tra_or_using(self) -> None:
        source = TP2_PATH.read_text(encoding="utf-8")
        cleaned = strip_weidu_comments(source)
        self.assertIn("AUTO_TRA ~chriz-sod-remix/languages/%s~", cleaned)
        for line_no, line in enumerate(cleaned.splitlines(), start=1):
            if re.search(r"\b(?:LOAD_TRA|USING|WITH_TRA)\b", line, re.IGNORECASE):
                self.assertIsNone(
                    HARDCODED_ENGLISH_RE.search(line),
                    f"setup-chriz-sod-remix.tp2:{line_no}: hardcoded English TRA path: {line}",
                )


class TranslationParityLogicTests(unittest.TestCase):
    def make_tree(self, files: dict[str, dict[str, bytes | str]]) -> Path:
        tmp = tempfile.TemporaryDirectory(prefix="csr-tra-parity-")
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for lang, entries in files.items():
            lang_dir = root / lang
            lang_dir.mkdir(parents=True, exist_ok=True)
            for name, content in entries.items():
                target = lang_dir / name
                target.parent.mkdir(parents=True, exist_ok=True)
                if isinstance(content, bytes):
                    target.write_bytes(content)
                else:
                    target.write_text(content, encoding="utf-8")
        return root

    def test_detects_missing_and_extra_tra_files(self) -> None:
        root = self.make_tree({
            "english": {"setup.tra": "@1 = ~One~\n", "comp.tra": "@2 = ~Two~\n"},
            "schinese": {"setup.tra": "@1 = ~一~\n", "orphan.tra": "@3 = ~三~\n"},
        })
        errors = validate_language_tree(root)
        self.assertTrue(any("missing .tra files: ['comp.tra']" in e for e in errors), errors)
        self.assertTrue(any("orphaned/extra .tra files: ['orphan.tra']" in e for e in errors), errors)

    def test_detects_missing_extra_and_duplicate_keys(self) -> None:
        root = self.make_tree({
            "english": {"setup.tra": "@1 = ~One~\n@2 = ~Two~\n"},
            "schinese": {"setup.tra": "@1 = ~一~\n@1 = ~重复~\n@3 = ~多余~\n"},
        })
        errors = validate_language_tree(root)
        self.assertTrue(any("duplicate keys ['@1']" in e for e in errors), errors)
        self.assertTrue(any("missing keys ['@2']" in e for e in errors), errors)
        self.assertTrue(any("extra keys ['@3']" in e for e in errors), errors)

    def test_detects_bom_and_invalid_utf8(self) -> None:
        root = self.make_tree({
            "english": {"a.tra": "@1 = ~One~\n", "b.tra": "@2 = ~Two~\n"},
            "schinese": {
                "a.tra": UTF8_BOM + "@1 = ~一~\n".encode("utf-8"),
                "b.tra": b"@2 = ~\xff\xfe~\n",
            },
        })
        errors = validate_language_tree(root)
        self.assertTrue(any("UTF-8 BOM" in e for e in errors), errors)
        self.assertTrue(any("invalid UTF-8" in e for e in errors), errors)

    def test_ignores_keys_inside_comments_and_multiline_strings(self) -> None:
        sample = (
            "// @99 = ~commented out~\n"
            "/* @98 = ~block comment~ */\n"
            "@1 = ~Line one\n"
            "@97 = ~not a key~\n"
            "Line two~ ~Female line~ [SOUND01]\n"
            "@2 = ~~~~~Five-tilde @96 = ~ignored~ ~~~~~\n"
        )
        root = self.make_tree({
            "english": {"setup.tra": sample},
            "schinese": {"setup.tra": "@1 = ~译文一~\n@2 = ~译文二~\n"},
        })
        self.assertEqual([], validate_language_tree(root))

    def test_hardcoded_english_detector_ignores_comments_and_catches_code(self) -> None:
        sample = (
            "// languages/english/csrkorld.tra is only a doc comment\n"
            "/* LOAD_TRA ~chriz-sod-remix/languages/english/ignored.tra~ */\n"
            "LOAD_TRA ~%csr_root%/languages/%LANGUAGE%/ok.tra~\n"
            "LOAD_TRA ~%csr_root%/languages/english/bad1.tra~\n"
            "COMPILE ~chriz-sod-remix/dlg/foo.d~\n"
            "  USING ~chriz-sod-remix/languages/english/bad2.tra~\n"
        )
        hits = find_hardcoded_english_tra_paths(sample)
        self.assertEqual([4, 6], [line_no for line_no, _ in hits])


@unittest.skipUnless(WEIDU.is_file(), f"WeiDU unavailable: {WEIDU}")
class MultiLanguageWeiDUInstallTests(unittest.TestCase):
    def test_non_english_language_loads_translated_load_tra_and_using_strings(self) -> None:
        game = PrologueGame()
        self.addCleanup(game.cleanup)

        mod_dir = game.root / "chriz-sod-remix"
        lang_dir = mod_dir / "languages" / "testlang"
        shutil.copytree(mod_dir / "languages" / "english", lang_dir)

        sentinel_dialog = "TESTLANG_DIALOG_LINE_18012"
        sentinel_xp = "TESTLANG_XP_LINE_18037"
        comp180_tra = lang_dir / "comp180.tra"
        translated = comp180_tra.read_text(encoding="utf-8")
        translated = re.sub(
            r"(?m)^(@18012\s*=\s*)~[^~]*~",
            rf"\1~{sentinel_dialog}~",
            translated,
        )
        translated = re.sub(
            r"(?m)^(@18037\s*=\s*)~[^~]*~",
            rf"\1~{sentinel_xp}~",
            translated,
        )
        comp180_tra.write_text(translated, encoding="utf-8")

        sentinel_load_tra = "TESTLANG_LOAD_TRA_LINE_17700"
        sentinel_using_177 = "TESTLANG_USING_LINE_17701"
        sentinel_xp_177 = "TESTLANG_XP_LINE_17707"
        comp177_tra = lang_dir / "comp177.tra"
        translated_177 = comp177_tra.read_text(encoding="utf-8")
        translated_177 = re.sub(
            r"(?ms)^(@17700\s*=\s*)~[^~]*~",
            rf"\1~{sentinel_load_tra}~",
            translated_177,
        )
        translated_177 = re.sub(
            r"(?ms)^(@17701\s*=\s*)~[^~]*~",
            rf"\1~{sentinel_using_177}~",
            translated_177,
        )
        translated_177 = re.sub(
            r"(?ms)^(@17707\s*=\s*)~[^~]*~",
            rf"\1~{sentinel_xp_177}~",
            translated_177,
        )
        comp177_tra.write_text(translated_177, encoding="utf-8")

        override = game.root / "override"
        for name, value in (
            (
                "action",
                "36 Continue()\n263 EraseJournalEntry(I:STRREF*)\n"
                "152 AddJournalEntry(I:Entry*,I:Type*JOURTYPE)\n",
            ),
            (
                "trigger",
                "0x4034 GlobalGT(S:Name*,S:Area*,I:Value*)\n"
                "0x4035 GlobalLT(S:Name*,S:Area*,I:Value*)\n"
                "0x4019 Dead(S:Name*)\n0x40D4 AreaCheck(S:ResRef*)\n",
            ),
        ):
            ids_path = override / f"{name}.ids"
            ids_path.write_text(ids_path.read_text() + value)
        (override / "jourtype.ids").write_text("IDS V1.0\n0 INFO\n1 QUEST\n2 QUEST_DONE\n")

        tp2_path = mod_dir / "setup-chriz-sod-remix.tp2"
        tp2_text = tp2_path.read_text(encoding="utf-8")
        tp2_text = tp2_text.replace(
            "LANGUAGE ~English~ ~english~ ~chriz-sod-remix/languages/english/setup.tra~",
            "LANGUAGE ~English~ ~english~ ~chriz-sod-remix/languages/english/setup.tra~\n"
            "LANGUAGE ~TestLang~ ~testlang~ ~chriz-sod-remix/languages/testlang/setup.tra~",
            1,
        )
        tp2_path.write_text(tp2_text, encoding="utf-8")

        result = subprocess.run(
            [
                str(WEIDU),
                "chriz-sod-remix/setup-chriz-sod-remix.tp2",
                "--force-install-list",
                "177",
                "--language",
                "1",
                "--use-lang",
                "en_us",
                "--no-exit-pause",
                "--noautoupdate",
                "--quick-log",
            ],
            cwd=game.root,
            capture_output=True,
            text=True,
            timeout=60,
        )
        output = game.transcript(result)
        self.assertEqual(0, result.returncode, output)
        self.assertIn("SUCCESSFULLY INSTALLED", output)
        self.assertNotIn("WARNING", output.upper())

        tlk_bytes = (game.root / "lang/en_us/dialog.tlk").read_bytes()
        self.assertIn(sentinel_dialog.encode("utf-8"), tlk_bytes)
        self.assertIn(sentinel_xp.encode("utf-8"), tlk_bytes)
        self.assertIn(sentinel_load_tra.encode("utf-8"), tlk_bytes)
        self.assertIn(sentinel_using_177.encode("utf-8"), tlk_bytes)
        self.assertIn(sentinel_xp_177.encode("utf-8"), tlk_bytes)
        self.assertNotIn(b"Each party member gains 22000 experience.", tlk_bytes)
        self.assertNotIn(b"Steel and spellfire in the palace cells", tlk_bytes)


if __name__ == "__main__":
    unittest.main()
