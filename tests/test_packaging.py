"""Packaging guardrails for release artifacts."""

import re
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PROPOSALS = ROOT / "docs" / "review" / "workflow-proposals"


def test_launcher_spec_does_not_bundle_runtime_local_config_state():
    spec_text = (ROOT / "launcher.spec").read_text(encoding="utf-8")

    assert "('configs', 'configs')" not in spec_text
    assert '("configs", "configs")' not in spec_text
    assert "configs/default.yaml" in spec_text
    assert "configs/snapdragon.yaml" in spec_text


def test_installer_only_adds_checked_in_config_yaml_directly():
    installer_text = (ROOT / "installer.iss").read_text(encoding="utf-8")

    assert 'Source: "configs\\default.yaml"' in installer_text
    assert 'Source: "configs\\snapdragon.yaml"' in installer_text
    assert 'Source: "configs\\*.yaml"' not in installer_text
    assert 'Source: "configs\\*"' not in installer_text


def test_proposed_github_actions_are_pinned_to_commit_shas():
    workflows = list(WORKFLOW_PROPOSALS.glob("*.yml"))
    assert workflows
    uses_pattern = re.compile(r"uses:\s+[^@\s]+@([^\s#]+)")

    for workflow in workflows:
        for action_ref in uses_pattern.findall(workflow.read_text(encoding="utf-8")):
            assert re.fullmatch(
                r"[0-9a-f]{40}", action_ref
            ), f"{workflow.name} uses a mutable action reference: {action_ref}"


def test_proposed_release_workflow_builds_checksum_without_publishing():
    workflow_text = (WORKFLOW_PROPOSALS / "package-installer.yml").read_text(
        encoding="utf-8"
    )

    assert "workflow_dispatch:" in workflow_text
    assert "build_installer.ps1 -Clean -UnsignedTestBuild" in workflow_text
    assert "Get-FileHash" in workflow_text
    assert "gh release create" not in workflow_text


def test_local_installer_build_generates_checksum():
    script_text = (ROOT / "build_installer.ps1").read_text(encoding="utf-8")

    assert "Get-FileHash" in script_text
    assert '".sha256"' in script_text or ".sha256" in script_text
    assert "Assert-TrustedInstallerSignature" in script_text


def test_release_publication_requires_trusted_authenticode_signature():
    script_text = (ROOT / "create_github_release.ps1").read_text(encoding="utf-8")
    assert "Assert-TrustedInstallerSignature" in script_text
    assert "TrustedCertificateSha256" in script_text
    assert "TrustedPublisherSubject" in script_text


def test_installer_preserves_operator_data_and_uses_immutable_defaults():
    installer_text = (ROOT / "installer.iss").read_text(encoding="utf-8")
    assert "filesandordirs" not in installer_text
    assert "CreateDir(" not in installer_text
    assert "_internal\\defaults\\configs" in installer_text


def test_gui_does_not_exclude_its_eager_matplotlib_dependency():
    spec_text = (ROOT / "launcher.spec").read_text(encoding="utf-8")
    assert "'matplotlib'," not in spec_text
    assert "'defaults/configs'" in spec_text


def test_dynamic_directshow_imports_are_available_to_both_frozen_entrypoints():
    tree = ast.parse((ROOT / "launcher.spec").read_text(encoding="utf-8"))
    hidden = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                  and any(isinstance(target, ast.Name) and target.id == "hiddenimports" for target in node.targets))
    assert {"comtypes", "comtypes.persist", "pygrabber.dshow_graph", "pygrabber.dshow_ids"} <= set(ast.literal_eval(hidden))
    analyses = [node.value for node in tree.body if isinstance(node, ast.Assign)
                and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
                and node.value.func.id == "Analysis"]
    assert len(analyses) == 2
    for analysis in analyses:
        imports = next(keyword.value for keyword in analysis.keywords if keyword.arg == "hiddenimports")
        assert any(isinstance(node, ast.Name) and node.id == "hiddenimports" for node in ast.walk(imports))
