#!/usr/bin/env python3
"""make.py APP_CLONE:COMMIT:VERSION [KOVAN_CLONE:COMMIT:VERSION] : the documentation of Kovan-Z / Hive-Z and KOVAN as web pages.

The words live in the two repositories alone, as Markdown; here is only their dress. docs/pages.json of a repository names its pages in
the order of the menu, docs/graph.json what belongs together. Needs markdown-it-py. The pages load nothing from elsewhere and count nobody.
"""
import functools
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

import graph

HERE = Path(__file__).parent
OUT = HERE.parent / "kovan-z"
KEPT = {"gizlilik.html"}   # linked from the stores; privacy.py makes it
ALLOWED = {"details", "summary", "br", "kbd"}
e = html.escape

SAY = {
    "tr": dict(name="Kovan-Z", search="Belgelerde ara", none="Bir şey bulunamadı.", here="Bu sayfada", menu="İçindekiler", other="English", prev="Önceki", next="Sonraki",
               source="Bu sayfanın metni GitHub'da", missing="Bu sayfanın Türkçesi hazırlanıyor. Şimdilik İngilizcesini okuyorsunuz.", english="Bu sayfa KOVAN'ı geliştirenler içindir ve yalnızca İngilizcedir; neredeyse her gün değişir.", skip="İçeriğe geç", map="Harita",
               hero="Ajanlarınız, bir kovan, cebinizde.", computer="Bu bilgisayarda kullanın", phone="Telefonunuzu bağlayın", code="GitHub'daki kod", look="Uygulamaya bir bakış", sample="Görüntüler örnek kovandan.", privacy="Gizlilik",
               lead="Bilgisayarınızda çalışan Claude Code, Codex ve öteki ajanlara telefonunuzdan bakın, yazın, izin verin ya da reddedin. Açık kaynak; hesap yok, arada bizim sunucumuz yok.",
               books={"app": ("Telefon uygulaması", "Kovan-Z'yi kurun, eşleştirin, kullanın."), "kovan": ("KOVAN", "Bilgisayardaki taraf: ajanların çalıştığı kovan.")},
               groups={"app": "Telefon uygulaması", "begin": "Başlarken", "everyday": "Her gün", "ideas": "Kavramlar", "reference": "Başvuru", "project": "KOVAN'ı geliştirenler için"},
               shots=("Kovan: kim sizi bekliyor, bir bakışta", "Soru: komutun tamamı, İzin ver ve Reddet", "Terminal: canlı ve kendi renkleriyle", "Eşleştirme: iki ekranda aynı altı rakam")),
    "en": dict(name="Hive-Z", search="Search the pages", none="Nothing found.", here="On this page", menu="Contents", other="Türkçe", prev="Before", next="Next",
               source="The text of this page on GitHub", missing="", skip="Go to the text", map="Map",
               hero="Your agents, one hive, in your pocket.", computer="Use it on this computer", phone="Connect your phone", code="The code on GitHub", look="A look at the app", sample="Pictures from the sample hive.", privacy="Privacy",
               lead="Look at Claude Code, Codex and your other agents from your phone, write to them, allow or deny. Open source; no account, and no server of ours in between.",
               books={"app": ("The phone app", "Set Hive-Z up, pair it, use it."), "kovan": ("KOVAN", "The side on your computer: the hive in which the agents work.")},
               groups={"app": "The phone app", "begin": "Begin", "everyday": "Every day", "ideas": "Ideas", "reference": "Reference", "project": "For those who build KOVAN"},
               shots=("The hive: who waits for you, in one look", "The question: the whole command, Allow and Deny", "The terminal: live and in its own colours", "Pairing: the same six digits on both screens")),
}
# Until the app's repository has a docs/pages.json of its own.
APP_PAGES = [
    ("start", "bee", "docs/start.md", "docs/tr/start.md", "Start", "From nothing to the first bee, in ten minutes", "Başlangıç", "Sıfırdan ilk arıya, on dakikada"),
    ("pairing", "key", "docs/pairing.md", "docs/tr/pairing.md", "Pairing", "How your phone and your computer learn to trust each other", "Eşleştirme", "Telefonunuz ile bilgisayarınız birbirini nasıl tanır"),
    ("mac", "laptop", "docs/run-on-mac.md", "docs/tr/run-on-mac.md", "On a Mac", "Keep the small server running every day", "Mac'te", "Küçük sunucu her gün çalışsın"),
    ("linux", "terminal", "docs/run-on-linux.md", "docs/tr/run-on-linux.md", "On Linux", "A service that begins with the computer", "Linux'ta", "Bilgisayarla birlikte başlayan hizmet"),
    ("troubleshooting", "lamp", "docs/troubleshooting.md", "docs/tr/troubleshooting.md", "Troubleshooting", "Find what you see, do what stands beside it", "Sorun giderme", "Gördüğünüz iletiyi bulun, yanındakini yapın"),
    ("privacy", "shield", "docs/privacy.md", "docs/privacy.md", "Privacy", "We receive nothing from the app", "Gizlilik", "Uygulamadan bize hiçbir şey gelmez"),
    ("develop", "tools", "docs/develop.md", "docs/tr/develop.md", "Build it yourself", "The app on your own phone, out of the source", "Kendiniz derleyin", "Uygulama, kaynağından kendi telefonunuza"),
]
SIGNS = {
    "bee": '<path d="M12 8c2.8 0 5 2.4 5 5.500S14.800 20 12 20s-5-3.400-5-6.500S9.200 8 12 8zM7.500 12h9M7.500 16h9M9 8 7 5M15 8l2-3M7 11C4 11 2.500 9 3 7.500S7 7 8.500 9M17 11c3 0 4.500-2 4-3.500S17 7 15.500 9"/>',
    "key": '<circle cx="8" cy="15" r="4"/><path d="m11 12 8-8M16 7l3 3M14 9l2 2"/>', "laptop": '<rect x="5" y="5" width="14" height="10" rx="1.500"/><path d="M3 19h18"/>',
    "terminal": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m7 9 3 3-3 3M13 15h4"/>', "lamp": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.500 10.900c.6.500 1 1.200 1 2.100h5c0-.9.4-1.600 1-2.100A6 6 0 0 0 12 3z"/>',
    "shield": '<path d="M12 3 5 6v5c0 4.500 3 8.500 7 10 4-1.500 7-5.500 7-10V6zM9 12l2 2 4-4"/>', "tools": '<path d="M14 6a4 4 0 0 0 5 5l-9 9a2 2 0 0 1-3-3l9-9M5 5l4 4"/>',
    "comb": '<path d="m12 3 7.800 4.500v9L12 21l-7.800-4.500v-9zM12 8.500l3 1.750v3.500l-3 1.750-3-1.750v-3.500z"/>', "map": '<circle cx="6" cy="6" r="2.500"/><circle cx="18" cy="9" r="2.500"/><circle cx="9" cy="18" r="2.500"/><path d="m8.400 6.600 7.200 1.800M6.700 8.400l1.600 7.200M16.200 10.800l-5.400 5.500"/>',
}
GROUP_SIGN = {"begin": "bee", "everyday": "laptop", "ideas": "comb", "reference": "terminal", "project": "tools"}
faults: list[str] = []


