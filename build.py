#!/usr/bin/env python3
"""Build the TornPDA-compatible Arsonist's Ledger from Yukio's upstream script.

Usage: python3 build.py "upstream/Torn Arsonist's Ledger <ver>.user.js"
Writes arsonists-ledger-pda.user.js next to this file.

The upstream code is kept as-is apart from the small, marked edits below. Everything
else is a wrapper around it: TornPDA shims for storage and web requests, a guard
against double injection, and an on-screen diagnostic banner.
"""
import pathlib
import re
import sys

PDA_REV = 3  # bump for every change to this build
DIAG = False  # True adds the on-screen diagnostic banner (for debugging in PDA)
RAW = "https://raw.githubusercontent.com/godzirrarawr/arsonists-ledger-pda/main/arsonists-ledger-pda.user.js"

src = pathlib.Path(sys.argv[1]).read_text()
end = "// ==/UserScript==\n"
i = src.index(end) + len(end)
head, body = src[:i], src[i:]
upstream_ver = re.search(r"^// @version\s+(\S+)", head, re.M).group(1)
version = f"{upstream_ver}-pda{PDA_REV}"


def sub(s, old, new):
    assert s.count(old) == 1, f"expected exactly one match for: {old!r}"
    return s.replace(old, new)


def drop_line(s, prefix):
    lines = [l for l in s.splitlines(keepends=True) if not l.startswith(prefix)]
    assert len(lines) < len(s.splitlines()), prefix
    return "".join(lines)


# ---- header: own name (so it never collides with the Greasy Fork original), own update URLs
head = sub(head, "// @name        Torn Arsonist's Ledger\n", "// @name        Torn Arsonist's Ledger (PDA)\n")
head = re.sub(r"^// @version\s+\S+\n", f"// @version     {version}\n", head, flags=re.M)
head = re.sub(r"^(// @description .*)\n", r"\1. TornPDA-compatible build of Yukio's script.\n", head, flags=re.M)
head = re.sub(r"^(// @author .*)\n", r"\1; TornPDA build by godzirrarawr\n", head, flags=re.M)
head = drop_line(head, "// @downloadURL")
head = drop_line(head, "// @updateURL")
head = sub(head, end, f"// @downloadURL {RAW}\n// @updateURL   {RAW}\n" + end)

# ---- marked edits to the upstream body
# 1. touch screens (Android too, not only iOS) get tap-to-show tooltips
body = sub(body, "const useTapOnlyTooltip = isIosDevice();",
           'const useTapOnlyTooltip = isIosDevice() || (typeof matchMedia === "function" && matchMedia("(hover: none)").matches); /* PDA build */')
# 2. a card can appear before Torn fills in its scenario name; only mark it scanned once the
#    name is there, and rescan if the name changes (upstream marked it first and never retried)
body = sub(body,
           '''      if (section.dataset.pyroScanned) return;
      section.dataset.pyroScanned = "true";
      const scenarioEl = section.querySelector('[class*="scenario___"]');
      const rawName = scenarioEl?.textContent?.trim() ?? "";
      if (!rawName) return;
''',
           '''      const scenarioEl = section.querySelector('[class*="scenario___"]'); /* PDA build */
      const rawName = scenarioEl?.textContent?.trim() ?? "";
      if (!rawName || section.dataset.pyroScanned === rawName) return;
      section.dataset.pyroScanned = rawName;
''')
# 3. report what the scan found to the diagnostic banner
if DIAG:
  body = sub(body, '''  function scanPage() {
    if (!isArsonPage()) return;
''', '''  function scanPage() {
    __ledgerDiag.scan(isArsonPage(), getRoot, SEL, scenarioIndex); /* PDA build */
    if (!isArsonPage()) return;
''')

