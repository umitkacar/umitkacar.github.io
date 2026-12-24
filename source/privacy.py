"""gizlilik.html, the page that the stores link: the words of docs/privacy.md of the app, and behind them who answers and who hosts.
privacy.py APP_CLONE APP_COMMIT. Until 24 December 2026 it was written by hand and had fallen behind the app."""
import html, pathlib, re, subprocess, sys

PAGE = pathlib.Path(__file__).resolve().parent.parent / "kovan-z/gizlilik.html"


def own(old: str, section: str) -> str:
    """What this page alone says, kept as it stands: the address for questions, and the host of the page."""
    found = [p for p in re.findall(r"<p>.*?</p>", section, re.S) if re.match(r"<p>(<b>(Sorumlu|Responsible):|Bu sayfa GitHub'ın|This page is hosted)", p)]
    if len(found) != 2:
        sys.exit(f"the page's own two paragraphs are not there: {len(found)}")
    return "\n".join(found)


def words(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"\[([^\]]+)\]\((https://[^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", re.sub(r"`([^`]+)`", r"<code>\1</code>", text))
    if re.search(r"\]\(|\*\*|`", text):
        sys.exit(f"not understood: {text[:80]}")
    return f"<p>{text}</p>"


def part(md: str, last: str) -> str:
    """One language. Its sentence on questions names this very page; here stands the address itself."""
    blocks = [" ".join(b.split()) for b in md.split("\n\n")]
    blocks = [b for b in blocks if b and not b.startswith(("# ", "[Türkçe](#", "[English](#", "---"))]
    at = [i for i, b in enumerate(blocks) if last in b]
    if len(at) != 1:
        sys.exit(f"the paragraph on questions is not there once: {last}")
    blocks[at[0]] = blocks[at[0]].split(last)[0].strip()
    return "\n".join(words(b) for b in blocks)


def main(clone: str, commit: str) -> None:
    md = subprocess.run(["git", "-C", clone, "show", f"{commit}:docs/privacy.md"], capture_output=True, text=True, check=True).stdout
    english, turkish = md.split("\n# Gizlilik\n")
    old = PAGE.read_text(encoding="utf-8")
    head = old[:old.index("<h1>")]
    tr, en = old[old.index("<h1>"):].split("<hr>")
    PAGE.write_text(f'{head}<h1>Gizlilik</h1>\n{part(turkish, "Sorularınız için")}\n{own(old, tr)}<hr><section id="en" lang="en"><h1>Privacy</h1>\n'
                    f'{part(english, "Questions: ")}\n{own(old, en)}</section></main></html>\n', encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
