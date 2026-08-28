#!/usr/bin/env python3
"""Generate the rl_-prefixed compatibility layer from raylib.h.

The generator deliberately keeps raylib's public types, enums and constants
upstream-owned. The generated public header simply includes raylib.h and adds
rl_* declarations; the generated C file forwards those calls to raylib.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def parse_declarations(source: str) -> list[dict[str, str | bool]]:
    """Parse one-line RLAPI declarations without making assumptions about pointer spacing."""
    clean = mask_comments(source)
    declarations: list[dict[str, str | bool]] = []

    for line in clean.splitlines():
        line = line.strip()
        if not line.startswith("RLAPI ") or not line.endswith(";"):
            continue

        declaration = line[len("RLAPI "):-1].strip()
        open_paren = declaration.find("(")
        if open_paren < 0:
            continue

        head = declaration[:open_paren].rstrip()
        params = declaration[open_paren + 1:]

        name_match = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\s*$", head)
        if not name_match:
            continue

        name = name_match.group(1)
        ret = head[:name_match.start()].strip()
        params = params.rsplit(")", 1)[0].strip()

        if not ret:
            raise ValueError(f"could not determine return type for {name}")

        declarations.append(
            {
                "name": name,
                "ret": " ".join(ret.split()),
                "params": " ".join(params.split()),
                "variadic": "..." in params,
            }
        )

    if not declarations:
        raise ValueError("no RLAPI declarations found in raylib.h")

    return declarations



def mask_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", lambda m: " " * len(m.group(0)), text, flags=re.DOTALL)
    text = re.sub(r"//.*?$", lambda m: " " * len(m.group(0)), text, flags=re.MULTILINE)
    return text


def split_params(params: str) -> list[str]:
    params = params.strip()
    if not params or params == "void":
        return []

    parts: list[str] = []
    start = 0
    depth = 0
    quote: str | None = None
    escaped = False

    for i, ch in enumerate(params):
        if quote is not None:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            continue

        if ch in "'\"":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(params[start:i].strip())
            start = i + 1

    parts.append(params[start:].strip())
    return parts


def parameter_name(param: str) -> str:
    param = param.strip()
    match = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]*\])?$", param)
    if not match:
        raise ValueError(f"cannot determine parameter name: {param!r}")
    return match.group(1)



def generate_header(declarations: list[dict[str, str | bool]], version: str) -> str:
    lines = [
        "/**********************************************************************************************\n",
        "*\n",
        f"*   raylib_ns {version} - rl_-prefixed compatibility layer for raylib\n",
        "*\n",
        "*   Based on raylib v6.0.\n",
        "*   Original raylib copyright (c) 2013-2026 Ramon Santamaria (@raysan5)\n",
        "*\n",
        "*   Modified by Swayie.\n",
        "*\n",
        "*   raylib_ns does not redefine raylib's public types, enums or constants.\n",
        "*   It includes the original raylib.h and adds rl_* forwarding functions.\n",
        "*\n",
        "*   raylib remains under its original zlib/libpng license.\n",
        "*   raylib_ns source written by Swayie is distributed under the MIT license.\n",
        "*\n",
        "**********************************************************************************************/\n",
        "\n",
        "#ifndef RAYLIB_NS_H\n",
        "#define RAYLIB_NS_H\n",
        "\n",
        "#include <raylib.h>\n",
        "\n",
        "#if defined(_WIN32)\n",
        "    #if defined(RAYLIB_NS_BUILD_SHARED)\n",
        "        #define RLNSAPI __declspec(dllexport)\n",
        "    #else\n",
        "        #define RLNSAPI\n",
        "    #endif\n",
        "#elif defined(__GNUC__) || defined(__clang__)\n",
        "    #define RLNSAPI __attribute__((visibility(\"default\")))\n",
        "#else\n",
        "    #define RLNSAPI\n",
        "#endif\n",
        "\n",
        "/* raylib compatibility macros with rl_ equivalents. */\n",
        "#define rl_GetMouseRay rl_GetScreenToWorldRay\n",
        "#define rl_MOUSE_LEFT_BUTTON MOUSE_BUTTON_LEFT\n",
        "#define rl_MOUSE_RIGHT_BUTTON MOUSE_BUTTON_RIGHT\n",
        "#define rl_MOUSE_MIDDLE_BUTTON MOUSE_BUTTON_MIDDLE\n",
        "\n",
        "#if defined(__cplusplus)\n",
        'extern "C" {\n',
        "#endif\n",
        "\n",
    ]

    for decl in declarations:
        name = str(decl["name"])
        ret = str(decl["ret"])
        params = str(decl["params"])
        if bool(decl["variadic"]):
            lines.append(f"/* Variadic API: forwarded as a macro because C cannot portably re-forward ellipsis arguments. */\n")
            lines.append(f"#define rl_{name} {name}\n\n")
        else:
            lines.append(f"RLNSAPI {ret} rl_{name}({params});\n")

    lines += [
        "\n",
        "#if defined(__cplusplus)\n",
        "}\n",
        "#endif\n",
        "\n",
        "#endif /* RAYLIB_NS_H */\n",
    ]
    return "".join(lines)


def generate_source(declarations: list[dict[str, str | bool]], version: str) -> str:
    lines = [
        "/**********************************************************************************************\n",
        "*\n",
        f"*   raylib_ns {version} - rl_-prefixed compatibility implementation\n",
        "*\n",
        "*   Original raylib copyright (c) 2013-2026 Ramon Santamaria (@raysan5)\n",
        "*   Modified by Swayie.\n",
        "*\n",
        "*   Every non-variadic RLAPI function is exposed as a real rl_* symbol and\n",
        "*   forwards directly to the corresponding raylib function.\n",
        "*\n",
        "**********************************************************************************************/\n",
        "\n",
        '#include "raylib_ns.h"\n',
        "\n",
    ]

    for decl in declarations:
        if bool(decl["variadic"]):
            continue

        name = str(decl["name"])
        ret = str(decl["ret"])
        params = str(decl["params"])
        names = [parameter_name(p) for p in split_params(params)]
        args = ", ".join(names)
        call = f"{name}({args})"

        lines.append(f"RLNSAPI {ret} rl_{name}({params})\n")
        lines.append("{\n")
        if ret == "void":
            lines.append(f"    {call};\n")
        else:
            lines.append(f"    return {call};\n")
        lines.append("}\n\n")

    return "".join(lines)


def main() -> int:
    if len(sys.argv) != 3:
        print(f"usage: {Path(sys.argv[0]).name} /path/to/raylib.h /output/dir", file=sys.stderr)
        return 2

    raylib_header = Path(sys.argv[1]).resolve()
    out_dir = Path(sys.argv[2]).resolve()

    if not raylib_header.is_file():
        print(f"error: raylib header not found: {raylib_header}", file=sys.stderr)
        return 1

    source = raylib_header.read_text(encoding="utf-8")
    declarations = parse_declarations(source)

    version_match = re.search(r'#define\s+RAYLIB_VERSION\s+"([^"]+)"', source)
    raylib_version = version_match.group(1) if version_match else "unknown"

    if raylib_version.split(".")[:2] != ["6", "0"]:
        print(
            f"warning: this project targets raylib 6.0; detected {raylib_version}",
            file=sys.stderr,
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    header_path = out_dir / "raylib_ns.h"
    source_path = out_dir / "raylib_ns.c"

    project_version = "0.1.0"
    header_path.write_text(generate_header(declarations, project_version), encoding="utf-8")
    source_path.write_text(generate_source(declarations, project_version), encoding="utf-8")

    variadic = sum(bool(d["variadic"]) for d in declarations)
    wrappers = len(declarations) - variadic

    print(f"raylib version: {raylib_version}")
    print(f"RLAPI functions: {len(declarations)}")
    print(f"real wrappers: {wrappers}")
    print(f"variadic aliases: {variadic}")
    print(f"generated: {header_path}")
    print(f"generated: {source_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
