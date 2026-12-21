/* 软件工程期末复习工作台 — 交互（无外部依赖） */
(function () {
  "use strict";

  var STORAGE_KEY = "se-review-workbench-v1";
  var DECKS = window.SE_DECKS || {};
  var IMG_BASE = "工作台资源/slides/";
  var PPT_BASE = "../02_课件/";
  var SHORT_PPT_BASE = "file:///D:/SWPPT/";
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var esc = function (s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c];
    });
  };
  var stripNodes = function (node) {
    var c = node.cloneNode(true);
    $$(".done-btn, .cite, .anchor-link", c).forEach(function (x) { x.remove(); });
    return (c.textContent || "").replace(/\s+/g, " ").trim();
  };

  /* ---------- state ---------- */
  var storageOK = true;
  var state = { notes: {}, done: {}, outline: {}, theme: "light", lastSlide: null, panelHidden: false, recent: [], expanded: {} };
  function loadState() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        var obj = JSON.parse(raw);
        if (obj && typeof obj === "object") {
          state.notes = obj.notes && typeof obj.notes === "object" ? obj.notes : {};
          state.done = obj.done && typeof obj.done === "object" ? obj.done : {};
          state.theme = obj.theme === "dark" ? "dark" : "light";
          state.lastSlide = obj.lastSlide && typeof obj.lastSlide === "object" ? obj.lastSlide : null;
          state.panelHidden = !!obj.panelHidden;
          state.recent = Array.isArray(obj.recent) ? obj.recent.slice(0, 8) : [];
          state.expanded = obj.expanded && typeof obj.expanded === "object" ? obj.expanded : {};
          state.outline = obj.outline && typeof obj.outline === "object" ? obj.outline : {};
        }
      }
    } catch (e) { storageOK = false; }
  }
  var saveTimer = null;
  function persist(immediate) {
    if (!storageOK) return;
    var run = function () {
      try { window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }
      catch (e) { storageOK = false; var s = $("#saveIndicator"); if (s) s.textContent = "浏览器禁止本地保存，请导出备份"; }
    };
    if (immediate) { clearTimeout(saveTimer); run(); return; }
    clearTimeout(saveTimer); saveTimer = setTimeout(run, 180);
  }

  /* ---------- DOM refs ---------- */
  var body = document.body;
  var article = $("#article");
  var sidebar = $("#sidebar");
  var studyPanel = $("#studyPanel");
  var backdrop = $("#panelBackdrop");
  var noteArea = $("#noteArea");
  var noteCurrent = $("#noteCurrent");
  var saveIndicator = $("#saveIndicator");
  var slideImg = $("#slideImg");
  var slideEmpty = $("#slideEmpty");
  var slideStage = $("#slideStage");
  var slideNav = $("#slideNav");
  var slideDeck = $("#slideDeck");
  var slideTitle = $("#slideTitle");
  var slideCite = $("#slideCite");
  var slidePos = $("#slidePos");
  var prevBtn = $("#slidePrev");
  var nextBtn = $("#slideNext");
  var openPpt = $("#openPpt");
  var openPptFolder = $("#openPptFolder");
  var copyPptPath = $("#copyPptPath");
  var currentPptPath = "";
  var recentList = $("#recentList");
  var lightbox = $("#lightbox");
  var searchInput = $("#searchInput");
  var searchResults = $("#searchResults");
  var toastTimer = null;

  function toast(msg) {
    var el = $("#toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove("show"); }, 2300);
  }
  function copyPlainText(text, okMsg) {
    var done = function () { toast(okMsg || "已复制"); };
    var fallback = function () {
      var ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", "");
      ta.style.position = "fixed"; ta.style.left = "-9999px"; ta.style.top = "0";
      document.body.appendChild(ta); ta.select();
      try {
        if (document.execCommand("copy")) done();
        else toast("复制失败，请手动复制：" + text);
      } catch (e) { toast("复制失败，请手动复制：" + text); }
      ta.remove();
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else fallback();
  }

  /* ---------- build structure ---------- */
  var chapters = [];
  var sections = [];
  var currentSecId = null;
  var noteSecId = null;
  var activeDeckId = null;
  var activeSlideNo = 0;
  var lightboxMode = "slide";

  function buildChapters() {
    chapters = $$(".chapter", article).map(function (ch, ci) {
      var h1 = $("h1", ch);
      var name = h1 ? (h1.dataset.nav || stripNodes(h1)) : ("第 " + (ci + 1) + " 部分");
      if (h1 && !h1.id) h1.id = "chapter-" + (ci + 1);
      var intro = $(".chapter-intro", ch);
      var secs = $$("[data-sec]", ch);
      secs.forEach(function (sec, si) {
        var h2 = $("h2", sec);
        if (!h2) return;
        if (!sec.id) sec.id = "sec-" + (ci + 1) + "-" + (si + 1);
        // done button
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "done-btn";
        btn.setAttribute("aria-pressed", "false");
        btn.title = "标记本节已复习（保存在本机浏览器）";
        btn.textContent = "○ 标记已掌握";
        h2.appendChild(btn);
        // anchor link
        var anchor = document.createElement("button");
        anchor.type = "button";
        anchor.className = "anchor-link";
        anchor.title = "复制本节链接";
        anchor.textContent = "#";
        anchor.addEventListener("click", function (ev) {
          ev.stopPropagation();
          var url = location.href.split("#")[0] + "#" + sec.id;
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(url).then(function () { toast("已复制本节链接"); }, function () { toast("复制失败，请手动复制地址栏链接"); });
          } else { toast("请手动复制地址栏链接"); }
        });
        h2.appendChild(anchor);
        sections.push({
          id: sec.id,
          title: stripNodes(h2),
          chapterIndex: ci,
          chapterTitle: name,
          el: sec,
          h2: h2,
          btn: btn,
          track: sec.getAttribute("data-track") !== "0" && ch.getAttribute("data-track") !== "0",
          index: sections.length
        });
      });
      return { el: ch, title: name, intro: intro, index: ci, id: ch.id, secs: [] };
    });
    sections.forEach(function (s) { chapters[s.chapterIndex].secs.push(s); });
  }

  function buildToc() {
    var nav = $("#toc");
    if (!nav) return;
    nav.innerHTML = "";
    chapters.forEach(function (ch) {
      if (!ch.secs.length) return;
      var group = document.createElement("div");
      group.className = "toc-group";
      group.dataset.chapter = ch.index;
      var collapsed = state.expanded[ch.index] === false;
      if (collapsed) group.classList.add("collapsed");
      var head = document.createElement("button");
      head.type = "button";
      head.className = "toc-chapter";
      var tocNum = (ch.el && ch.el.dataset && ch.el.dataset.tocNum) ? ch.el.dataset.tocNum : String(ch.index).padStart(2, "0");
      head.innerHTML = '<span class="num">' + esc(tocNum) + '</span><span class="toc-ch-label">' + esc(ch.title) + '</span><span class="chev">▾</span>';
      head.title = "展开 / 收起本部分";
      head.addEventListener("click", function () {
        group.classList.toggle("collapsed");
        state.expanded[ch.index] = !group.classList.contains("collapsed");
        persist();
      });
      group.appendChild(head);
      var ul = document.createElement("ul");
      ul.className = "toc-sections";
      ch.secs.forEach(function (sec) {
        var li = document.createElement("li");
        var a = document.createElement("a");
        a.className = "toc-link";
        a.href = "#" + sec.id;
        a.dataset.sec = sec.id;
        a.innerHTML = '<span class="done-dot">✓</span><span>' + esc(sec.title) + '</span>';
        a.addEventListener("click", function (ev) {
          ev.preventDefault();
          sec.el.scrollIntoView({ behavior: "auto", block: "start" });
          history.replaceState(null, "", "#" + sec.id);
          closeSidebarMobile();
        });
        li.appendChild(a);
        ul.appendChild(li);
      });
      group.appendChild(ul);
      nav.appendChild(group);
    });
  }

  /* ---------- section state / progress ---------- */
  function trackedSections() { return sections.filter(function (s) { return s.track; }); }
  function updateProgress() {
    var tracked = trackedSections();
    var done = tracked.filter(function (s) { return !!state.done[s.id]; }).length;
    var pct = tracked.length ? Math.round(done / tracked.length * 100) : 0;
    var fill = $("#topProgressFill");
    if (fill) fill.style.width = pct + "%";
    var label = $("#topProgressText");
    if (label) label.textContent = "已掌握 " + done + "/" + tracked.length;
    if ($("#sideProgress")) $("#sideProgress").textContent = "已掌握 " + done + " / " + tracked.length + " 节";
    sections.forEach(function (s) {
      var isDone = !!state.done[s.id];
      if (s.btn) {
        s.btn.classList.toggle("is-done", isDone);
        s.btn.setAttribute("aria-pressed", isDone ? "true" : "false");
        s.btn.textContent = isDone ? "✓ 已掌握" : "○ 标记已掌握";
      }
      var link = $('.toc-link[data-sec="' + s.id + '"]');
      if (link) link.classList.toggle("is-done", isDone);
    });
  }
  function toggleDone(sec) {
    state.done[sec.id] = !state.done[sec.id];
    if (!state.done[sec.id]) delete state.done[sec.id];
    updateProgress();
    persist(true);
    toast(state.done[sec.id] ? "已标记为掌握：" + sec.title : "已取消掌握标记");
  }
  function setActiveSection(sec, forceNote) {
    if (!sec) return;
    if (currentSecId !== sec.id) {
      currentSecId = sec.id;
      $$(".toc-link.active").forEach(function (a) { a.classList.remove("active"); });
      var link = $('.toc-link[data-sec="' + sec.id + '"]');
      if (link) {
        link.classList.add("active");
        // open collapsed chapter if needed
        var grp = link.closest(".toc-group");
        if (grp && grp.classList.contains("collapsed")) {
          grp.classList.remove("collapsed");
          var ci = Number(grp.dataset.chapter);
          if (!isNaN(ci)) { state.expanded[ci] = true; persist(); }
        }
        // keep active link visible in sidebar
        var r = link.getBoundingClientRect(), sr = sidebar.getBoundingClientRect();
        if (r.top < sr.top + 60) sidebar.scrollBy({ top: r.top - sr.top - 80, behavior: "smooth" });
        else if (r.bottom > sr.bottom - 30) sidebar.scrollBy({ top: r.bottom - sr.bottom + 40, behavior: "smooth" });
      }
    }
    var focusInsideNote = document.activeElement === noteArea;
    if (forceNote || !focusInsideNote || !noteSecId) loadNoteFor(sec);
  }
  function loadNoteFor(sec) {
    noteSecId = sec.id;
    if (noteCurrent) noteCurrent.innerHTML = "当前小节 · <strong>" + esc(sec.title) + "</strong>";
    if (noteArea) {
      noteArea.value = state.notes[sec.id] || "";
      noteArea.placeholder = "在这里写下这一节的：\n• 闭卷默写时卡住的关键词\n• 老师 PPT 里的原句\n• 易混点 / 自己的例子\n\n提示：笔记只保存在本机浏览器，记得定期导出备份。";
    }
    updateNoteStatus();
  }
  function updateNoteStatus() {
    if (!saveIndicator) return;
    if (!storageOK) { saveIndicator.textContent = "本地保存不可用，请导出备份"; return; }
    var count = Object.keys(state.notes).filter(function (k) { return state.notes[k] && state.notes[k].trim(); }).length;
    saveIndicator.textContent = "已自动保存 · 共 " + count + " 节有笔记";
  }

  /* ---------- scroll spy ---------- */
  var lastActiveScroll = 0;
  function onScroll() {
    var offset = window.innerWidth <= 820 ? 74 : 108;
    var found = sections[0];
    for (var i = 0; i < sections.length; i++) {
      var r = sections[i].el.getBoundingClientRect();
      if (r.top <= offset) found = sections[i]; else break;
    }
    if (found && found.id !== currentSecId) {
      setActiveSection(found, false);
    } else if (found && !noteSecId) {
      setActiveSection(found, true);
    } else if (found && currentSecId === found.id && noteSecId && noteSecId !== found.id && document.activeElement !== noteArea) {
      loadNoteFor(found);
    }
    var bt = $("#backTop");
    if (bt) bt.classList.toggle("show", window.scrollY > 700);
  }
  var scrollTicking = false;
  window.addEventListener("scroll", function () {
    if (!scrollTicking) {
      scrollTicking = true;
      window.requestAnimationFrame(function () { onScroll(); scrollTicking = false; });
    }
  }, { passive: true });

  /* ---------- notes ---------- */
  function saveNoteNow(silent) {
    if (!noteSecId || !noteArea) return;
    var v = noteArea.value;
    if (v.trim()) state.notes[noteSecId] = noteArea.value; else delete state.notes[noteSecId];
    persist();
    updateNoteStatus();
    if (!silent) toast("笔记已保存");
  }
  var noteDebounce = null;
  function bindNotes() {
    if (!noteArea) return;
    noteArea.addEventListener("input", function () {
      if (!noteSecId) return;
      clearTimeout(noteDebounce);
      if (saveIndicator) saveIndicator.textContent = "正在保存…";
      noteDebounce = setTimeout(function () { saveNoteNow(true); }, 260);
    });
    noteArea.addEventListener("focus", function () { noteSecId = noteSecId || currentSecId; });
    noteArea.addEventListener("blur", function () { saveNoteNow(true); });
    noteArea.addEventListener("keydown", function (ev) {
      // Ctrl/Cmd + Enter = 保存并跳到下一节
      if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") {
        ev.preventDefault(); saveNoteNow(true);
        var idx = sections.findIndex(function (s) { return s.id === noteSecId; });
        if (idx >= 0 && idx + 1 < sections.length) {
          sections[idx + 1].el.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      }
    });
    var clearBtn = $("#clearNoteBtn");
    if (clearBtn) clearBtn.addEventListener("click", function () {
      if (!noteSecId) return;
      if (!noteArea.value.trim()) { toast("当前小节还没有笔记"); return; }
      if (window.confirm("确定清空当前小节的笔记吗？此操作不可恢复。")) {
        noteArea.value = ""; saveNoteNow(true); toast("已清空当前小节笔记");
      }
    });
    var saveBtn = $("#saveNoteBtn");
    if (saveBtn) saveBtn.addEventListener("click", function () { saveNoteNow(false); });
    var exportBtn = $("#exportNotesBtn");
    if (exportBtn) exportBtn.addEventListener("click", exportNotesMarkdown);
    var backupBtn = $("#backupBtn");
    if (backupBtn) backupBtn.addEventListener("click", backupJson);
    var restoreInput = $("#restoreInput");
    if (restoreInput) restoreInput.addEventListener("change", restoreJson);
  }

  function downloadBlob(filename, text, mime) {
    var blob = new Blob([text], { type: (mime || "text/plain") + ";charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 600);
  }
  function dateTag() {
    var d = new Date();
    var p = function (n) { return String(n).padStart(2, "0"); };
    return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate()) + "_" + p(d.getHours()) + p(d.getMinutes());
  }
  function exportNotesMarkdown() {
    saveNoteNow(true);
    var lines = ["# 软件工程期末复习 · 我的笔记", "", "> 导出时间：" + new Date().toLocaleString("zh-CN"), "> 来源：软件工程期末复习工作台", ""];
    var count = 0;
    chapters.forEach(function (ch) {
      var chLines = [];
      ch.secs.forEach(function (sec) {
        var n = state.notes[sec.id];
        if (n && n.trim()) { chLines.push("## " + sec.title, "", n.trim(), ""); count++; }
      });
      if (chLines.length) lines.push("# " + ch.title, ""); lines = lines.concat(chLines);
    });
    var outline = outlineReport();
    if (!count && !outline.checked) { toast("还没有任何笔记或勾选，先在右侧写一点吧"); return; }
    if (outline.total) {
      lines.push("---", "", "# 附录：提纲复习清单完成情况", "", "> 已勾选 " + outline.checked + " / " + outline.total + " 条；未勾选 " + (outline.total - outline.checked) + " 条。", "");
      outline.groups.forEach(function (g) {
        lines.push("## " + g.sec + "（" + g.done + " / " + g.items.length + "）", "");
        g.items.forEach(function (it) { lines.push("- [" + (it.checked ? "x" : " ") + "] " + it.label); });
        lines.push("");
      });
    }
    var stamp = dateTag();
    lines.push("---", "", "生成时间：" + new Date().toLocaleString("zh-CN"));
    downloadBlob("软件工程_我的复习笔记_" + stamp + ".md", lines.join("\n"), "text/markdown");
    var msg = "已导出 " + count + " 节笔记";
    if (outline.total) msg += " + 提纲清单 " + outline.checked + "/" + outline.total;
    toast(msg + "（.md）");
  }
  function backupJson() {
    saveNoteNow(true);
    var payload = { app: "se-review-workbench", version: 2, exportedAt: new Date().toISOString(), notes: state.notes, done: state.done, outline: state.outline || {} };
    downloadBlob("软件工程_复习工作台备份_" + dateTag() + ".json", JSON.stringify(payload, null, 2), "application/json");
    toast("已备份笔记、已掌握与提纲清单（.json）");
  }
  function restoreJson(ev) {
    var file = ev.target.files && ev.target.files[0];
    if (!file) return;
    var reader = new FileReader();
    reader.onload = function () {
      try {
        var obj = JSON.parse(String(reader.result));
        if (!obj || typeof obj.notes !== "object") throw new Error("bad");
        if (!window.confirm("恢复备份将用文件中的笔记与进度覆盖当前内容（备份含提纲清单勾选时一并恢复），继续吗？")) return;
        state.notes = obj.notes || {};
        state.done = obj.done || {};
        if (obj.outline && typeof obj.outline === "object") state.outline = obj.outline;
        persist(true); refreshAfterRestore();
        toast("已恢复备份");
      } catch (e) { toast("备份文件无法识别"); }
      ev.target.value = "";
    };
    reader.readAsText(file, "utf-8");
  }
  function refreshAfterRestore() {
    updateProgress();
    updateOutlineUI();
    if (currentSecId) {
      var sec = sections.find(function (s) { return s.id === currentSecId; });
      if (sec) loadNoteFor(sec);
    }
  }

  /* ---------- outline checklist (第 7 部分：提纲复习清单) ---------- */
  var outlineFilter = "all";
  function outlineItems() { return $$(".ol-check", article); }
  function updateOutlineUI() {
    var checks = outlineItems();
    if (!checks.length) return;
    var total = checks.length, checked = 0;
    checks.forEach(function (btn) {
      var on = !!state.outline[btn.dataset.olId];
      btn.setAttribute("aria-checked", on ? "true" : "false");
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      var row = btn.closest ? btn.closest("tr") : null;
      if (row) row.classList.toggle("is-checked", on);
      if (on) checked++;
    });
    $$("[data-ol-progress]", article).forEach(function (el) {
      var key = el.dataset.olProgress;
      var all = checks.filter(function (b) { return b.dataset.olCh === key; });
      var done = all.filter(function (b) { return !!state.outline[b.dataset.olId]; }).length;
      el.textContent = done + " / " + all.length;
    });
    var pct = total ? Math.round(checked / total * 100) : 0;
    var fill = $("#olProgressFill"); if (fill) fill.style.width = pct + "%";
    var bar = $("#olProgressBar"); if (bar) bar.setAttribute("aria-valuenow", String(checked));
    var txt = $("#olProgressText"); if (txt) txt.textContent = "已勾 " + checked + " / " + total + " 条";
    var visible = 0;
    $$(".ol-row", article).forEach(function (row) {
      var on = !!state.outline[row.dataset.olId];
      var show = outlineFilter === "all" || (outlineFilter === "must" && Number(row.dataset.priority) === 3) || (outlineFilter === "todo" && !on);
      row.classList.toggle("is-hidden", !show);
      if (show) visible++;
    });
    $$(".ol-chapter", article).forEach(function (sec) {
      var rows = $$(".ol-row", sec);
      var any = rows.some(function (r) { return !r.classList.contains("is-hidden"); });
      var empty = $(".ol-empty", sec);
      if (!any) {
        if (!empty) {
          empty = document.createElement("p"); empty.className = "ol-empty";
          empty.textContent = "当前筛选下，本章没有可显示的条目。";
          var wrap = $(".ol-table-wrap", sec);
          if (wrap && wrap.parentNode) wrap.parentNode.insertBefore(empty, wrap.nextSibling);
        }
      } else if (empty) { empty.remove(); }
    });
    var vc = $("#olVisibleCount"); if (vc) vc.textContent = "显示 " + visible + " / " + total + " 条";
    $$(".ol-filter", article).forEach(function (b) {
      var active = b.dataset.olFilter === outlineFilter;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }
  function outlineReport() {
    var checks = outlineItems();
    var groups = [], map = {};
    var checked = 0;
    checks.forEach(function (b) {
      var on = !!state.outline[b.dataset.olId]; if (on) checked++;
      var key = b.dataset.olCh;
      if (!map[key]) { map[key] = { sec: b.dataset.olSec || key, done: 0, items: [] }; groups.push(map[key]); }
      map[key].items.push({ label: b.dataset.olLabel || b.dataset.olId, checked: on });
      if (on) map[key].done++;
    });
    return { checked: checked, total: checks.length, groups: groups };
  }
  function bindOutline() {
    var checks = outlineItems();
    if (!checks.length) return;
    checks.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var id = btn.dataset.olId;
        if (state.outline[id]) delete state.outline[id]; else state.outline[id] = true;
        persist();
        updateOutlineUI();
      });
    });
    $$(".ol-filter", article).forEach(function (btn) {
      btn.addEventListener("click", function () { outlineFilter = btn.dataset.olFilter || "all"; updateOutlineUI(); });
    });
    var reset = $("#olReset");
    if (reset) reset.addEventListener("click", function () {
      var n = Object.keys(state.outline || {}).length;
      if (!n) { toast("还没有勾选任何清单条目"); return; }
      if (!window.confirm("确定清空全部 " + n + " 条提纲清单勾选吗？笔记不会被清空。")) return;
      state.outline = {}; persist(true); updateOutlineUI(); toast("已重置提纲清单勾选（笔记保留）");
    });
    updateOutlineUI();
  }

  /* ---------- slides ---------- */
  function resolveDeck(id) { return DECKS[id] || null; }
  function slideSrc(deckId, n) {
    return IMG_BASE + encodeURIComponent(deckId) + "/" + String(n).padStart(3, "0") + ".jpg";
  }
  function showSlide(deckId, n, opts) {
    opts = opts || {};
    var d = resolveDeck(deckId);
    if (!d) { toast("找不到课件 " + deckId); return; }
    n = Math.max(1, Math.min(Number(n) || 1, d.slides || 1));
    activeDeckId = deckId; activeSlideNo = n;
    state.lastSlide = { deck: deckId, slide: n };
    state.recent = [deckId + "#" + n].concat((state.recent || []).filter(function (x) { return x !== deckId + "#" + n; })).slice(0, 8);
    persist();
    if (slideEmpty) slideEmpty.style.display = "none";
    if (slideStage) slideStage.style.display = "block";
    if (slideNav) slideNav.style.display = "flex";
    if (slideImg) {
      slideImg.style.display = "block";
      slideImg.alt = d.title + " 第 " + n + " 页";
      slideImg.onerror = function () {
        slideImg.style.display = "none";
        if (slideEmpty) {
          slideEmpty.style.display = "flex";
          slideEmpty.innerHTML = '<div><span class="big">🖼</span>本页图片尚未收录。<br>可点击下方按钮打开原 PPT。</div>';
        }
      };
      slideImg.src = slideSrc(deckId, n);
    }
    if (slideDeck) slideDeck.textContent = deckId + " · " + d.title + " · " + (d.group || "");
    if (slideTitle) slideTitle.textContent = (d.titles && d.titles[n - 1]) ? d.titles[n - 1] : ("第 " + n + " 页");
    if (slideCite) slideCite.textContent = deckId + " · P" + n + " / 共 " + d.slides + " 页";
    if (slidePos) slidePos.textContent = n + " / " + d.slides;
    if (prevBtn) prevBtn.disabled = n <= 1;
    if (nextBtn) nextBtn.disabled = n >= d.slides;
    var pptRel = PPT_BASE + (d.group || "") + "/" + d.file;
    var pptAbs;
    try { pptAbs = new URL(pptRel, location.href).href; } catch (e) { pptAbs = pptRel; }
    var shortPptAbs = "";
    try { shortPptAbs = new URL((d.group || "") + "/" + d.file, SHORT_PPT_BASE).href; } catch (e) { shortPptAbs = ""; }
    var isFile = location.protocol === "file:";
    currentPptPath = isFile ? decodeURIComponent(pptAbs.replace(/^file:\/\//, "")).replace(/^\/+/, "").replace(/\//g, "\\") : "";
    if (openPpt) {
      if (isFile) {
        // 用 D:\SWPPT 这个短路径目录联接（junction）指向 02_课件 原目录：
        // ms-powerpoint 走 file URL 时，中文路径 URL 编码后会超过 PowerPoint 的 259 字符上限；
        // 短别名打开的是同一份原文件，不产生下载副本。
        openPpt.href = "ms-powerpoint:ofe|u|" + (shortPptAbs || pptAbs);
        openPpt.target = "_self";
        openPpt.title = "用本机 PowerPoint 直接打开原文件（短路径别名，不下载副本）：" + d.file;
      } else {
        openPpt.href = pptAbs;
        openPpt.target = "_blank";
        openPpt.title = "打开课件：" + d.file;
      }
    }
    if (openPptFolder) {
      openPptFolder.href = isFile && shortPptAbs ? shortPptAbs.replace(/[^/]+$/, "") : (isFile ? pptAbs.replace(/[^/]+$/, "") : pptRel);
      openPptFolder.target = "_blank";
    }
    $$(".cite.active").forEach(function (c) { c.classList.remove("active"); });
    $$('.cite[data-deck="' + deckId + '"][data-slide="' + n + '"]').forEach(function (c) { c.classList.add("active"); });
    renderRecent();
    if (opts.openPanel) {
      setPanelVisible(true);
      setActiveTab("slide");
    }
    if (opts.scrollPanel && studyPanel) {
      // no-op: keep article scroll position
    }
  }
  function stepSlide(delta) {
    if (!activeDeckId) return;
    showSlide(activeDeckId, activeSlideNo + delta);
  }
  function renderRecent() {
    if (!recentList) return;
    recentList.innerHTML = "";
    (state.recent || []).forEach(function (item) {
      var parts = item.split("#"); var id = parts[0], n = Number(parts[1]);
      var d = resolveDeck(id); if (!d) return;
      var b = document.createElement("button");
      b.type = "button"; b.className = "slide-recent-item";
      b.textContent = id + "·P" + n;
      b.title = d.title + " 第 " + n + " 页";
      b.addEventListener("click", function () { showSlide(id, n); });
      recentList.appendChild(b);
    });
  }
  function openLightbox() {
    if (!slideImg || !slideImg.src) return;
    lightboxMode = "slide";
    var lbImg = $("#lightboxImg");
    if (lbImg) lbImg.src = slideImg.src;
    if ($("#lightboxCaption")) $("#lightboxCaption").textContent = (activeDeckId || "") + " · P" + activeSlideNo + (slideTitle ? " · " + slideTitle.textContent : "");
    if ($("#lightboxPrev")) $("#lightboxPrev").style.display = "";
    if ($("#lightboxNext")) $("#lightboxNext").style.display = "";
    lightbox.classList.add("open");
    lightbox.setAttribute("aria-hidden", "false");
  }
  function openImageLightbox(src, caption) {
    if (!src) return;
    lightboxMode = "image";
    var lbImg = $("#lightboxImg");
    if (lbImg) lbImg.src = src;
    if ($("#lightboxCaption")) $("#lightboxCaption").textContent = caption || "";
    if ($("#lightboxPrev")) $("#lightboxPrev").style.display = "none";
    if ($("#lightboxNext")) $("#lightboxNext").style.display = "none";
    lightbox.classList.add("open");
    lightbox.setAttribute("aria-hidden", "false");
  }
  function closeLightbox() {
    lightbox.classList.remove("open"); lightbox.setAttribute("aria-hidden", "true");
  }

  /* ---------- panel ---------- */
  var activeTab = "notes";
  function setActiveTab(tab) {
    activeTab = tab;
    $$(".panel-tab").forEach(function (b) { b.classList.toggle("active", b.dataset.tab === tab); });
    $$(".panel-body").forEach(function (p) { p.classList.toggle("active", p.dataset.body === tab); });
    var pt = $("#panelToggle");
    if (pt) pt.classList.toggle("on", !body.classList.contains("panel-hidden") || (studyPanel && studyPanel.classList.contains("open")));
  }
  function isMobile() { return window.innerWidth <= 1120; }
  function setPanelVisible(show) {
    if (isMobile()) {
      if (studyPanel) studyPanel.classList.toggle("open", show);
      if (backdrop) backdrop.classList.toggle("open", show);
      if ($("#panelToggle")) $("#panelToggle").classList.toggle("on", show);
    } else {
      body.classList.toggle("panel-hidden", !show);
      state.panelHidden = !show; persist();
      if ($("#panelToggle")) $("#panelToggle").classList.toggle("on", show);
    }
  }
  function panelIsOpen() {
    if (isMobile()) return !!(studyPanel && studyPanel.classList.contains("open"));
    return !body.classList.contains("panel-hidden");
  }
  function togglePanel() {
    setPanelVisible(!panelIsOpen());
    if (panelIsOpen()) setActiveTab(activeTab);
  }
  function closeSidebarMobile() { sidebar.classList.remove("open"); if (backdrop) backdrop.classList.remove("open"); }
  function toggleSidebarMobile() {
    sidebar.classList.toggle("open");
    if (backdrop) backdrop.classList.toggle("open", sidebar.classList.contains("open"));
  }

  /* ---------- citations ---------- */
  function bindCitations() {
    document.addEventListener("click", function (ev) {
      var c = ev.target.closest ? ev.target.closest(".cite") : null;
      if (!c) return;
      ev.preventDefault();
      var deck = c.dataset.deck, n = Number(c.dataset.slide);
      showSlide(deck, n, { openPanel: true });
      if (isMobile()) { /* panel opens over content */ }
    });
  }

  /* ---------- search ---------- */
  var searchIndex = [];
  function buildSearchIndex() {
    searchIndex = [];
    sections.forEach(function (sec) {
      var h2 = sec.h2;
      var nodes = Array.prototype.slice.call(sec.el.children).filter(function (el) {
        return el !== h2 && !(el.classList && (el.classList.contains("sec-ref") || el.classList.contains("source-footer")));
      });
      var text = nodes.map(function (n) { return (n.textContent || "").replace(/\s+/g, " ").trim(); }).join(" ");
      searchIndex.push({ id: sec.id, title: sec.title, path: sec.chapterTitle, text: text, level: 2 });
      nodes.forEach(function (node) {
        if (node.matches && (node.matches("h3") || node.matches("h4"))) {
          var subNodes = [];
          var e2 = node.nextElementSibling;
          while (e2 && !(e2.matches && (e2.matches("h2") || e2.matches("h3") || e2.matches("h4")))) {
            subNodes.push(e2); e2 = e2.nextElementSibling;
          }
          var subText = subNodes.map(function (n) { return (n.textContent || "").replace(/\s+/g, " ").trim(); }).join(" ");
          if (node.id) searchIndex.push({ id: node.id, title: stripNodes(node), path: sec.chapterTitle + " › " + sec.title, text: subText, level: node.tagName === "H3" ? 3 : 4 });
        }
      });
    });
  }
  function highlightSnippet(text, terms) {
    var lower = text.toLowerCase();
    var idx = -1;
    for (var i = 0; i < terms.length; i++) { var p = lower.indexOf(terms[i]); if (p >= 0 && (idx < 0 || p < idx)) idx = p; }
    if (idx < 0) idx = 0;
    var start = Math.max(0, idx - 38), end = Math.min(text.length, idx + 110);
    var snippet = (start > 0 ? "…" : "") + text.slice(start, end) + (end < text.length ? "…" : "");
    var safe = esc(snippet);
    terms.forEach(function (t) {
      if (!t) return;
      try { safe = safe.replace(new RegExp("(" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "ig"), "<mark>$1</mark>"); } catch (e) {}
    });
    return safe;
  }
  var searchHits = [];
  var searchCursor = -1;
  function runSearch() {
    var q = (searchInput.value || "").trim().toLowerCase();
    if (!q) { searchResults.classList.remove("show"); searchResults.innerHTML = ""; searchHits = []; return; }
    var terms = q.split(/\s+/).filter(Boolean);
    searchHits = searchIndex.filter(function (item) {
      var hay = (item.title + " " + item.path + " " + item.text).toLowerCase();
      return terms.every(function (t) { return hay.indexOf(t) >= 0; });
    }).sort(function (a, b) {
      var at = a.title.toLowerCase().indexOf(terms[0]) >= 0 ? 0 : 1;
      var bt = b.title.toLowerCase().indexOf(terms[0]) >= 0 ? 0 : 1;
      if (at !== bt) return at - bt;
      return a.level - b.level;
    }).slice(0, 12);
    searchCursor = -1;
    if (!searchHits.length) {
      searchResults.innerHTML = '<div class="empty">没有找到。试试更短的关键词，如“用例”“等价类”“瀑布”。</div>';
    } else {
      searchResults.innerHTML = searchHits.map(function (h, i) {
        return '<button type="button" class="search-hit" data-i="' + i + '"><div><span class="hit-title">' + esc(h.title) + '</span><span class="hit-path">' + esc(h.path) + '</span></div><div class="hit-snip">' + highlightSnippet(h.text || h.title, terms) + '</div></button>';
      }).join("");
    }
    searchResults.classList.add("show");
  }
  function jumpSearch(i) {
    var hit = searchHits[i]; if (!hit) return;
    var target = document.getElementById(hit.id);
    if (!target) return;
    searchResults.classList.remove("show");
    searchInput.blur();
    target.scrollIntoView({ behavior: "auto", block: "start" });
    history.replaceState(null, "", "#" + hit.id);
    target.classList.remove("flash"); void target.offsetWidth; target.classList.add("flash");
    setTimeout(function () { target.classList.remove("flash"); }, 1900);
  }
  function bindSearch() {
    if (!searchInput) return;
    searchInput.addEventListener("input", runSearch);
    searchInput.addEventListener("focus", function () { if (searchInput.value.trim()) runSearch(); });
    searchInput.addEventListener("keydown", function (ev) {
      if (ev.key === "ArrowDown") { ev.preventDefault(); searchCursor = Math.min(searchHits.length - 1, searchCursor + 1); syncSearchCursor(); }
      else if (ev.key === "ArrowUp") { ev.preventDefault(); searchCursor = Math.max(0, searchCursor - 1); syncSearchCursor(); }
      else if (ev.key === "Enter") { ev.preventDefault(); jumpSearch(searchCursor >= 0 ? searchCursor : 0); }
      else if (ev.key === "Escape") { searchResults.classList.remove("show"); searchInput.blur(); }
    });
    searchResults.addEventListener("click", function (ev) {
      var hit = ev.target.closest ? ev.target.closest(".search-hit") : null;
      if (hit) jumpSearch(Number(hit.dataset.i));
    });
    document.addEventListener("click", function (ev) {
      if (!ev.target.closest || !ev.target.closest(".search-box")) searchResults.classList.remove("show");
    });
  }
  function syncSearchCursor() {
    $$(".search-hit", searchResults).forEach(function (el, i) { el.classList.toggle("active", i === searchCursor); });
    var active = $(".search-hit.active", searchResults); if (active) active.scrollIntoView({ block: "nearest" });
  }

  /* ---------- theme & misc ---------- */
  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme === "dark" ? "dark" : "light");
    var b = $("#themeBtn");
    if (b) b.textContent = state.theme === "dark" ? "☀ 浅色" : "☾ 深色";
    persist();
  }
  function bindGlobal() {
    var themeBtn = $("#themeBtn");
    if (themeBtn) themeBtn.addEventListener("click", function () { state.theme = state.theme === "dark" ? "light" : "dark"; applyTheme(); });
    var printBtn = $("#printBtn");
    if (printBtn) printBtn.addEventListener("click", function () { window.print(); });
    var panelToggle = $("#panelToggle");
    if (panelToggle) panelToggle.addEventListener("click", togglePanel);
    var panelClose = $("#panelClose");
    if (panelClose) panelClose.addEventListener("click", function () { setPanelVisible(false); });
    if (backdrop) backdrop.addEventListener("click", function () { setPanelVisible(false); closeSidebarMobile(); });
    var menuBtn = $("#menuBtn");
    if (menuBtn) menuBtn.addEventListener("click", toggleSidebarMobile);
    var bt = $("#backTop");
    if (bt) bt.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });
    $$(".panel-tab").forEach(function (b) { b.addEventListener("click", function () { setActiveTab(b.dataset.tab); }); });
    if (prevBtn) prevBtn.addEventListener("click", function () { stepSlide(-1); });
    if (nextBtn) nextBtn.addEventListener("click", function () { stepSlide(1); });
    if (slideImg) slideImg.addEventListener("click", openLightbox);
    document.addEventListener("click", function (ev) {
      var fig = ev.target.closest ? ev.target.closest("figure.fig.diagram") : null;
      if (!fig || (ev.target.closest && ev.target.closest("a, button, .cite"))) return;
      openImageLightbox(fig.getAttribute("data-svg"), fig.getAttribute("data-caption") || "");
    });
    if (copyPptPath) copyPptPath.addEventListener("click", function () {
      if (!currentPptPath) { toast("先点一个出处，选中课件后再复制路径"); return; }
      copyPlainText(currentPptPath, "已复制 PPT 本地路径；在 PowerPoint / WPS 中 Ctrl+O 粘贴即可打开原文件");
    });
    var lbClose = $("#lightboxClose"); if (lbClose) lbClose.addEventListener("click", closeLightbox);
    var lbPrev = $("#lightboxPrev"); if (lbPrev) lbPrev.addEventListener("click", function () { stepSlide(-1); openLightbox(); });
    var lbNext = $("#lightboxNext"); if (lbNext) lbNext.addEventListener("click", function () { stepSlide(1); openLightbox(); });
    if (lightbox) lightbox.addEventListener("click", function (ev) { if (ev.target === lightbox) closeLightbox(); });
    document.addEventListener("keydown", function (ev) {
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") { ev.preventDefault(); searchInput.focus(); searchInput.select(); return; }
      if (ev.key === "Escape") {
        if (lightbox.classList.contains("open")) { closeLightbox(); return; }
        if (isMobile() && panelIsOpen()) { setPanelVisible(false); return; }
        if (isMobile() && sidebar.classList.contains("open")) { closeSidebarMobile(); return; }
        searchResults.classList.remove("show");
      }
      if (lightbox.classList.contains("open")) {
        if (lightboxMode === "slide") {
          if (ev.key === "ArrowLeft") { ev.preventDefault(); stepSlide(-1); openLightbox(); }
          if (ev.key === "ArrowRight") { ev.preventDefault(); stepSlide(1); openLightbox(); }
        }
      }
    });
    window.addEventListener("resize", function () {
      if (!isMobile()) { if (studyPanel) studyPanel.classList.remove("open"); if (backdrop) backdrop.classList.remove("open"); }
    });
  }

  /* ---------- init ---------- */
  function init() {
    loadState();
    buildChapters();
    buildToc();
    buildSearchIndex();
    bindCitations();
    bindNotes();
    bindOutline();
    bindSearch();
    bindGlobal();
    applyTheme();
    // bind done buttons
    sections.forEach(function (sec) {
      if (sec.btn) sec.btn.addEventListener("click", function (ev) { ev.stopPropagation(); toggleDone(sec); });
    });
    updateProgress();
    // desktop panel visibility
    if (!isMobile() && state.panelHidden) body.classList.add("panel-hidden");
    setActiveTab("notes");
    var last = state.lastSlide;
    if (last && resolveDeck(last.deck)) {
      showSlide(last.deck, last.slide);
      if ($("#slideEmpty")) $("#slideEmpty").style.display = "none";
    } else {
      if (slideStage) slideStage.style.display = "none";
      if (slideNav) slideNav.style.display = "none";
    }
    var first = sections[0];
    if (location.hash) {
      var t = document.getElementById(location.hash.slice(1));
      if (t) { setTimeout(function () { t.scrollIntoView(); }, 120); }
    }
    setTimeout(onScroll, 80);
    if (!storageOK) {
      var tip = $("#storageWarning");
      if (tip) tip.style.display = "block";
      if (saveIndicator) saveIndicator.textContent = "本地保存不可用";
    }
    // dynamic filter for appendix ref table (optional)
    var refSearch = $("#refSearch");
    if (refSearch) {
      var rows = $$("#refTable tbody tr");
      var update = function () {
        var q = refSearch.value.trim().toLowerCase();
        var deckSel = ($("#refDeck") && $("#refDeck").value) || "";
        var count = 0;
        rows.forEach(function (r) {
          var ok = (!q || (r.textContent || "").toLowerCase().indexOf(q) >= 0) && (!deckSel || r.dataset.deck === deckSel);
          r.style.display = ok ? "" : "none"; if (ok) count++;
        });
        if ($("#refCount")) $("#refCount").textContent = "显示 " + count + " / " + rows.length + " 条引用";
      };
      refSearch.addEventListener("input", update);
      if ($("#refDeck")) $("#refDeck").addEventListener("change", update);
      update();
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
