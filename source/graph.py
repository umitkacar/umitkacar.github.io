"""The map of what belongs together, drawn when the pages are made: no library, no waiting, and the same as a list beside it."""
import html
import math
import random

e = html.escape
SIZE = 56


def check(graph: dict) -> list[str]:
    ids = [n["id"] for n in graph["nodes"]]
    faults = [f"twice: {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    faults += [f"leads to nothing: {x['from']} -> {x['to']}" for x in graph["edges"] if x["from"] not in ids or x["to"] not in ids]
    joined = {x[k] for x in graph["edges"] for k in ("from", "to")}
    return faults + [f"stands alone: {i}" for i in ids if i not in joined]


def places(graph: dict, wide=1100.0, high=760.0) -> dict[str, tuple[float, float]]:
    """Each pushes the others away and is held by what it belongs to. The same graph gives the same picture."""
    dice, nodes = random.Random(6), [n["id"] for n in graph["nodes"]]
    heavy = {n["id"]: 2.6 if n["kind"] == "concept" else 1.0 for n in graph["nodes"]}
    at = {i: [wide / 2 + math.cos(k * 2.4) * (30 + 9 * k) + dice.random(), high / 2 + math.sin(k * 2.4) * (20 + 6 * k) + dice.random()] for k, i in enumerate(sorted(nodes, key=lambda i: -heavy[i]))}
    rest = 0.62 * math.sqrt(wide * high / max(1, len(nodes)))
    for turn in range(420):
        warm, push = 26 * (1 - turn / 420) + 0.4, {i: [0.0, 0.0] for i in nodes}
        for k, a in enumerate(nodes):
            for b in nodes[k + 1:]:
                dx, dy = at[a][0] - at[b][0], at[a][1] - at[b][1]
                far = max(1.0, math.hypot(dx, dy)); f = rest * rest * heavy[a] * heavy[b] / far / far
                for i, s in ((a, 1), (b, -1)): push[i][0] += s * dx * f / far * 6; push[i][1] += s * dy * f / far * 6
        for x in graph["edges"]:
            a, b = x["from"], x["to"]
            dx, dy = at[a][0] - at[b][0], at[a][1] - at[b][1]; far = max(1.0, math.hypot(dx, dy)); f = (far - rest * 0.9) * 0.09
            for i, s in ((a, -1), (b, 1)): push[i][0] += s * dx / far * f * 6; push[i][1] += s * dy / far * f * 6
        for i in nodes:
            dx, dy = push[i][0] + (wide / 2 - at[i][0]) * 0.05, push[i][1] + (high / 2 - at[i][1]) * 0.08
            far = max(1e-6, math.hypot(dx, dy)); step = min(far, warm)
            at[i][0] = min(wide - 90, max(90, at[i][0] + dx / far * step)); at[i][1] = min(high - 56, max(56, at[i][1] + dy / far * step))
    # What came out is stretched over the whole sheet, a little more along than up at most.
    left, top = min(x for x, _ in at.values()), min(y for _, y in at.values())
    across, down = max(1, max(x for x, _ in at.values()) - left), max(1, max(y for _, y in at.values()) - top)
    kx, ky = (wide - 190) / across, (high - 130) / down
    kx, ky = min(kx, ky * 1.5), min(ky, kx * 1.5)
    ox, oy = (wide - across * kx) / 2, (high - down * ky) / 2
    return {i: (round(ox + (x - left) * kx, 1), round(oy + (y - top) * ky, 1)) for i, (x, y) in at.items()}


def comb(x: float, y: float, r: float) -> str:
    return " ".join(f"{x + r * math.sin(k * math.pi / 3):.1f},{y - r * math.cos(k * math.pi / 3):.1f}" for k in range(6))


def lines(words: str, most: int) -> list[str]:
    out = [""]
    for w in words.split():
        if out[-1] and len(out[-1]) + 1 + len(w) > most: out.append(w)
        else: out[-1] = f"{out[-1]} {w}".strip()
    return out


def draw(graph: dict, language: str, href) -> str:
    """The ideas as cells; what else belongs to one stands in its card and comes forward at a touch. `href`: the page of a node, or None."""
    every = {n["id"]: n for n in graph["nodes"]}
    ideas = {"nodes": [n for n in graph["nodes"] if n["kind"] == "concept"]}
    known = {n["id"] for n in ideas["nodes"]}
    ideas["edges"] = [x for x in graph["edges"] if x["from"] in known and x["to"] in known]
    at = places(ideas)
    word = lambda what: what.get(language) or what["en"]
    kind = lambda k: word(graph.get("kinds", {}).get(k) or {"en": k})
    say = {"tr": ("Harita", "Bir peteğe dokunun: ona bağlı olanlar ve kartı kalır. Aynısı aşağıda liste olarak duruyor.", "Hepsini göster"),
           "en": ("Map", "Touch a cell: what belongs to it and its card stay. The same stands below as a list.", "Show all")}[language]
    lines_ = "".join(f'<line data-a="{e(x["from"])}" data-b="{e(x["to"])}" x1="{at[x["from"]][0]}" y1="{at[x["from"]][1]}" x2="{at[x["to"]][0]}" y2="{at[x["to"]][1]}"/>' for x in ideas["edges"])
    cells = ""
    for n in ideas["nodes"]:
        (x, y), words = at[n["id"]], lines(word(n["name"]), 10)
        text = "".join(f'<tspan x="{x}" y="{y + (k - (len(words) - 1) / 2) * 17 + 5.5:.1f}">{e(w)}</tspan>' for k, w in enumerate(words))
        cells += f'<g class="concept" data-id="{e(n["id"])}"><polygon points="{comb(x, y, SIZE)}"/><text>{text}</text></g>'

    def to(i: str) -> str:
        name = e(word(every[i]["name"]))
        if i in known: return f'<a href="#map-{e(i)}">{name}</a>'
        name = f"<code>{name}</code>" if every[i]["kind"] in ("command", "setting", "option", "source", "test") else name
        return f'<a href="{e(web)}">{name}</a>' if (web := href(every[i])) else name
    rows = ""
    for n in ideas["nodes"]:
        i, web = n["id"], href(n)
        near = [f"<li><small>{e(kind(x['kind']))}</small> {to(x['to'])}</li>" for x in ideas["edges"] if x["from"] == i]
        near += [f"<li>{to(x['from'])} <small>{e(kind(x['kind']))}</small> {e(word(n['name']))}</li>" for x in ideas["edges"] if x["to"] == i]
        more: dict[str, list[str]] = {}
        for x in graph["edges"]:
            if x["from"] == i and x["to"] not in known: more.setdefault(x["kind"], []).append(to(x["to"]))
        deep = "".join(f"<p><small>{e(kind(k))}</small> {' · '.join(v)}</p>" if len(v) < 7 else f"<details><summary>{e(kind(k))} ({len(v)})</summary><p>{' · '.join(v)}</p></details>" for k, v in more.items())
        name = f'<a href="{e(web)}">{e(word(n["name"]))}</a>' if web else e(word(n["name"]))
        rows += f'<li id="map-{e(i)}" data-id="{e(i)}"><h2>{name}</h2>' + (f'<p>{e(word(n["line"]))}</p>' if n.get("line") else "") + f"<ul>{''.join(near)}</ul>{deep}</li>"
    return f'<h1>{say[0]}</h1><p>{say[1]}</p><div class="map"><svg viewBox="0 0 1100 760" role="img" aria-label="{say[0]}">{lines_}{cells}</svg><button type="button" hidden>{say[2]}</button></div><ul class="near">{rows}</ul>'
