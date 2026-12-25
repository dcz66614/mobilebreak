import os, sys, json, subprocess, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from mobile_break.core import classify
from mobile_break.cli import check, main
M = {"isDesktopOnly": False}
def sb(u, t=None, att=None):
    return {"undef": {"status": u, "attempted": att or []}, "throw": {"status": t or u, "attempted": att or []}}
def test_strict():
    assert classify(M, sb("error", "mobile_unavailable", ["fs"])) == "strict_positive"
def test_unconditional():
    assert classify(M, sb("loaded", "mobile_unavailable", ["fs"])) == "unconditional_require"
def test_resolved():
    assert classify(M, sb("loaded")) == "resolved"
def test_indeterminate_no_attempt():
    assert classify(M, sb("error")) == "sandbox_indeterminate"
def test_desktop_only():
    assert classify({"isDesktopOnly": True}, None) == "desktop_only"
def test_missing():
    assert classify({}, None) == "isDesktopOnly_missing"
def test_sandbox_fs_deref_strict():
    status, _ = check(M, b"const fs=require('fs');fs.readFileSync('x');")
    assert status == "strict_positive"
def test_sandbox_fs_assign_only_unconditional():
    status, _ = check(M, b"const fs=require('fs');module.exports=class{};")
    assert status == "unconditional_require"
def test_sandbox_guarded_resolved():
    code = b"const {Platform}=require('obsidian');if(Platform.isDesktop){require('fs').readFileSync('x')}module.exports=class{};"
    status, _ = check(M, code)
    assert status == "resolved"
def test_sandbox_try_catch_resolved():
    status, _ = check(M, b"try{require('fs').readFileSync('x')}catch(e){}module.exports=class{};")
    assert status == "resolved"
def test_sandbox_codemirror_resolved():
    status, _ = check(M, b"const {StateField}=require('@codemirror/state');StateField.define({});module.exports=class{};")
    assert status == "resolved"
def test_cli_local_strict(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(M))
    (tmp_path / "main.js").write_text("const fs=require('fs');fs.readFileSync('x');")
    assert main([str(tmp_path)]) == 1
def test_cli_local_resolved(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps(M))
    (tmp_path / "main.js").write_text("module.exports=class{};")
    assert main([str(tmp_path), "--json"]) == 0
