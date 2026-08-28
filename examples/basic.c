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
        rl_DrawFPS(10, 10);
        rl_EndDrawing();
    }

    rl_CloseWindow();
    return 0;
}
