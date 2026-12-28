"""Test 02, step 1: read a DART fnlttXbrl.xml zip (one report version) the way fnlttSinglAcntAll reads it (no DART call).

Why: fnlttSinglAcntAll serves only a report's latest version. fnlttXbrl.xml serves the XBRL of any version by receipt
number, so the statements as DART had them on a start date can be read again (spec 2026-12-23 item 3).

How: the zip holds the XBRL instance (facts and contexts), the company's label linkbase (Korean labels) and the company's
presentation linkbase. The presentation linkbase is only the company's extension of DART's base taxonomy (most arcs are
"prohibited" changes to a base the zip does not hold), so it cannot say on its own which statement a line belongs to.
The rows are rebuilt instead from:
  - the facts whose context carries only the 연결/별도 axis (ConsolidatedMember = CFS, SeparateMember = OFS) and a
    one-year period ending on the report's fiscal year-end, a year before it or two years before it
    (thstrm / frmtrm / bfefrmtrm, the three columns fnlttSinglAcntAll gives);
  - the statement (sj_div) of each line: for a standard element (ifrs / ifrs-full / dart), the statement the same
    element sits in in the latest fnlttSinglAcntAll reply of the same report (cached, no call), else in any cached reply
    of the pull (a map built once from the cache); for a company element, the statement code DART puts in its name
    (udf_BS_ / udf_IS_ / udf_CF_ / udf_CE_), else its period type (instant: BS; duration: IS and CF);
  - the line name: the label DART would show (the latest reply's name for the same element and statement, else the
    version's own Korean label, else the most common name in the cache).
Then the pull's own reader (s1lib.read_fin, which uses the pipeline's readers) reads these rows exactly as it reads a
fnlttSinglAcntAll reply. The 자본변동표 (SCE) is not rebuilt: the only values fin.csv takes from it (hyb_*) are empty for
every report the pull read, and the measures do not use it.
Every value keeps the rcept_no of the version read.
"""
import os, re, io, json, glob, zipfile, datetime as dt, collections
import xml.etree.ElementTree as ET

X = "{http://www.xbrl.org/2003/instance}"
DI = "{http://xbrl.org/2006/xbrldi}"
LK = "{http://www.xbrl.org/2003/linkbase}"
XL = "{http://www.w3.org/1999/xlink}"
FS_AXIS = "ConsolidatedAndSeparateFinancialStatementsAxis"
FS_MEMBER = {"CFS": "ConsolidatedMember", "OFS": "SeparateMember"}
NO_ID = "-표준계정코드 미사용-"
COLS = ("thstrm_amount", "frmtrm_amount", "bfefrmtrm_amount")
LABEL_ROLES = ("http://www.xbrl.org/2003/role/label", "dart_label", "http://www.xbrl.org/2003/role/terseLabel")
UDF = {"BS": ["BS"], "IS": ["IS"], "CI": ["CIS"], "CF": ["CF"], "CE": ["SCE"]}
SKIP_PREFIX = ("dart-gcd",)        # general information (auditor, dates), not statements


class XbrlError(Exception):
    pass


def _d(s):
    return dt.date.fromisoformat(s.strip()[:10])


def _local(tag):
    return tag.split("}", 1)[1] if "}" in tag else tag


def _num(t):
    if t is None:
        return None
    s = t.strip().replace(",", "")
    if not s:
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return v if v == v and v not in (float("inf"), float("-inf")) else None


