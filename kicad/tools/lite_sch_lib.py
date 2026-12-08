"""Minimal KiCad 10 schematic writer used by lite_sch_gen.py.

All schematic coordinates are integers in units of 1.27 mm (the KiCad grid).
UUIDs are derived from names (uuid5), so regenerating gives stable files.
"""
import textwrap
import uuid
from pathlib import Path

GRID = 1.27
KICAD_SYMBOLS = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols")
VERSION = 20260306
NS = uuid.UUID("9b0c6a52-6f0e-4d0c-9c2d-1f6a1f6a7b10")
WIDE = "Lite-Wide"


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(map(str, key))))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def mm(n):
    return f"{round(n * GRID, 4):g}"


# ---------------------------------------------------------------- s-expressions
def parse(text):
    stack, cur, i, n = [], [], 0, len(text)
    while i < n:
        c = text[i]
        if c == "(":
            stack.append(cur)
            cur = []
            i += 1
        elif c == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
            i += 1
        elif c == '"':
            j = i + 1
            while text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            cur.append(text[i:j + 1])
            i = j + 1
        elif c.isspace():
            i += 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in "()":
                j += 1
            cur.append(text[i:j])
            i = j
    return cur[0]


def dump(node, depth=0):
    pad = "\t" * depth
    if all(isinstance(x, str) for x in node):
        return pad + "(" + " ".join(node) + ")"
    head = []
    k = 0
    while k < len(node) and isinstance(node[k], str):
        head.append(node[k])
        k += 1
    out = [pad + "(" + " ".join(head)]
    for x in node[k:]:
        out.append(dump(x, depth + 1) if isinstance(x, list) else pad + "\t" + x)
    out.append(pad + ")")
    return "\n".join(out)


# ---------------------------------------------------------------- symbols
def effects(hide=False, justify=None, size=1.27):
    e = ["effects", ["font", ["size", f"{size:g}", f"{size:g}"]]]
    if justify:
        e.append(["justify"] + justify.split())
    return e


class Symbol:
    """A library symbol: its s-expression and pin positions (lib mm, y up)."""

    def __init__(self, lib_id, tree):
        self.lib_id = lib_id
        self.tree = tree
        self.pins = {}  # number -> (x, y, angle, unit)
        for sub in tree:
            if isinstance(sub, list) and sub[0] == "symbol":
                unit = int(sub[1].strip('"').rsplit("_", 2)[1])
                for p in sub:
                    if isinstance(p, list) and p[0] == "pin":
                        at = next(x for x in p if isinstance(x, list) and x[0] == "at")
                        num = next(x for x in p if isinstance(x, list) and x[0] == "number")[1].strip('"')
                        self.pins[num] = (float(at[1]), float(at[2]), int(float(at[3])), unit)


_libcache = {}


def system_symbol(lib, name):
    if lib not in _libcache:
        tree = parse((KICAD_SYMBOLS / f"{lib}.kicad_sym").read_text())
        _libcache[lib] = {x[1].strip('"'): x for x in tree
                          if isinstance(x, list) and x[0] == "symbol"}
    node = _libcache[lib][name]
    assert not any(isinstance(x, list) and x[0] == "extends" for x in node), f"{lib}:{name} extends"
    tree = list(node)
    tree[1] = q(f"{lib}:{name}")
    return Symbol(f"{lib}:{name}", tree)


def _pin(num, name, ptype, x, y, angle, length=2.54):
    return ["pin", ptype, "line", ["at", f"{x:g}", f"{y:g}", str(angle)], ["length", f"{length:g}"],
            ["name", q(name), effects()], ["number", q(num), effects()]]


def _prop(name, value, x=0, y=0, hide=False):
    p = ["property", q(name), q(value), ["at", f"{x:g}", f"{y:g}", "0"]]
    if hide:
        p.append(["hide", "yes"])
    p.append(effects())
    return p


def _head(name, ref):
    return ["symbol", q(name), ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            _prop("Reference", ref), _prop("Value", name), _prop("Footprint", "", hide=True),
            _prop("Datasheet", "", hide=True), _prop("Description", "", hide=True)]


