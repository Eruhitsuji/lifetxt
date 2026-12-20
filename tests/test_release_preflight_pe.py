"""Authenticode byte-boundary regression tests using synthetic PE files."""

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import release_preflight_pe as pe


def unsigned_pe(magic=0x20B):
    data = bytearray(523)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 64)
    data[64:68] = b"PE\0\0"
    size = 240 if magic == 0x20B else 224
    struct.pack_into("<H", data, 64 + 20, size)
    optional = 64 + 24
    struct.pack_into("<H", data, optional, magic)
    directory = optional + (112 if magic == 0x20B else 96)
    struct.pack_into("<I", data, directory - 4, 16)
    data[400:] = b"x" * (len(data) - 400)
    return bytes(data)


def signed_pe(original):
    data = bytearray(original)
    checksum, security = pe.signing_fields(original)
    struct.pack_into("<I", data, checksum, 12345)
    data.extend(b"\0" * (-len(data) % 8))
    offset = len(data)
    data.extend(struct.pack("<IHH", 11, 0x200, 2) + b"sig" + b"\0" * 5)
    struct.pack_into("<II", data, security, offset, 16)
    return data


class SignedCoreTests(unittest.TestCase):
    def test_accepts_only_signing_changes_for_pe32_and_pe32plus(self):
        for magic in (0x10B, 0x20B):
            with self.subTest(magic=magic):
                original = unsigned_pe(magic)
                pe.verify_signed_copy(original, signed_pe(original))

    def test_rejects_content_and_padding_changes(self):
        original = unsigned_pe()
        for index in (10, 410, len(original)):
            signed = signed_pe(original)
            signed[index] ^= 1
            with self.subTest(index=index), self.assertRaises(ValueError):
                pe.verify_signed_copy(original, signed)

    def test_rejects_missing_malformed_or_nonterminal_certificate(self):
        original = unsigned_pe()
        signed = signed_pe(original)
        _, security = pe.signing_fields(original)
        offset, _ = struct.unpack_from("<II", signed, security)
        variants = [original, signed + b"extra", signed[:-1]]
        bad = signed.copy()
        struct.pack_into("<H", bad, offset + 6, 1)
        variants.append(bad)
        bad = signed.copy()
        struct.pack_into("<II", bad, security, offset - 8, 24)
        variants.append(bad)
        for variant in variants:
            with self.subTest(length=len(variant)), self.assertRaises(ValueError):
                pe.verify_signed_copy(original, variant)

    def test_rejects_already_signed_and_invalid_headers(self):
        original = unsigned_pe()
        with self.assertRaises(ValueError):
            pe.verify_signed_copy(signed_pe(original), signed_pe(original))
        for data in (b"", b"MZ", b"x" * 600):
            with self.assertRaises(ValueError):
                pe.signing_fields(data)

    def test_windows_bundle_preserves_smoked_bytes_and_checks_signed_copy(self):
        import tempfile
        from unittest.mock import patch
        import release_preflight_desktop as desktop
        import release_preflight_proof as proof

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / "work"
            target = "desktop-windows-x86_64"
            runtime = desktop.runtime_path(work, target)
            runtime.parent.mkdir(parents=True)
            original = unsigned_pe()
            runtime.write_bytes(original)
            bundle = work / "desktop/src-tauri/target/release/bundle/nsis"
            bundle.mkdir(parents=True)
            (bundle / "setup.exe").write_bytes(b"MZfixture")
            candidate = proof.candidate(
                "Eruhitsuji/lifetxt", "1.0.5.6", "a" * 40, "b" * 40, 102, 1
            )
            metadata = {
                "release_version": candidate["version"],
                "mapped_version": candidate["metadata_version"],
                "resource_mapping": {"resources/bin/*": "bin/"},
                "apple_version": "1.0.5",
            }
            stage = proof.sealed({
                "schema_version": 1,
                "candidate_digest": candidate["digest"],
                **{k: candidate[k] for k in (
                    "source_sha", "controller_sha", "run_id", "run_attempt"
                )},
                "target": target,
                "metadata": metadata,
                "runtime_sha256": proof.file_digest(runtime),
                "runtime_checks": dict.fromkeys(proof.CONTRACTS["standalone"][1], "passed"),
                "toolchain": {"python": "fixture", "pyinstaller": "fixture"},
            })

            def sign_during_build(*args, **kwargs):
                runtime.write_bytes(signed_pe(original))

            with (
                patch.object(desktop.core, "validate_context"),
                patch.object(desktop.core, "validate_source"),
                patch.object(desktop, "validate_target"),
                patch.object(desktop, "validate_work", return_value=metadata),
                patch.dict(desktop.os.environ, {"DESKTOP_SIGNING_THUMBPRINT": "a" * 40}),
                patch.object(desktop, "verify_self_signatures") as verify,
                patch.object(desktop.subprocess, "run", side_effect=sign_during_build),
                patch.object(desktop.core, "run", return_value="fixture"),
            ):
                result = desktop.bundle(
                    candidate, stage, root, root, work, root / "payload",
                    root / "report.json", target,
                    {"DESKTOP_SIGNING_THUMBPRINT": "a" * 40},
                )
            verify.assert_called_once_with(work, target)
            self.assertEqual((root / "payload/bundled-core.exe").read_bytes(), original)
            self.assertNotEqual(runtime.read_bytes(), original)
            desktop.validate_payload(candidate, result, root / "payload", target)