def parse_zip(files):
    """{name: bytes} of one fnlttXbrl.xml zip -> model dict (facts, contexts, labels, fiscal year-end)."""
    inst = sorted([n for n in files if n.lower().endswith(".xbrl")], key=lambda n: -len(files[n]))
    if not inst:
        raise XbrlError("no .xbrl instance in the zip")
    ctx, units, facts, prefix = {}, {}, [], {}
    for i, n in enumerate(inst):            # normally one instance; context and unit ids are kept apart per file
        _parse_instance(files[n], f"{i}:" if i else "", ctx, units, facts, prefix)
    labels = read_labels(files)
    # the report's fiscal year-end: the instant of the current-year contexts (DART names them CFY...eFY), else the
    # latest instant on a 연결/별도 context
    cfy = [c["instant"] for k, c in ctx.items() if k.split(":")[-1].startswith("CFY") and c["instant"]]
    alli = [c["instant"] for c in ctx.values() if c["instant"] and FS_AXIS in c["dims"]] or \
           [c["instant"] for c in ctx.values() if c["instant"]]
    fye = max(cfy) if cfy else (max(alli) if alli else None)
    if fye is None:
        raise XbrlError("no fiscal year-end found in the contexts")
    pre_roles = set()
    for n, b in files.items():
        if "pre_" in n.replace("\\", "/").split("/")[-1]:
            pre_roles |= {r.decode() for r in re.findall(rb'roleURI="([^"]+)"', b)}
    return {"facts": facts, "ctx": ctx, "units": units, "labels": labels, "fye": fye, "instance": ";".join(inst),
            "pre_roles": pre_roles, "prefix": prefix}


def _parse_instance(raw, tag, ctx, units, facts, prefix):
    pmap = {}
    for p, uri in re.findall(rb'xmlns:([\w\-\.]+)="([^"]+)"', raw[:20000]):
        pmap.setdefault(uri.decode(), p.decode())
    for k, v in pmap.items():
        prefix.setdefault(k, v)
    root = ET.fromstring(raw)
    for c in root.iter(X + "context"):
        per = c.find(X + "period")
        if per is None:
            continue
        ins, st, en = per.find(X + "instant"), per.find(X + "startDate"), per.find(X + "endDate")
        dims, typed = {}, False
        for m in c.iter(DI + "explicitMember"):
            dims[(m.get("dimension") or "").split(":")[-1]] = (m.text or "").strip().split(":")[-1]
        for _ in c.iter(DI + "typedMember"):
            typed = True
        try:
            ctx[tag + (c.get("id") or "")] = {"instant": _d(ins.text) if ins is not None else None,
                                              "start": _d(st.text) if st is not None else None,
                                              "end": _d(en.text) if en is not None else None, "dims": dims,
                                              "typed": typed}
        except (ValueError, AttributeError):
            continue
    for u in root.iter(X + "unit"):
        ms = [(m.text or "").strip() for m in u.iter(X + "measure")]
        cur = next((m.split(":")[-1].upper() for m in ms if m.lower().startswith("iso4217:")), None)
        units[tag + (u.get("id") or "")] = cur
    for e in root:
        if not isinstance(e.tag, str) or not e.tag.startswith("{"):
            continue
        uri, loc = e.tag[1:].split("}", 1)
        if uri in (X[1:-1], LK[1:-1]):
            continue
        pfx = pmap.get(uri, prefix.get(uri, ""))
        if pfx in SKIP_PREFIX or e.get("unitRef") is None:
            continue
        nil = (e.get("{http://www.w3.org/2001/XMLSchema-instance}nil") or "").lower() == "true"
        facts.append({"pfx": pfx, "loc": loc, "ctx": tag + (e.get("contextRef") or ""), "unit": tag + e.get("unitRef"),
                      "dec": e.get("decimals"), "v": None if nil else _num(e.text)})


def read_labels(files):
    """{element id: {role: Korean label}} from the zip's Korean label linkbase(s)."""
    out = collections.defaultdict(dict)
    for n, b in files.items():
        base = n.replace("\\", "/").split("/")[-1].lower()
        if not (base.startswith("lab_") and "-ko" in base):
            continue
        try:
            root = ET.fromstring(b)
        except ET.ParseError:
            continue
        for ll in root.iter(LK + "labelLink"):
            loc = {l.get(XL + "label"): (l.get(XL + "href") or "").split("#")[-1] for l in ll.iter(LK + "loc")}
            res = {}
            for lb in ll.iter(LK + "label"):
                res.setdefault(lb.get(XL + "label"), []).append((lb.get(XL + "role") or "", (lb.text or "").strip()))
            for a in ll.iter(LK + "labelArc"):
                eid = loc.get(a.get(XL + "from"))
                for role, text in res.get(a.get(XL + "to"), []):
                    if eid and text:
                        key = "dart_label" if role.endswith("dart_label") else role
                        out[eid].setdefault(key, text)
    return dict(out)


