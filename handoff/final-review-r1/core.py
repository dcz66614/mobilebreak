"""Classification logic shared by CLI and census analysis."""
def classify(manifest, sandbox):
    if not isinstance(manifest, dict):
        return "indeterminate"
    if manifest.get("isDesktopOnly") is True:
        return "desktop_only"
    if manifest.get("isDesktopOnly") is not False:
        return "isDesktopOnly_missing"
    if not sandbox:
        return "sandbox_indeterminate"
    undef = sandbox.get("undef", {})
    throw = sandbox.get("throw", {})
    if undef.get("status") == "error" and undef.get("attempted"):
        return "strict_positive"
    if throw.get("status") == "mobile_unavailable" and undef.get("status") == "loaded":
        return "unconditional_require"
    if undef.get("status") == "loaded":
        return "resolved"
    return "sandbox_indeterminate"

ELIGIBLE = {"strict_positive", "unconditional_require", "resolved", "sandbox_indeterminate", "oversize"}
DETERMINABLE = {"strict_positive", "unconditional_require", "resolved"}
