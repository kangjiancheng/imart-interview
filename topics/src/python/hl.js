// Minimal highlighter for <pre><code class="py|js|sh|toml">. Runs once on load; no dependencies.
(function () {
  var KW = {
    py: "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda match case nonlocal not or pass raise return try while with yield self type",
    js: "async await break case catch class const continue default delete do else export extends false finally for from function if import in instanceof let new null of return static super switch this throw true try typeof undefined var void while yield interface type extends implements",
    sh: "cd export echo source if then fi",
    toml: "true false"
  };
  var BUILTIN = "print len range list dict set tuple str int float bool isinstance enumerate zip map filter sorted sum min max open any all super getattr setattr hasattr repr Exception ValueError TypeError KeyError".split(" ");
  function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  function run(code, lang) {
    var kws = new Set((KW[lang] || KW.py).split(" "));
    var com = lang === "js" ? "\\/\\/[^\\n]*|\\/\\*[\\s\\S]*?\\*\\/" : "#[^\\n]*";
    var re = new RegExp([
      "(" + com + ")",
      "([rbftRBFT]{0,2}(?:\"\"\"[\\s\\S]*?\"\"\"|'''[\\s\\S]*?'''|\"(?:\\\\.|[^\"\\\\\\n])*\"|'(?:\\\\.|[^'\\\\\\n])*'|`(?:\\\\.|[^`\\\\])*`))",
      "(^[ \\t]*@[\\w.]+)",
      "\\b(\\d[\\d_]*(?:\\.\\d+)?)\\b",
      "([A-Za-z_]\\w*)"
    ].join("|"), "gm");
    var out = "", last = 0, m;
    while ((m = re.exec(code))) {
      out += esc(code.slice(last, m.index)); last = re.lastIndex;
      var t = esc(m[0]);
      if (m[1]) out += '<span class="hl-c">' + t + "</span>";
      else if (m[2]) out += '<span class="hl-s">' + t + "</span>";
      else if (m[3]) out += '<span class="hl-d">' + t + "</span>";
      else if (m[4]) out += '<span class="hl-n">' + t + "</span>";
      else if (kws.has(m[5])) out += '<span class="hl-k">' + t + "</span>";
      else if (lang === "py" && BUILTIN.indexOf(m[5]) >= 0) out += '<span class="hl-f">' + t + "</span>";
      else out += t;
    }
    return out + esc(code.slice(last));
  }
  function go() {
    document.querySelectorAll("pre > code[class]").forEach(function (el) {
      var lang = el.className.split(/\s+/)[0];
      if (!KW[lang]) return;
      el.innerHTML = run(el.textContent, lang);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", go); else go();
})();