def column_of(c, fye):
    """0 / 1 / 2 (this year, the year before, two years before) for a one-year duration or a year-end instant, else None."""
    if c["typed"]:
        return None
    if c["instant"] is not None:
        t = c["instant"]
    elif c["start"] is not None and c["end"] is not None:
        if not 330 <= (c["end"] - c["start"]).days <= 400:
            return None
        t = c["end"]
    else:
        return None
    gap = (fye - t).days
    for k in (0, 1, 2):
        if abs(gap - 365.25 * k) <= 8:
            return k
    return None


def element_id(f):
    """account_id as fnlttSinglAcntAll writes it (ifrs_ / ifrs-full_ / dart_ ...), or NO_ID for a company element."""
    if f["pfx"].startswith("entity"):
        return NO_ID
    return f"{f['pfx']}_{f['loc']}" if f["pfx"] else f["loc"]


def norm(aid):
    return "ifrs-full_" + aid[5:] if aid.startswith("ifrs_") else aid


def reply_hints(reply):
    """From a fnlttSinglAcntAll reply: {norm id: [sj_div...]}, {(norm id, sj): name}, {no-id name: [sj_div...]}."""
    sj, nm, loose = collections.defaultdict(list), {}, collections.defaultdict(list)
    for r in (reply or {}).get("list") or []:
        s = (r.get("sj_div") or "").strip()
        a = norm((r.get("account_id") or "").strip())
        n = (r.get("account_nm") or "").strip()
        if s == "SCE":
            continue
        if a in ("", NO_ID):
            if s not in loose[n]:
                loose[n].append(s)
            continue
        if s not in sj[a]:
            sj[a].append(s)
        nm.setdefault((a, s), n)
    return {"sj": dict(sj), "nm": nm, "loose": dict(loose)}


def build_global_hints(paths, out_path=None):
    """The same maps over many cached fnlttSinglAcntAll replies (statement of each standard element, its most common
    name). Built once from the cache; no call."""
    sj, nm = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    n = 0
    for p in paths:
        try:
            rep = json.load(open(p))["reply"]
        except Exception:
            continue
        if str(rep.get("status")) != "000":
            continue
        n += 1
        seen = set()
        for r in rep.get("list") or []:
            s = (r.get("sj_div") or "").strip()
            a = norm((r.get("account_id") or "").strip())
            if s == "SCE" or a in ("", NO_ID) or (a, s) in seen:
                continue
            seen.add((a, s))
            sj[a][s] += 1
            nm[f"{a}|{s}"][(r.get("account_nm") or "").strip()] += 1
    g = {"replies": n,
         "sj": {a: [s for s, k in c.most_common() if k >= max(1, 0.02 * sum(c.values()))] for a, c in sj.items()},
         "nm": {k: c.most_common(1)[0][0] for k, c in nm.items()}}
    if out_path:
        tmp = out_path + ".tmp"
        json.dump(g, open(tmp, "w"), ensure_ascii=False)
        os.replace(tmp, out_path)
    return g


def _pick_label(labels, eid):
    lab = labels.get(eid) or {}
    for r in LABEL_ROLES:
        if lab.get(r):
            return lab[r]
    return next(iter(lab.values()), "")