prefix = r'''
// ======================================================================================
// TornPDA build wrapper (godzirrarawr). The original script follows, unchanged except for
// spots marked "PDA build". In TornPDA, settings are kept in the page's localStorage (the
// script's own fallback) and web requests go through PDA_httpGet/PDA_httpPost. Elsewhere
// (Tampermonkey etc.) the real GM_* functions are passed straight through.
// ======================================================================================
// one shared banner even if PDA injects the script twice
var __ledgerDiag = window.__ledgerDiag || (window.__ledgerDiag = (function () {
  var VERSION = "__VERSION__";
  var errors = [];
  var info = { scans: 0, arson: false, cards: 0, named: 0, matched: 0, scenarios: 0 };
  var bar = null, hidden = false;
  try { hidden = sessionStorage.getItem("pyroLedger.pda.diagHidden") === "1"; } catch (e) {}
  function isPDA() {
    return typeof PDA_httpGet === "function" || !!window.flutter_inappwebview;
  }
  function render() {
    if (hidden) return;
    if (!bar) {
      if (!document.body) return;
      bar = document.createElement("div");
      bar.id = "pyro-pda-diag";
      bar.style.cssText = "position:fixed;left:0;right:0;bottom:0;z-index:2147483647;" +
        "background:#222;color:#ddd;font:12px/1.35 monospace;padding:6px 8px;" +
        "border-top:2px solid #c9f;white-space:pre-wrap;word-break:break-word;max-height:40vh;overflow:auto;";
      bar.title = "Tap to hide until this tab is closed";
      bar.addEventListener("click", function () {
        hidden = true;
        try { sessionStorage.setItem("pyroLedger.pda.diagHidden", "1"); } catch (e) {}
        bar.remove();
      });
      document.body.appendChild(bar);
    }
    var lines = [
      "Arsonist's Ledger " + VERSION + " running | PDA: " + (isPDA() ? "yes" : "no") +
        " | PDA http: " + (typeof PDA_httpGet === "function" ? "yes" : "no"),
      "arson page: " + (info.arson ? "yes" : "no") + " | cards: " + info.cards +
        " | named: " + info.named + " | matched: " + info.matched +
        " | scenarios known: " + info.scenarios,
    ];
    errors.slice(-3).forEach(function (e) { lines.push("ERROR: " + e); });
    lines.push("(tap to hide)");
    // only touch the DOM when something changed: every change here wakes the script's own
    // MutationObserver, which rescans and calls render() again
    var text = lines.join("\n");
    if (bar.textContent !== text) bar.textContent = text;
    var color = errors.length ? "rgb(255, 102, 102)" : "rgb(51, 204, 153)";
    if (bar.style.borderTopColor !== color) bar.style.borderTopColor = color;
  }
  function error(where, e) {
    var msg = where + ": " + (e && (e.stack || e.message) ? String(e.message || e) : String(e));
    if (e && e.stack) msg += " @ " + String(e.stack).split("\n").slice(0, 2).join(" | ");
    errors.push(msg.slice(0, 400));
    render();
  }
  function scan(arson, getRoot, SEL, index) {
    try {
      info.scans++;
      info.arson = arson;
      info.scenarios = index ? index.size : 0;
      info.cards = info.named = info.matched = 0;
      if (arson) {
        getRoot().querySelectorAll(SEL.CARD).forEach(function (section) {
          info.cards++;
          var el = section.querySelector('[class*="scenario___"]');
          var name = el && el.textContent ? el.textContent.trim() : "";
          if (name) {
            info.named++;
            if (index && index.has(name.toLowerCase())) info.matched++;
          }
        });
      }
      render();
    } catch (e) { error("diag", e); }
  }
  window.addEventListener("error", function (ev) { error("page error", ev.error || ev.message); });
  window.addEventListener("unhandledrejection", function (ev) { error("promise", ev.reason); });
  if (document.body) render(); else document.addEventListener("DOMContentLoaded", render, { once: true });
  return { scan: scan, error: error, render: render };
})());

var __ledgerShims = (function () {
  var realGet = typeof GM_getValue === "function" ? GM_getValue : undefined;
  var realSet = typeof GM_setValue === "function" ? GM_setValue : undefined;
  var realXhr = typeof GM_xmlhttpRequest === "function" ? GM_xmlhttpRequest : undefined;
  var pda = typeof PDA_httpGet === "function" || !!window.flutter_inappwebview;
  if (!pda) return [realGet, realSet, realXhr];
  var xhr = realXhr;
  if (typeof PDA_httpGet === "function") {
    xhr = function (opts) {
      try {
        var headers = opts.headers || {};
        var p = (opts.method || "GET").toUpperCase() === "POST"
          ? PDA_httpPost(opts.url, headers, opts.data || "")
          : PDA_httpGet(opts.url, headers);
        Promise.resolve(p).then(function (r) {
          r = r || {};
          var text = r.responseText != null ? r.responseText : (typeof r.body === "string" ? r.body : "");
          if (opts.onload) opts.onload({ status: r.status != null ? r.status : 200, responseText: text });
        }, function (e) {
          __ledgerDiag.error("PDA http " + opts.url, e);
          if (opts.onerror) opts.onerror(e);
        });
      } catch (e) {
        __ledgerDiag.error("PDA http " + opts.url, e);
        if (opts.onerror) opts.onerror(e);
      }
    };
  }
  // undefined storage functions make the script fall back to localStorage
  return [undefined, undefined, xhr];
})();

if (!window.__arsonistsLedgerLoaded) {
window.__arsonistsLedgerLoaded = true;
try {
(function (GM_getValue, GM_setValue, GM_xmlhttpRequest) {
'''.replace("__VERSION__", version)

suffix = '''
}).apply(this, __ledgerShims);
} catch (e) {
  __ledgerDiag.error("startup", e);
}
}
'''

if not DIAG:
    # swap the banner for a stub that only logs errors to the console
    a = prefix.index("// one shared banner")
    b = prefix.index("})());\n", a) + len("})());\n")
    prefix = prefix[:a] + (
        "var __ledgerDiag = {\n"
        "  scan: function () {},\n"
        "  render: function () {},\n"
        "  error: function (where, e) { console.error(\"[Arsonist's Ledger PDA]\", where, e); }\n"
        "};\n") + prefix[b:]

out = pathlib.Path(__file__).with_name("arsonists-ledger-pda.user.js")
out.write_text(head + prefix + body + suffix)
print(f"wrote {out} ({version})")