def sign(name: str) -> str:
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{SIGNS[name]}</svg>'


class Book:
    """One repository: its pages, its map, and where they stand on the web."""

    def __init__(self, key: str, where: str, repo: str, folder: str, licence: str):
        self.clone, commit, self.version = where.rsplit(":", 2)
        self.key, self.repo, self.folder, self.licence = key, repo, folder, licence
        self.commit = subprocess.run(["git", "-C", self.clone, "rev-parse", commit], capture_output=True, text=True, check=True).stdout.strip()
        listed = self.show("docs/pages.json")
        self.pages = {}
        if listed:
            for p in json.loads(listed):
                if "en" not in p:
                    faults.append(f"{key}: no text yet for {p['id']}")
                    continue
                tr = p.get("tr", {})
                self.pages[p["id"]] = dict(group=p.get("group", "begin"), sign=p.get("sign") or GROUP_SIGN.get(p.get("group"), "comb"), file={"en": p["en"]["file"], "tr": tr.get("file")},
                                           title={"en": p["en"]["title"], "tr": tr.get("title") or p["en"]["title"]}, line={"en": p["en"].get("line", ""), "tr": tr.get("line", "")})
        else:
            for i, s, en, tr, t, l, tt, tl in APP_PAGES:
                self.pages[i] = dict(group="app", sign=s, file={"en": en, "tr": tr}, title={"en": t, "tr": tt}, line={"en": l, "tr": tl})
        for i in [i for i, p in self.pages.items() if self.show(p["file"]["en"]) is None]:
            faults.append(f"{key}: no text yet for {i}")
            del self.pages[i]
        self.by_file = {f: i for i, p in self.pages.items() for f in p["file"].values() if f}
        found = self.show("docs/graph.json")
        self.map = json.loads(found) if found else None
        if self.map:
            faults.extend(f"{key} map: {x}" for x in graph.check(self.map))

    def show(self, path: str) -> bytes | None:
        done = subprocess.run(["git", "-C", self.clone, "show", f"{self.commit}:{path}"], capture_output=True)
        return done.stdout if done.returncode == 0 else None

    def has(self, path: str) -> bool:
        return subprocess.run(["git", "-C", self.clone, "cat-file", "-e", f"{self.commit}:{path}"], capture_output=True).returncode == 0

    def web(self, page: str) -> str:
        return f"{self.folder}{page.replace('/', '-').lower()}.html"