def to_rows(model, fs, hint=None, glob_hint=None, rcept_no=""):
    """Rows shaped like fnlttSinglAcntAll's list for one fs (CFS or OFS). -> (rows, info)"""
    hint = hint or {"sj": {}, "nm": {}, "loose": {}}
    glob_hint = glob_hint or {"sj": {}, "nm": {}}
    ctx, fye = model["ctx"], model["fye"]
    member = FS_MEMBER[fs]
    has_axis = any(FS_AXIS in c["dims"] for c in ctx.values())
    ok_ctx = {}
    for k, c in ctx.items():
        d = c["dims"]
        if has_axis:
            if d != {FS_AXIS: member}:
                continue
        elif d or fs != "OFS":            # no 연결/별도 axis at all: plain contexts are the company's only statements
            continue
        col = column_of(c, fye)
        if col is not None:
            ok_ctx[k] = (col, "i" if c["instant"] else "d")
    roles = model.get("pre_roles") or set()
    suf = "0" if fs == "CFS" else "5"
    has_is = any(re.search(r"role-D3\d{4}" + suf + r"$", r) for r in roles)
    has_cis = any(re.search(r"role-D4\d{4}" + suf + r"$", r) for r in roles)
    by = collections.OrderedDict()
    conflicts = 0
    for f in model["facts"]:
        if f["ctx"] not in ok_ctx:
            continue
        col, ptype = ok_ctx[f["ctx"]]
        key = (f["pfx"], f["loc"])
        e = by.setdefault(key, {"vals": [None, None, None], "dec": [None, None, None], "ptype": ptype,
                                "units": set(), "f": f})
        e["units"].add(model["units"].get(f["unit"]))
        if f["v"] is None:
            continue
        old = e["vals"][col]
        if old is not None and abs(old - f["v"]) > 0.5:
            conflicts += 1
            dec_new = _dec(f["dec"])
            if dec_new <= _dec(e["dec"][col]):
                continue
        e["vals"][col], e["dec"][col] = f["v"], f["dec"]
    rows, unplaced, how = [], 0, collections.Counter()
    for (pfx, loc), e in by.items():
        if all(v is None for v in e["vals"]):
            continue
        f = e["f"]
        aid = element_id(f)
        eid = f"{pfx}_{loc}" if pfx else loc
        label = _pick_label(model["labels"], eid)
        if aid == NO_ID:
            m = re.match(r"udf_([A-Z]{2})_", loc)
            sjs = list(UDF.get(m.group(1), [])) if m else []
            if sjs == ["IS"] and has_cis and not has_is:
                sjs = ["CIS"]
            if sjs:
                how["udf"] += 1
            elif label and hint["loose"].get(label):
                sjs = [s for s in hint["loose"][label]]
                how["reply_name"] += 1
            else:
                sjs = ["BS"] if e["ptype"] == "i" else (["CIS"] if has_cis and not has_is else ["IS"]) + ["CF"]
                how["period_type"] += 1
                unplaced += 1
        else:
            a = norm(aid)
            sjs = list(hint["sj"].get(a) or [])
            if sjs:
                how["reply"] += 1
            else:
                sjs = list(glob_hint["sj"].get(a) or [])
                if sjs:
                    how["cache"] += 1
                else:
                    sjs = ["BS"] if e["ptype"] == "i" else ["IS"]
                    how["period_type"] += 1
                    unplaced += 1
            sjs = [s for s in sjs if s != "SCE"] or (["BS"] if e["ptype"] == "i" else ["IS"])
        cur = next((u for u in e["units"] if u), None)
        for s in sjs:
            if aid == NO_ID:
                name = label or loc
            else:
                a = norm(aid)
                name = hint["nm"].get((a, s)) or label or glob_hint["nm"].get(f"{a}|{s}") or loc
            rows.append({"rcept_no": rcept_no, "sj_div": s, "account_id": aid, "account_nm": name,
                         "account_detail": "-", "element": eid,
                         **{c: _fmt(v) for c, v in zip(COLS, e["vals"])}, "currency": cur or "",
                         "ord": str(len(rows) + 1)})
    info = {"fs": fs, "fye": fye.isoformat(), "contexts": len(ok_ctx), "elements": len(by), "rows": len(rows),
            "unplaced": unplaced, "conflicts": conflicts, "how": dict(how), "has_axis": has_axis}
    return rows, info


def _dec(d):
    if d is None:
        return -99
    if str(d).upper() == "INF":
        return 99
    try:
        return int(d)
    except ValueError:
        return -99


def _fmt(v):
    if v is None:
        return ""
    return str(int(v)) if float(v).is_integer() else repr(v)


def files_of_zip_bytes(b):
    z = zipfile.ZipFile(io.BytesIO(b))
    return {n: z.read(n) for n in z.namelist()}
