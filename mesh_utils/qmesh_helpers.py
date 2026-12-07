"""
Compatibility helpers for running the example meshes with the local qmesh3
interpreter and a modern gmsh installation.
"""

import re
import subprocess

BSPLINE_PATTERN = re.compile(r'^(BSpline\(\s*\d+\s*\)\s*=\s*\{)([^}]*)(\};\s*)$')
LINE_LOOP_PATTERN = re.compile(r'^Line Loop\(\s*\d+\s*\)\s*=\s*\{([^}]*)\};\s*$')


def write_compatible_gmsh_mesh(domain, geo_filename, fld_filename, msh_filename, algorithm='del2d'):
    """
    Write qmesh geometry/field files, normalize a few qmesh geo quirks, and
    invoke gmsh in a format that qmesh3 can read back.
    """
    domain.writeGmshFiles(geo_filename, fld_filename)

    with open(geo_filename, 'r', encoding='utf-8') as geo_file:
        lines = geo_file.readlines()

    loop_curve_ids = set()
    for line in lines:
        match = LINE_LOOP_PATTERN.match(line.strip())
        if match is None:
            continue

        curve_ids = [curve_id.strip() for curve_id in match.group(1).split(',') if curve_id.strip()]
        # Only single-curve loops should be auto-closed here. Multi-curve loops
        # represent explicit boundaries and should keep their original topology.
        if len(curve_ids) == 1:
            loop_curve_ids.add(curve_ids[0].lstrip('-'))

    updated_lines = []
    changed = False

    for line in lines:
        stripped_line = line.strip()
        match = BSPLINE_PATTERN.match(stripped_line)
        if match is None:
            updated_lines.append(line)
            continue

        point_ids = [point_id.strip() for point_id in match.group(2).split(',') if point_id.strip()]
        deduplicated_point_ids = []
        for point_id in point_ids:
            # qmesh can emit repeated control-point ids inside a spline. gmsh
            # will read the geometry, but these repeats can leave inserted
            # regions or tiny loops degenerate at mesh time.
            if not deduplicated_point_ids or deduplicated_point_ids[-1] != point_id:
                deduplicated_point_ids.append(point_id)
        point_ids = deduplicated_point_ids

        curve_id_match = re.search(r'BSpline\(\s*(\d+)\s*\)', match.group(1))
        # Some examples produce a one-spline loop whose final point is omitted.
        # Closing only those loops fixes the circular-style cases without
        # accidentally closing open boundary segments.
        if curve_id_match is not None and curve_id_match.group(1) in loop_curve_ids and point_ids and point_ids[0] != point_ids[-1]:
            point_ids.append(point_ids[0])

        normalized_line = f"{match.group(1)}{', '.join(point_ids)}{match.group(3)}"
        if normalized_line != stripped_line:
            if line.endswith('\n'):
                normalized_line += '\n'
            line = normalized_line
            changed = True

        updated_lines.append(line)

    if changed:
        with open(geo_filename, 'w', encoding='utf-8') as geo_file:
            geo_file.writelines(updated_lines)

    # qmesh3.readGmsh expects the older msh2 format, while current gmsh writes
    # v4 by default.
    subprocess.run(
        ['gmsh', '-2', '-algo', algorithm, '-format', 'msh2', geo_filename, '-o', msh_filename],
        check=True,
    )