books: dict[str, Book] = {}


def slug(text: str, seen: dict) -> str:
    """The anchor that GitHub gives a heading, so that every link of the texts goes on working."""
    # The small letter of a Turkish "İ" is two signs, and the second one stays.
    name = re.sub(r"[^\w\- \u0300-\u036f]", "", text.strip().lower()).replace(" ", "-")
    seen[name] = seen.get(name, -1) + 1
    return name if seen[name] == 0 else f"{name}-{seen[name]}"


def plain(token) -> str:
    return "".join(t.content if t.type in ("text", "code_inline") else " " if t.type == "softbreak" else "" for t in token.children or [])


def words_of(book: Book, page: str, language: str) -> tuple[str, str, bool]:
    """The text, where it comes from, and whether it is in the language that was asked for."""
    files = book.pages[page]["file"]
    raw = book.show(files[language]) if files[language] else None
    path, own = (files[language], True) if raw is not None else (files["en"], False)
    text = (raw if own else book.show(path)).decode()
    if book.key == "app" and page == "privacy":
        first, second = re.split(r"^# Gizlilik$", text, maxsplit=1, flags=re.M)
        text = "# Gizlilik" + second if language == "tr" else first
    text = re.sub(r"<!--.*?-->\n?", "", text, flags=re.S)
    # The way to the other language stands in the head of the page, the map on a page of its own.
    text = re.sub(r"^\[(Türkçe|English)\]\([^)]*\)(?: · )?", "", text, count=1, flags=re.M)
    if book.map and "wiki" in page:
        text = re.sub(r"^```mermaid\n.*?^```$", f"[{SAY[language]['map']}](map:)", text, flags=re.S | re.M)
    return text, path, own


@functools.cache
def anchors(book: Book, page: str, language: str) -> tuple[str, ...]:
    seen: dict = {}
    tokens = MarkdownIt("commonmark").parse(words_of(book, page, language)[0])
    return tuple(slug(plain(tokens[n + 1]), seen) for n, t in enumerate(tokens) if t.type == "heading_open")


