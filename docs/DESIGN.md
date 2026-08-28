# Design

`raylib_ns` intentionally sits one layer above raylib instead of modifying
raylib itself.

```text
application
    |
    v
raylib_ns.h
    |
    +-- raylib types/enums/constants from raylib.h
    |
    +-- rl_* declarations
    |
    v
libraylib_ns
    |
    +-- rl_InitWindow -> InitWindow
    +-- rl_DrawText   -> DrawText
    +-- rl_LoadModel  -> LoadModel
    +-- ...
    |
    v
libraylib
```

This makes the namespace layer easy to update when raylib changes and avoids
copying raylib's data-model declarations into a second, conflicting header.
