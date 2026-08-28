# raylib_ns

`raylib_ns` is a small C compatibility layer for **raylib 6.0** that exposes
raylib's public functions with an `rl_` prefix.

It exists for projects that want a predictable function namespace without
forking raylib or changing raylib's public data types.

```c
#include <raylib_ns.h>

int main(void)
{
    rl_InitWindow(800, 450, "raylib_ns");
    rl_SetTargetFPS(60);

    while (!rl_WindowShouldClose())
    {
        rl_BeginDrawing();
        rl_ClearBackground(RAYWHITE);
        rl_DrawText("Hello from raylib_ns", 245, 200, 30, BLACK);
        rl_EndDrawing();
    }

    rl_CloseWindow();
    return 0;
}
```

## What changes

Functions are exposed as `rl_*` wrappers:

```text
InitWindow          -> rl_InitWindow
CloseWindow         -> rl_CloseWindow
BeginDrawing        -> rl_BeginDrawing
DrawText            -> rl_DrawText
LoadTexture         -> rl_LoadTexture
LoadModel           -> rl_LoadModel
PlaySound           -> rl_PlaySound
```

raylib's `Color`, `Vector2`, `Texture2D`, enums, constants and other public
types are **not duplicated**. `raylib_ns.h` includes the original `raylib.h`.

This is a prefix-based C API namespace, not a C++ namespace.

## Variadic functions

`TraceLog` and `TextFormat` cannot be portably forwarded through a C wrapper
because standard C has no way to pass an existing `va_list` to their `...`
parameter. They are therefore exposed as direct compatibility macros:

```c
rl_TraceLog(...)   /* calls TraceLog(...) */
rl_TextFormat(...) /* calls TextFormat(...) */
```

All other `RLAPI` functions receive real `rl_*` wrapper symbols.

## Requirements

- raylib 6.0 installed and visible to `pkg-config`
- C99 compiler
- GNU Make
- Python 3
- `pkg-config`

Check raylib:

```bash
pkg-config --modversion raylib
```

Expected version:

```text
6.0
```

## Build

The source of truth is the raylib header installed on the target system. The
build generates `raylib_ns.h` and `raylib_ns.c` automatically, so the project
does not duplicate raylib's public type definitions.

Build everything:

```bash
make
```

Build the static library:

```bash
make static
```

Build the shared library:

```bash
make shared
```

Build the example:

```bash
make example
```

Build artifacts are written under `build/`:

```text
build/
├── generated/
│   ├── raylib_ns.h
│   └── raylib_ns.c
├── lib/
│   ├── libraylib_ns.a
│   └── libraylib_ns.so
├── obj/
│   └── raylib_ns.o
└── bin/
    └── raylib_ns_example
```

## Manual compilation

After generation, the equivalent commands are:

```bash
gcc -std=c99 -O2 -Wall -Wextra -fPIC \
    $(pkg-config --cflags raylib) \
    -Ibuild/generated \
    -c build/generated/raylib_ns.c \
    -o build/obj/raylib_ns.o
```

Static library:

```bash
ar rcs build/lib/libraylib_ns.a build/obj/raylib_ns.o
```

Shared library:

```bash
gcc -shared -Wl,-soname,libraylib_ns.so.0 \
    -o build/lib/libraylib_ns.so \
    build/obj/raylib_ns.o \
    $(pkg-config --libs raylib)
```

Example:

```bash
gcc -std=c99 -O2 -Wall -Wextra \
    -Ibuild/generated \
    examples/basic.c \
    -Lbuild/lib -lraylib_ns \
    $(pkg-config --cflags --libs raylib) \
    -Wl,-rpath,'$ORIGIN/../lib' \
    -o build/bin/raylib_ns_example
```

## Install

The default prefix is `/usr/local`.

```bash
sudo make install
```

This installs:

```text
<prefix>/include/raylib_ns.h
<prefix>/lib/libraylib_ns.a
<prefix>/lib/libraylib_ns.so
<prefix>/lib/pkgconfig/raylib_ns.pc
```

To install somewhere else:

```bash
make PREFIX="$HOME/.local" install
```

Then make sure your environment can find the installed package and shared
library when needed.

Uninstall:

```bash
sudo make uninstall
```

## Updating to another raylib header

`raylib_ns` intentionally generates its public wrapper API from `raylib.h`.
To point the build at another header:

```bash
make RAYLIB_HEADER=/path/to/raylib.h
```

The generator reports the detected raylib version and the number of wrapped
functions. The project is developed against raylib 6.0.

## API generation

The generator is available directly:

```bash
python3 tools/generate_raylib_ns.py /path/to/raylib.h build/generated
```

It produces only wrapper declarations and forwarding functions. It does not
copy or redefine raylib's structs, enums or constants.

## License

The `raylib_ns` code written by Swayie is licensed under the MIT License.

The underlying raylib project remains under its own zlib/libpng license. See
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