def address(book: Book, page: str, mark: str, language: str, back: str, said_in: str) -> str:
    """The page, and the heading as it is called there. An English text names the English heading also where the page is Turkish: the same
    one then. A Turkish page that has no such part yet sends the reader to the English one, where it stands."""
    to = back + book.web(page)
    if not mark: return to
    mark, here, english = unquote(mark), anchors(book, page, language), anchors(book, page, "en")
    if mark in here: return f"{to}#{mark}"
    if mark in english:
        return f"{to}#{here[english.index(mark)]}" if len(english) == len(here) else f"{back}../en/{book.web(page)}#{mark}"
    faults.append(f"{book.key}: {said_in} leads to no place: {page}#{mark} ({language})")
    return to


pictures: dict[str, bytes] = {}


def picture(book: Book, source: str, path: str, page: str, back: str) -> str:
    file = (PurePosixPath(path).parent / source).as_posix()
    while (short := re.sub(r"[^/]+/\.\./", "", file, count=1)) != file: file = short
    if (raw := book.show(file)) is None:
        faults.append(f"{book.key}: {page} shows a picture that is not there: {source}")
        return source
    pictures[name := f"{book.key}-{file.replace('/', '-')}"] = raw
    return f"{back}../look/{name}"


@functools.cache
def gone(target: str) -> bool:
    """The repository of KOVAN began anew with 0.9.0-alpha.21: its older commits, requests and issues are not in it."""
    book = books.get("kovan")
    if not book or not target.startswith(book.repo + "/"): return False
    kind, _, rest = target[len(book.repo) + 1:].partition("/")
    if kind in ("issues", "pull"): return bool(re.match(r"\d", rest))
    if kind not in ("blob", "tree", "commit") or not (found := re.match(r"[0-9a-f]{7,40}(?=/|#|$)", rest)): return False
    return subprocess.run(["git", "-C", book.clone, "merge-base", "--is-ancestor", found[0], book.commit], capture_output=True).returncode != 0


def link(book: Book, target: str, path: str, page: str, back: str, language: str) -> str:
    """To the same page on the web when there is one, else to the file on GitHub."""
    if target == "map:":
        return "map.html"
    for other in books.values():
        if target.startswith(f"{other.repo}/blob/main/"):
            rest = urlsplit(target[len(other.repo) + 11:])
            if rest.path in other.by_file:
                return address(other, other.by_file[rest.path], rest.fragment, language, back, page)
    parts = urlsplit(target)
    if parts.scheme:
        return target
    if not parts.path:
        return "#" + address(book, page, parts.fragment, language, back, page).partition("#")[2]
    whole: list[str] = []
    for part in (PurePosixPath(path).parent / parts.path).parts:
        if part == "..":
            if whole: whole.pop()
        elif part != ".": whole.append(part)
    file, mark = "/".join(whole), f"#{parts.fragment}" if parts.fragment else ""
    if file in book.by_file:
        return address(book, book.by_file[file], parts.fragment, language, back, page)
    if not book.has(file):
        faults.append(f"{book.key}: {page} leads to nothing: {target}")
    return f"{book.repo}/blob/main/{file}{mark}"