def box_symbol(name, left, right, ref="U"):
    """Rectangular IC symbol. left/right: list of (number, name, type) or None (gap)."""
    rows = max(len(left), len(right))
    longest = max((len(p[1]) for p in left + right if p), default=4)
    half_w = 2.54 * max(3, int(longest * 1.15 / 2.54 * 1.1) + 2)
    top = 2.54 * ((rows + 1) // 2)
    body = ["symbol", q(f"{name}_0_1"),
            ["rectangle", ["start", f"{-half_w:g}", f"{top + 2.54:g}"],
             ["end", f"{half_w:g}", f"{top - 2.54 * rows:g}"],
             ["stroke", ["width", "0.254"], ["type", "default"]], ["fill", ["type", "background"]]]]
    pins = ["symbol", q(f"{name}_1_1")]
    for side, lst, x, ang in (("l", left, -half_w - 2.54, 0), ("r", right, half_w + 2.54, 180)):
        for i, p in enumerate(lst):
            if p:
                pins.append(_pin(p[0], p[1], p[2], x, top - 2.54 * i, ang))
    tree = _head(name, ref) + [body, pins]
    return tree


def dual_opamp_symbol(name):
    """Units 1 and 2 are the amplifiers (IN- on top), unit 3 the supply pins."""
    tree = _head(name, "U")
    for unit, (inn, inp, out) in ((1, ("2", "3", "1")), (2, ("6", "5", "7"))):
        tree.append(["symbol", q(f"{name}_{unit}_1"),
                     ["polyline", ["pts", ["xy", "-5.08", "5.08"], ["xy", "5.08", "0"],
                                   ["xy", "-5.08", "-5.08"], ["xy", "-5.08", "5.08"]],
                      ["stroke", ["width", "0.254"], ["type", "default"]],
                      ["fill", ["type", "background"]]],
                     _pin(inn, "-", "input", -7.62, 2.54, 0),
                     _pin(inp, "+", "input", -7.62, -2.54, 0),
                     _pin(out, "~", "output", 7.62, 0, 180)])
    tree.append(["symbol", q(f"{name}_3_1"),
                 _pin("8", "V+", "power_in", -2.54, 7.62, 270, 3.81),
                 _pin("4", "V-", "power_in", -2.54, -7.62, 90, 3.81)])
    return tree


# ---------------------------------------------------------------- sheets
class Part:
    def __init__(self, sheet, ref, sym, x, y, rot, unit, value, fp, props, variant, wide, in_bom):
        self.sheet, self.ref, self.sym, self.x, self.y = sheet, ref, sym, x, y
        self.rot, self.unit, self.value, self.fp = rot, unit, value, fp
        self.props, self.variant, self.wide, self.in_bom = props, variant, wide, in_bom

    def pin(self, num):
        """(x, y, outward direction) of a pin in sheet grid units."""
        px, py, ang, _ = self.sym.pins[str(num)]
        gx, gy = round(px / GRID), round(py / GRID)
        ox, oy = {0: (-1, 0), 180: (1, 0), 90: (0, -1), 270: (0, 1)}[ang]  # lib coords
        for _ in range(self.rot // 90):
            gx, gy = -gy, gx
            ox, oy = -oy, ox
        return self.x + gx, self.y - gy, (ox, -oy)


class Sheet:
    def __init__(self, project, name, filename, title, paper="A3"):
        self.project, self.name, self.filename, self.title, self.paper = project, name, filename, title, paper
        self.parts, self.items, self.symbols = [], [], {}
        self.n = 0

    def _id(self, *k):
        self.n += 1
        return uid(self.project.name, self.name, self.n, *k)

    # drawing primitives -------------------------------------------------
    def wire(self, *pts):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if (x1, y1) == (x2, y2):
                continue
            assert x1 == x2 or y1 == y2, f"diagonal wire {self.name} {(x1, y1)} {(x2, y2)}"
            self.items.append(f'\t(wire (pts (xy {mm(x1)} {mm(y1)}) (xy {mm(x2)} {mm(y2)}))'
                              f' (stroke (width 0) (type default)) (uuid "{self._id("w")}"))')

    def junction(self, x, y):
        self.items.append(f'\t(junction (at {mm(x)} {mm(y)}) (diameter 0) (color 0 0 0 0)'
                          f' (uuid "{self._id("j")}"))')

    def nc(self, x, y):
        self.items.append(f'\t(no_connect (at {mm(x)} {mm(y)}) (uuid "{self._id("nc")}"))')

    def text(self, x, y, s, size=1.27):
        self.items.append(f'\t(text {q(s)} (exclude_from_sim no) (at {mm(x)} {mm(y)} 0)'
                          f' (effects (font (size {size} {size})) (justify left top)) (uuid "{self._id("t")}"))')

    def label(self, x, y, net, direction=(1, 0)):
        ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[direction]
        just = "left" if ang in (0, 90) else "right"
        if net in self.project.local_nets:
            self.items.append(f'\t(label {q(net)} (at {mm(x)} {mm(y)} {ang})'
                              f' (effects (font (size 1.27 1.27)) (justify {just} bottom))'
                              f' (uuid "{self._id("l", net)}"))')
        else:
            self.items.append(f'\t(global_label {q(net)} (shape passive) (at {mm(x)} {mm(y)} {ang})'
                              f' (effects (font (size 1.27 1.27)) (justify {just}))'
                              f' (uuid "{self._id("g", net)}"))')

    def gnd(self, x, y, direction=(0, 1)):
        rot = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[direction]
        self.project.pwr_n += 1
        self.place(f"#PWR{self.project.pwr_n:03d}", self.project.sym("power:GND"), x, y, rot,
                   value="GND", fp="", in_bom=False, props={})

    def flag(self, x, y, net):
        """PWR_FLAG tied to a net by name (for rails fed through passives)."""
        self.project.flg_n += 1
        self.place(f"#FLG{self.project.flg_n:02d}", self.project.sym("power:PWR_FLAG"), x, y, 0,
                   value="PWR_FLAG", fp="", in_bom=False, props={})
        self.wire((x, y), (x, y + 2))
        if net == "GND":
            self.gnd(x, y + 2)
        else:
            self.label(x, y + 2, net, (0, 1))

    # parts --------------------------------------------------------------
    def place(self, ref, sym, x, y, rot=0, unit=1, value="", fp="", props=None,
              variant="both", wide=None, in_bom=True, conns=None, stub=2):
        if props is None:
            props = {}
        part = Part(self, ref, sym, x, y, rot, unit, value, fp, props, variant, wide or {}, in_bom)
        self.parts.append(part)
        self.symbols[sym.lib_id] = sym
        for num, net in (conns or {}).items():
            self.connect(part, num, net, stub)
        return part

    def connect(self, part, num, net, stub=2):
        x, y, (dx, dy) = part.pin(num)
        if net == "NC":
            self.nc(x, y)
            return
        ex, ey = x + dx * stub, y + dy * stub
        self.wire((x, y), (ex, ey))
        if net == "GND":
            self.gnd(ex, ey, (dx, dy) if dy >= 0 else (0, -1))
        else:
            self.label(ex, ey, net, (dx, dy))

    # output -------------------------------------------------------------
    def _symbol_sexpr(self, p, path):
        dnp = p.variant in ("wide", "option")
        wide_dnp = p.variant in ("lite", "option")
        flags = "(exclude_from_sim no) (in_bom {}) (on_board yes) (in_pos_files yes)".format(
            "yes" if p.in_bom else "no")
        hidden_ref = p.ref.startswith("#")
        vertical2 = len(p.sym.pins) == 2 and p.sym.lib_id.split(":")[0] == "Device"
        if vertical2 and p.rot in (0, 180):
            rx, ry, vx, vy, just = p.x + 2, p.y - 1, p.x + 2, p.y + 1, " (justify left)"
        elif vertical2:
            rx, ry, vx, vy, just = p.x, p.y - 2, p.x, p.y + 2, ""
        else:
            ys = [p.pin(n)[1] for n, v in p.sym.pins.items() if v[3] in (0, p.unit)] or [p.y]
            lift = 2 if p.sym.lib_id == "Connector:TestPoint" else (1 if p.unit != 3 else 3)
            rx, ry, vx, vy, just = p.x, min(ys) - 4 - lift, p.x, min(ys) - 2 - lift, ""
        # field angle is relative to the symbol: keep the text horizontal
        fang = 90 if p.rot in (90, 270) else 0
        lib = p.sym.lib_id
        o = [f'\t(symbol (lib_id {q(lib)}) (at {mm(p.x)} {mm(p.y)} {p.rot}) (unit {p.unit}) (body_style 1)',
             f'\t\t{flags} (dnp {"yes" if dnp else "no"})',
             f'\t\t(uuid "{uid(self.project.name, p.ref, p.unit)}")']

        def prop(name, value, x, y, hide, j=""):
            h = " (hide yes)" if hide else ""
            o.append(f'\t\t(property {q(name)} {q(value)} (at {mm(x)} {mm(y)} {fang}){h}'
                     f' (effects (font (size 1.27 1.27)){j}))')

        prop("Reference", p.ref, rx, ry, hidden_ref, just)
        prop("Value", p.value, vx, vy, lib in ("power:PWR_FLAG", "power:GND"), just)
        prop("Footprint", p.fp, p.x, p.y, True)
        prop("Datasheet", p.props.get("Datasheet", ""), p.x, p.y, True)
        prop("Description", p.props.get("Description", ""), p.x, p.y, True)
        for k, v in p.props.items():
            if k not in ("Datasheet", "Description"):
                prop(k, v, p.x, p.y, True)
        for num, v in p.sym.pins.items():
            o.append(f'\t\t(pin {q(num)} (uuid "{uid(self.project.name, p.ref, p.unit, "pin", num)}"))')
        var = ""
        if not hidden_ref and p.in_bom and (wide_dnp != dnp or p.wide):
            fields = "".join(f' (field (name {q(k)}) (value {q(v)}))' for k, v in p.wide.items())
            var = (f' (variant (name {q(WIDE)}) (dnp {"yes" if wide_dnp else "no"})'
                   f' (exclude_from_sim no) (in_bom yes) (on_board yes) (in_pos_files yes){fields})')
        o.append(f'\t\t(instances (project {q(self.project.name)} (path {q(path)}'
                 f' (reference {q(p.ref)}) (unit {p.unit}){var})))')
        o.append("\t)")
        return "\n".join(o)

    def sexpr(self, file_uuid, path, extra=""):
        libs = "\n".join(dump(s.tree, 2) for _, s in sorted(self.symbols.items()))
        body = [self._symbol_sexpr(p, path) for p in self.parts]
        return "\n".join([
            "(kicad_sch",
            f'\t(version {VERSION}) (generator "eeschema") (generator_version "10.0")',
            f'\t(uuid "{file_uuid}")',
            f'\t(paper "{self.paper}")',
            f'\t(title_block (title {q(self.title)}) (date "2026-12-07") (rev "0.2 draft")'
            f' (company "rig-iq") (comment 1 "Generated by kicad/tools/lite_sch_gen.py")'
            f' (comment 2 "Base assembly = Lite (AK5552); KiCad variant Lite-Wide = AD7380"))',
            "\t(lib_symbols", libs, "\t)",
            *self.items, *body, extra,
            "\t(embedded_fonts no)", ")", ""])


class Project:
    def __init__(self, name, libname):
        self.name, self.libname = name, libname
        self.custom, self.sheets, self.local_nets = {}, [], set()
        self._sys = {}
        self.pwr_n = self.flg_n = 0

    def add_custom(self, tree):
        name = tree[1].strip('"')
        self.custom[name] = tree

    def sym(self, lib_id):
        if lib_id not in self._sys:
            lib, name = lib_id.split(":")
            if lib == self.libname:
                tree = list(self.custom[name])
                tree[1] = q(lib_id)
                self._sys[lib_id] = Symbol(lib_id, tree)
            else:
                self._sys[lib_id] = system_symbol(lib, name)
        return self._sys[lib_id]

    def sheet(self, name, filename, title, paper="A3"):
        s = Sheet(self, name, filename, title, paper)
        self.sheets.append(s)
        return s

    def write(self, outdir, root_title, root_notes):
        outdir = Path(outdir)
        (outdir / "symbols").mkdir(parents=True, exist_ok=True)
        lib = ["kicad_symbol_lib", ["version", "20251024"], ["generator", q("kicad_symbol_editor")],
               ["generator_version", q("10.0")]] + [self.custom[k] for k in sorted(self.custom)]
        (outdir / "symbols" / f"{self.libname}.kicad_sym").write_text(dump(lib) + "\n")
        (outdir / "sym-lib-table").write_text(
            f'(sym_lib_table\n  (version 7)\n  (lib (name "{self.libname}")(type "KiCad")'
            f'(uri "${{KIPRJMOD}}/symbols/{self.libname}.kicad_sym")(options "")(descr "Lite daughterboard symbols"))\n)\n')

        root_uuid = uid(self.name, "root")
        root = Sheet(self, "root", f"{self.name}.kicad_sch", root_title)
        blocks = []
        for i, s in enumerate(self.sheets):
            x, y = 20 + (i % 4) * 70, 24 + (i // 4) * 30
            su = uid(self.name, "sheetsym", s.name)
            blocks.append(
                f'\t(sheet (at {mm(x)} {mm(y)}) (size {mm(50)} {mm(16)})\n'
                f'\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n'
                f'\t\t(stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000))\n'
                f'\t\t(uuid "{su}")\n'
                f'\t\t(property "Sheetname" {q(s.name)} (at {mm(x)} {mm(y - 1)} 0)'
                f' (effects (font (size 1.27 1.27)) (justify left bottom)))\n'
                f'\t\t(property "Sheetfile" {q(s.filename)} (at {mm(x)} {mm(y + 17)} 0)'
                f' (effects (font (size 1.27 1.27)) (justify left top)))\n'
                f'\t\t(instances (project {q(self.name)} (path "/{root_uuid}" (page "{i + 2}"))))\n\t)')
            root.text(x + 2, y + 3, "\n".join(textwrap.wrap(s.title, 44)))
            (outdir / s.filename).write_text(
                s.sexpr(uid(self.name, "file", s.name), f"/{root_uuid}/{su}"))
        for x, y, t in root_notes:
            root.text(x, y, t)
        extra = "\n".join(blocks) + '\n\t(sheet_instances (path "/" (page "1")))'
        (outdir / root.filename).write_text(root.sexpr(root_uuid, f"/{root_uuid}", extra))
        return root_uuid

    def all_parts(self):
        return [p for s in self.sheets for p in s.parts]
