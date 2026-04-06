#!/usr/bin/env python3
"""
Translate ISO 3864-1 safety sign examples from English to German.
Removes English text (vector glyph paths) and adds German <text> elements.
Font: Helvetica Bold (ISO 3098 equivalent per ISO 3864-1).
"""

import xml.etree.ElementTree as ET
import re
import os
import shutil

ET.register_namespace('', 'http://www.w3.org/2000/svg')
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
ET.register_namespace('inkscape', 'http://www.inkscape.org/namespaces/inkscape')
ET.register_namespace('sodipodi', 'http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd')
ET.register_namespace('rdf', 'http://www.w3.org/1999/02/22-rdf-syntax-ns#')
ET.register_namespace('cc', 'http://creativecommons.org/ns#')
ET.register_namespace('dc', 'http://purl.org/dc/elements/1.1/')

SVG_NS = 'http://www.w3.org/2000/svg'
FONT = "Helvetica, Arial, 'Liberation Sans', sans-serif"

TRANSLATIONS = {
    'ISO_3864-1_Mandatory_Example_A001.svg': {'type':'A', 'de':['Kopfschutz','benutzen']},
    'ISO_3864-1_Mandatory_Example_A002.svg': {'type':'A', 'de':['Augenschutz','benutzen']},
    'ISO_3864-1_Mandatory_Example_A003.svg': {'type':'A', 'de':['Atemschutz','benutzen']},
    'ISO_3864-1_Mandatory_Example_A004.svg': {'type':'A', 'de':['Warnweste','tragen']},
    'ISO_3864-1_Mandatory_Example_B001.svg': {'type':'B', 'de':['Brandschutztür','nachts verschlossen','halten']},
    'ISO_3864-1_Mandatory_Example_B002.svg': {'type':'B', 'de':['Staplerfahrer:','Sicherheitsgurte','anlegen']},
    'ISO_3864-1_Mandatory_Example_B003.svg': {'type':'B', 'de':['Abfälle nur in','diesen Behälter','werfen']},
    'ISO_3864-1_Mandatory_Example_B004.svg': {'type':'B', 'de':['Alle Besucher müssen','sich am Empfang','anmelden']},
    'ISO_3864-1_Warning_Example_A001.svg':   {'type':'A', 'de':['HOCHSPANNUNG','LEBENSGEFAHR']},
    'ISO_3864-1_Warning_Example_A002.svg':   {'type':'A', 'de':['Übersteigschutz']},
    'ISO_3864-1_Warning_Example_A003.svg':   {'type':'A', 'de':['Belüftetes Wasser']},
    'ISO_3864-1_Warning_Example_A004.svg':   {'type':'A', 'de':['Batterien werden','geladen']},
    'ISO_3864-1_Warning_Example_B001.svg':   {'type':'B', 'de':['CO2-Löschanlage','in Betrieb.','Im Brandfall Bereich','sofort verlassen.']},
    'ISO_3864-1_Warning_Example_B002.svg':   {'type':'B', 'de':['Gefahr durch','Lichtbogen und','Druckwelle']},
    'ISO_3864-1_Warning_Example_B003.svg':   {'type':'B', 'de':['Magnet ist immer','eingeschaltet']},
    'ISO_3864-1_Warning_Example_B004.svg':   {'type':'B', 'de':['Lager für','brennbare Stoffe']},
    'ISO_3864-1_Prohibition_Example_A001.svg': {'type':'A', 'de':['Im Brandfall Aufzug','nicht benutzen']},
    'ISO_3864-1_Prohibition_Example_A002.svg': {'type':'A', 'de':['Gerüst nicht','benutzen']},
    'ISO_3864-1_Prohibition_Example_A003.svg': {'type':'A', 'de':['In diesem Bereich','Rauchen verboten']},
    'ISO_3864-1_Prohibition_Example_A004.svg': {'type':'A', 'de':['Zutritt für Kinder','verboten']},
    'ISO_3864-1_Prohibition_Example_B001.svg': {'type':'B', 'de':['Keine Handschuhe','tragen. Bewegliche','Teile. Einzugsgefahr.']},
    'ISO_3864-1_Prohibition_Example_B002.svg': {'type':'B', 'de':['Absperrung nicht','übersteigen']},
    'ISO_3864-1_Prohibition_Example_B003.svg': {'type':'B', 'de':['Notausgang nicht','versperren']},
    'ISO_3864-1_Prohibition_Example_B004.svg': {'type':'B', 'de':['Aufzug nur','für Lasten']},
    'ISO_3864-1_Evacuation_safety_Example_B001.svg': {'type':'B', 'de':['Not-Halt']},
    'ISO_3864-1_Evacuation_safety_Example_B002.svg': {'type':'B', 'de':['Erste Hilfe']},
    'ISO_3864-1_Evacuation_safety_Example_B003.svg': {'type':'B', 'de':['Notdusche']},
    'ISO_3864-1_Evacuation_safety_Example_B004.svg': {'type':'B', 'de':['Augen-','notdusche']},
    'ISO_3864-1_Fire_safety_example_B001.svg': {'type':'B', 'de':['Sprinkler-','Absperrventil']},
    'ISO_3864-1_Fire_safety_example_B002.svg': {'type':'B', 'de':['Feuerlöscher für','Elektrobrände']},
    'ISO_3864-1_Fire_safety_example_B003.svg': {'type':'B', 'de':['Feuerwehr-','aufzug']},
    'ISO_3864-1_Fire_safety_example_B004.svg': {'type':'B', 'de':['Fluchtleiter']},
}