def render(book: Book, page: str, language: str, back: str):
    text, path, own = words_of(book, page, language)
    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    tokens, seen, heads, sections, title, columns, column = md.parse(text), {}, [], [], "", [], 0
    for n, t in enumerate(tokens):
        if t.type == "heading_open":
            words = plain(tokens[n + 1]); anchor = slug(words, seen); t.attrSet("id", anchor)
            title = title or words
            if t.tag in ("h2", "h3"): heads.append((t.tag, anchor, words))
            sections.append([anchor if t.tag != "h1" else "", words, ""])
        elif t.type == "thead_open": columns = []
        elif t.type == "tr_open": column = 0
        elif t.type == "th_open": columns.append(plain(tokens[n + 1]))
        elif t.type == "td_open":
            t.attrSet("data-label", columns[column] if column < len(columns) else ""); column += 1
        elif t.type == "inline":
            dropped = False
            for child in t.children:
                if child.type == "link_open" and gone(child.attrGet("href")) or child.type == "link_close" and dropped:   # the words stay
                    dropped = child.type == "link_open"
                    child.type, child.tag, child.nesting, child.content = "text", "", 0, ""
                elif child.type == "link_open": child.attrSet("href", link(book, child.attrGet("href"), path, page, back, language))
                elif child.type == "image" and not urlsplit(child.attrGet("src")).scheme: child.attrSet("src", picture(book, child.attrGet("src"), path, page, back))
                elif child.type == "image": faults.append(f"{book.key}: {page} loads a picture from outside")
            if sections and tokens[n - 1].type != "heading_open": sections[-1][2] += " " + plain(t)
        elif t.type == "fence" and sections: sections[-1][2] += " " + t.content
        for raw in [t.content] if t.type == "html_block" else [c.content for c in t.children or [] if c.type == "html_inline"]:
            for tag in re.findall(r"</?([A-Za-z][\w-]*)", raw):
                if tag.lower() not in ALLOWED: faults.append(f"{book.key}: {page} has <{tag}>")
    body = md.renderer.render(tokens, md.options, {})
    # On a phone the rows become cards; the roles keep them a table for whoever hears the page.
    body = body.replace("<table>", '<div class="table"><table role="table">').replace("</table>", "</table></div>").replace("<tr>", '<tr role="row">').replace("<td", '<td role="cell"').replace("<th>", '<th role="columnheader" scope="col">')
    body = re.sub(r'<h([23]) id="([^"]+)">(.*?)</h\1>', r'<h\1 id="\2">\3 <a class="here" href="#\2" aria-hidden="true" tabindex="-1">#</a></h\1>', body)
    return title, body, heads, sections, path, own


def grouped(book: Book) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for i, p in book.pages.items(): out.setdefault(p["group"], []).append(i)
    return out


def menu(book: Book, now: str, language: str, back: str) -> str:
    s, out = SAY[language], ""
    for b in books.values():
        name = s["books"][b.key][0]
        if b is not book:
            out += f'<a class="book" href="{back}{b.web(next(iter(b.pages))) if b.key == "app" else b.folder + "index.html"}">{sign("comb" if b.key == "kovan" else "bee")}<span>{e(name)}</span></a>'
            continue
        for group, ids in grouped(b).items():
            links = "".join(f'<a href="{back}{b.web(i)}"{" aria-current=page" if i == now else ""}>{sign(b.pages[i]["sign"]) if b.key == "app" else ""}<span>{e(b.pages[i]["title"][language])}</span></a>' for i in ids)
            if b.key == "kovan":
                out += f'<details{" open" if now in ids or now in ("index", "map") and group in ("begin", "ideas") else ""}><summary>{sign(GROUP_SIGN.get(group, "comb"))}<span>{e(s["groups"].get(group, group))}</span></summary>{links}</details>'
            else:
                out += f"<b>{e(name)}</b>{links}"
        if b.map:
            out += f'<a href="map.html"{" aria-current=page" if now == "map" else ""}>{sign("map")}<span>{s["map"]}</span></a>'
    return out


