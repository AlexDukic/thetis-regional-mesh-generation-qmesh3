# `mesh_utils`

Small shared utilities for the example meshes in this repository.

At the moment this package exists mainly to bridge a few compatibility gaps
between the example scripts, modern `gmsh`, and the local `qmesh3` workflow.
The mesh-generation scripts still build their geometry through `qmesh3`, but
they call a helper here when it is time to write and mesh the generated
`.geo` file.

## Why this package exists

The examples in this repository were written around older `qmesh` / `gmsh`
behaviour. Running them today with `qmesh3` can fail for a few practical
reasons:

- current `gmsh` writes `.msh` v4 by default, while `qmesh3.readGmsh()` expects
  the older `msh2` format
- some generated one-spline loops are left open in the `.geo` file
- some generated splines contain repeated consecutive control points, which can
  make small loops or inserted regions degenerate

The helper in this package normalizes those cases before `gmsh` is called.

## Public API

### `write_compatible_gmsh_mesh(...)`

This is the only public function exported by `mesh_utils`.

It:

- asks the `qmesh3` domain object to write its `.geo` and `.fld` files
- patches a few known geometry issues in the generated `.geo`
- runs `gmsh` with `-format msh2` so the result can be read back by `qmesh3`

## Typical usage

```python
from mesh_utils import write_compatible_gmsh_mesh

write_compatible_gmsh_mesh(
    domain,
    geo_filename="example.geo",
    fld_filename="example.fld",
    msh_filename="example.msh",
)
```

## Relation to `qmesh3`

This package does not replace `qmesh3`. It is a thin compatibility layer used
by the example scripts in this repository when they run with the local
`qmesh3` interpreter, for example:

```bash
~/qmesh3/qmesh/bin/python circular_mesh/idealised_mesh_generation_3.py
```

The geometry, loops, polygons, gradation rasters, and mesh-domain objects are
still created through `qmesh3`; `mesh_utils` only helps with the final
`gmsh` write/mesh step.