TEXT_BG_COLORS = {'#24578e','#f6bd16','#f8a81b','#d01f46','#008855'}


def parse_rect_path(d):
    """Parse path 'd' that draws a rectangle -> (x, y, w, h) or None."""
    m = re.match(
        r'[Mm]\s*([-\d.]+)[,\s]+([-\d.]+)\s+[Hh]\s*([-\d.]+)\s+[Vv]\s*([-\d.]+)\s+[Hh]\s*([-\d.]+)', d.strip())
    if not m:
        return None
    x1, y1, x2, vy, _ = [float(v) for v in m.groups()]
    x = min(x1, x2); w = abs(x2 - x1)
    if ' V ' in d or '\nV' in d or '\tV' in d:
        h = abs(vy - y1); y = min(y1, vy)
    else:  # lowercase v = relative
        h = abs(vy); y = y1
    return (x, y, w, h) if w > 10 and h > 10 else None


def find_parent(root, target):
    """Find parent element of target."""
    for p in root.iter():
        for c in p:
            if c is target:
                return p
    return None


def find_text_rect_and_transform(root, ns, sign_type):
    """Find the text background rect and its parent transform."""
    tag_path = f'{{{ns}}}path' if ns else 'path'
    candidates = []

    for elem in root.iter(tag_path):
        fill = (elem.get('fill') or '').strip().lower()
        fill_op = elem.get('fill-opacity', '')
        d = elem.get('d', '')
        if fill in TEXT_BG_COLORS and fill_op == '1':
            rect = parse_rect_path(d)
            if rect:
                # Get parent transform
                parent = find_parent(root, elem)
                transform = ''
                if parent is not None:
                    transform = parent.get('transform', '')
                candidates.append({
                    'x': rect[0], 'y': rect[1], 'w': rect[2], 'h': rect[3],
                    'fill': fill, 'transform': transform
                })

    if not candidates:
        return None, ''

    if sign_type == 'A':
        best = max(candidates, key=lambda r: r['y'])
    else:
        best = max(candidates, key=lambda r: r['w'] * r['h'])

    return best, best['transform']


def is_text_glyph_group(elem, ns, ry_min, ry_max):
    """Check if a <g> element is a text glyph group."""
    tag_g = f'{{{ns}}}g' if ns else 'g'
    fill = (elem.get('fill') or '').upper()
    fill_op = elem.get('fill-opacity', '')
    if fill_op != '1' or fill not in ('#FFFFFF', '#000000'):
        return False
    for inner in elem:
        transform = inner.get('transform', '')
        tm = re.search(r'translate\(\s*([-\d.]+)[,\s]+([-\d.]+)', transform)
        if tm:
            ty = float(tm.group(2))
            if ry_min <= ty <= ry_max:
                return True
    return False


def remove_text_glyphs(root, ns, text_rect):
    """Remove text glyph groups - searches both direct children and nested containers."""
    tag_g = f'{{{ns}}}g' if ns else 'g'
    removed = 0
    ry_min = text_rect['y'] - 20
    ry_max = text_rect['y'] + text_rect['h'] + 20

    # Strategy 1: Direct children of root with fill-opacity=1
    to_remove = []
    for child in list(root):
        if child.tag != tag_g:
            continue
        if is_text_glyph_group(child, ns, ry_min, ry_max):
            to_remove.append(child)

    for elem in to_remove:
        root.remove(elem)
        removed += len(to_remove)

    if removed > 0:
        return removed

    # Strategy 2: Text glyphs nested inside a container <g> (like B003)
    # Find any root-level <g> that contains child <g> elements with fill-opacity=1
    for container in list(root):
        if container.tag != tag_g:
            continue
        glyph_children = [c for c in container if c.tag == tag_g
                          and is_text_glyph_group(c, ns, ry_min, ry_max)]
        if len(glyph_children) > 5:  # Likely a text container (many individual char glyphs)
            root.remove(container)
            removed = len(glyph_children)
            break

    return removed