def frame(book: Book, page: str, language: str, title: str, about: str, main: str, aside: str = "") -> str:
    s, other, deep = SAY[language], "en" if language == "tr" else "tr", book.folder.count("/")
    back, top = "../" * deep, "../" * (deep + 1)
    file = f"{book.folder}{page}.html" if page in ("index", "map") else book.web(page)
    front = page == "index" and not deep
    foot = " · ".join(f'<a href="{b.repo}">{e(s["books"][b.key][0])} {b.version}</a> ({b.licence})' for b in books.values())
    return f"""<!doctype html>
<html lang="{language}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<meta name="color-scheme" content="light dark">
<meta name="darkreader-lock">
<title>{e(title)} · {s['name'] if book.key == 'app' else 'KOVAN'}</title>
<meta name="description" content="{e(about or title)}">
<link rel="alternate" hreflang="{other}" href="{top}{other}/{file}">
<link rel="icon" href="{top}look/logo.png">
<link rel="stylesheet" href="{top}look/site.css">
<script src="{top}look/site.js" defer></script>
</head>
<body class="{'front' if front else 'page'}">
<a class="skip" href="#text">{s['skip']}</a>
<header>
<a class="name" href="{back}index.html"><img src="{top}look/logo.png" width="34" height="34" alt=""><b>{s['name']}</b></a>
<div class="search"><input type="search" placeholder="{s['search']}" aria-label="{s['search']}" autocomplete="off" spellcheck="false" data-none="{s['none']}" data-back="{back}"><div class="found" role="region" aria-live="polite" hidden></div></div>
<a class="lang" href="{top}{other}/{file}" lang="{other}" hreflang="{other}">{s['other']}</a>
</header>
<div class="all">
<details class="menu" open><summary>{s['menu']}</summary><nav aria-label="{s['menu']}">{menu(book, page, language, back)}</nav></details>
<main id="text">{main}</main>
{aside}
</div>
<footer><p>{foot} · <a href="{back}{books['app'].web('privacy')}">{s['privacy']}</a></p></footer>
</body>
</html>
"""


def card(book: Book, i: str, language: str, back: str) -> str:
    p = book.pages[i]
    line = f"<span>{e(p['line'][language])}</span>" if p["line"][language] else ""
    return f'<a class="card" href="{back}{book.web(i)}">{sign(p["sign"])}<b>{e(p["title"][language])}</b>{line}</a>'


def front(language: str) -> str:
    s, app = SAY[language], books["app"]
    actions = [(app.web("start"), s["phone"])]
    if (desktop := books.get("kovan")) and "install" in desktop.pages:
        actions.insert(0, (desktop.web("install"), s["computer"]))
    buttons = " ".join(f'<a class="{style}" href="{url}">{e(label)}</a>'
                       for style, (url, label) in zip(("honey", "quiet"), actions))
    shots = "".join(f'<figure><img src="../look/{n}-{language}.png" alt="" loading="lazy" width="400"><figcaption>{e(c)}</figcaption></figure>' for n, c in zip(("hive", "answer", "terminal", "pair"), s["shots"], strict=True))
    out = f"""<section class="hero"><img class="logo" src="../look/logo.png" width="120" height="120" alt=""><h1>{e(s['hero'])}</h1><p>{e(s['lead'])}</p>
<p class="go">{buttons}</p><a class="small" href="{app.repo}">{e(s['code'])}</a></section>
<h2>{e(s['books']['app'][0])}</h2><div class="cards">{"".join(card(app, i, language, "") for i in app.pages)}</div>"""
    if kovan := books.get("kovan"):
        first = [i for i, p in kovan.pages.items() if p["group"] == "begin"][:3]
        way = f'<a class="card" href="{kovan.folder}index.html">{sign("comb")}<b>{e(s["books"]["kovan"][0])}</b><span>{e(s["books"]["kovan"][1])}</span></a>'
        out += f'<h2>{e(s["books"]["kovan"][0])}</h2><p>{e(s["books"]["kovan"][1])}</p><div class="cards">{way}{"".join(card(kovan, i, language, "") for i in first)}</div>'
    return out + f'<h2>{s["look"]}</h2><div class="shots">{shots}</div><p class="small">{s["sample"]}</p>'


def main() -> None:
    books["app"] = Book("app", sys.argv[1], "https://github.com/umitkacar/kovan-z-app", "", "Apache 2.0")
    if len(sys.argv) > 2:
        repo = "https://github.com/umitkacar/kovan-z"   # its own code is MIT; NOTICE names the parts that keep their own licence
        books["kovan"] = Book("kovan", sys.argv[2], repo, "kovan/", f'<a href="{repo}/blob/main/NOTICE">MIT</a>')
    for name in ("tr", "en", "look"):   # what was made before and is made no more must not stay
        if (OUT / name).exists(): shutil.rmtree(OUT / name)
    (OUT / "look").mkdir(parents=True)
    for name in ("site.css", "site.js", "door.js", "comb.svg"):
        (OUT / "look" / name).write_bytes((HERE / name).read_bytes())
    for name in ["logo", *(f"{n}-{l}" for n in ("hive", "answer", "terminal", "pair") for l in SAY)]:
        (OUT / "look" / f"{name}.png").write_bytes(books["app"].show(f"docs/ui/{name}.png"))
    count = 0
    for language, s in SAY.items():
        index = []
        for book in books.values():
            back, order = "../" * book.folder.count("/"), list(book.pages)
            folder = OUT / language / book.folder
            folder.mkdir(parents=True, exist_ok=True)
            put = lambda file, text: (OUT / language / file).write_text(text, encoding="utf-8")
            for n, page in enumerate(order):
                title, body, heads, sections, path, own = render(book, page, language, back)
                note = "" if own else f'<p class="note">{s["english"] if book.pages[page]["group"] == "project" and "english" in s else s["missing"]}</p>'
                step = "".join(f'<a class="{c}" href="{back}{book.web(order[k])}"><small>{s[c]}</small>{e(book.pages[order[k]]["title"][language])}</a>' for c, k in (("prev", n - 1), ("next", n + 1)) if 0 <= k < len(order))
                toc = "".join(f'<a class="{tag}" href="#{a}">{e(w)}</a>' for tag, a, w in heads)
                if len(heads) > 1:   # on a narrow window the places of the page fold up below its title
                    body = body.replace("</h1>", f'</h1><details class="local"><summary>{s["here"]}</summary><nav aria-label="{s["here"]}">{toc}</nav></details>', 1)
                article = f'<article{"" if own else " lang=en"}>{note}{body}</article><div class="steps">{step}</div><p class="small"><a href="{book.repo}/blob/main/{path}">{s["source"]}</a></p>'
                put(book.web(page), frame(book, page, language, title, book.pages[page]["line"][language], article, f'<aside aria-label="{s["here"]}"><b>{s["here"]}</b>{toc}</aside>' if len(heads) > 1 else ""))
                index += [[book.web(page), book.pages[page]["title"][language], a, h, re.sub(r"\s+", " ", w).strip()] for a, h, w in sections]
                count += 1
            if book.map:
                web = lambda n: back + book.web(p) if (p := book.by_file.get(n.get("file", "")) or next((q for q in (n.get("page"), f"wiki/{n.get('page')}") if q in book.pages), None)) else f"{book.repo}/blob/main/{n['source']}" if n.get("source") else None
                put(f"{book.folder}map.html", frame(book, "map", language, s["map"], s["map"], graph.draw(book.map, language, web)))
                count += 1
            if book.folder:
                name, line = s["books"][book.key]
                parts = "".join(f'<h2>{e(s["groups"].get(g, g))}</h2><div class="cards">{"".join(card(book, i, language, back) for i in ids)}</div>' for g, ids in grouped(book).items())
                put(f"{book.folder}index.html", frame(book, "index", language, name, line, f"<h1>{e(name)}</h1><p>{e(line)}</p>{parts}"))
                count += 1
        put("index.html", frame(books["app"], "index", language, s["name"], s["lead"], front(language)))
        put("words.js", "window.WORDS=" + json.dumps(index, ensure_ascii=False, separators=(",", ":")) + ";\n")
        count += 1
    for name, raw in pictures.items(): (OUT / "look" / name).write_bytes(raw)
    (OUT / "index.html").write_text((HERE / "door.html").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"{count + 1} pages out of", ", ".join(f"{b.key} {b.version} {b.commit[:8]}" for b in books.values()))
    for f in sorted(set(faults)): print("FAULT", f)
    sys.exit(bool(faults))


main()