def get_text_color(filename):
    return '#000000' if 'Warning' in filename else '#ffffff'


def add_text(root, ns, lines, text_rect, transform, sign_type, filename):
    """Add German text with correct positioning and transform."""
    color = get_text_color(filename)
    tag_text = f'{{{ns}}}text' if ns else 'text'
    tag_g = f'{{{ns}}}g' if ns else 'g'

    rx, ry, rw, rh = text_rect['x'], text_rect['y'], text_rect['w'], text_rect['h']
    n = len(lines)

    if sign_type == 'A':
        cx = rx + rw / 2
        if n == 1:
            fs = rh * 0.33; baselines = [ry + rh * 0.62]
        else:
            fs = rh * 0.27; baselines = [ry + rh * 0.38, ry + rh * 0.72]
        anchor = 'middle'
        text_x = cx
    else:
        text_x = rx + rw * 0.05
        if n == 1:
            fs = rh * 0.30; baselines = [ry + rh * 0.58]
        elif n == 2:
            fs = rh * 0.24; baselines = [ry + rh * 0.40, ry + rh * 0.72]
        elif n == 3:
            fs = rh * 0.19; baselines = [ry + rh * 0.28, ry + rh * 0.54, ry + rh * 0.80]
        else:
            fs = rh * 0.15; baselines = [ry + rh * 0.22, ry + rh * 0.42, ry + rh * 0.62, ry + rh * 0.82]
        anchor = 'start'

    for i, line in enumerate(lines):
        g = ET.SubElement(root, tag_g)
        if transform:
            g.set('transform', transform)
        t = ET.SubElement(g, tag_text)
        t.set('x', f'{text_x:.2f}')
        t.set('y', f'{baselines[i]:.2f}')
        t.set('fill', color)
        t.set('font-family', FONT)
        t.set('font-size', f'{fs:.2f}px')
        t.set('font-weight', 'bold')
        if sign_type == 'A':
            t.set('text-anchor', 'middle')
        t.text = line


def process_file(src_path, dst_path, translation):
    tree = ET.parse(src_path)
    root = tree.getroot()
    ns = root.tag.split('}')[0][1:] if root.tag.startswith('{') else ''
    sign_type = translation['type']
    filename = os.path.basename(src_path)

    text_rect, transform = find_text_rect_and_transform(root, ns, sign_type)
    if not text_rect:
        print(f"  WARNING: No text rect in {filename}")
        return False

    removed = remove_text_glyphs(root, ns, text_rect)
    add_text(root, ns, translation['de'], text_rect, transform, sign_type, filename)

    tree.write(dst_path, xml_declaration=True, encoding='UTF-8')
    print(f"  OK: {filename} (removed {removed} glyphs, transform='{transform}')")
    return True


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    src_dir = os.path.join(base, 'iso-7010-svg', 'signs-EN')
    dst_dir = os.path.join(base, 'iso-7010-svg', 'signs-DE')
    os.makedirs(dst_dir, exist_ok=True)

    ok = err = 0
    for fn, tr in sorted(TRANSLATIONS.items()):
        src = os.path.join(src_dir, fn)
        dst = os.path.join(dst_dir, fn)
        if not os.path.exists(src):
            print(f"  SKIP: {fn}"); continue
        try:
            if process_file(src, dst, tr): ok += 1
            else: err += 1
        except Exception as e:
            print(f"  ERROR: {fn}: {e}"); err += 1

    # Copy multi-message
    ms = os.path.join(base, 'iso-7010-svg-DE', 'ISO_7010_-_Multi_Message_-_Entzündlich.svg')
    if os.path.exists(ms):
        shutil.copy2(ms, os.path.join(dst_dir, 'ISO_7010_-_Multi_Message_-_Entzündlich.svg'))
        ok += 1; print("  OK: Multi-Message")

    print(f"\nDone! OK: {ok}, Errors: {err}")

if __name__ == '__main__':
    main()
