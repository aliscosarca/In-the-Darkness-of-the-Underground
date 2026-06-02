import math
import random
import time
import tkinter as tk
from collections import deque


WIDTH = 960
HEIGHT = 600
TILE = 48

MAP = [
    "####################",
    "#E......#.......#..#",
    "#.####..#.#####.#..#",
    "#....#..#.....#.#..#",
    "####.#.#####..#.#..#",
    "#....#.....#..#....#",
    "#.########.#.#####.#",
    "#........#.#.....#.#",
    "#.######.#.#####.#.#",
    "#......#.........#.#",
    "#.####.###########.#",
    "#..................#",
    "####################",
]


class Body:
    def __init__(self, x, y, radius):
        self.x = x
        self.y = y
        self.radius = radius


class Fuse:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.found = False


class HorrorGame:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Subsolul 03 - Python")
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(
            self.root,
            width=WIDTH,
            height=HEIGHT,
            bg="#020303",
            highlightthickness=0,
        )
        self.canvas.pack()

        self.keys = set()
        self.started = False
        self.ended = False
        self.last_time = time.perf_counter()

        self.reset()
        self.bind_events()
        self.loop()

    def reset(self):
        self.player = Body(2.4 * TILE, 1.5 * TILE, 11)
        self.monster = Body(18.3 * TILE, 11.5 * TILE, 14)
        self.monster_awake = False
        self.monster_path = []
        self.repath_timer = 0

        self.fuses = [
            Fuse(17.5 * TILE, 1.5 * TILE),
            Fuse(2.5 * TILE, 9.5 * TILE),
            Fuse(16.5 * TILE, 11.5 * TILE),
        ]

        self.collected = 0
        self.battery = 100
        self.flashlight = True
        self.message = "Gaseste cele 3 sigurante."
        self.message_timer = 0
        self.ended = False
        self.jumpscare_timer = 0

    def bind_events(self):
        self.root.bind("<KeyPress>", self.key_down)
        self.root.bind("<KeyRelease>", self.key_up)
        self.root.bind("<Button-1>", self.click)
        self.root.focus_set()

    def click(self, _event):
        if not self.started or self.ended:
            self.start_game()

    def key_down(self, event):
        key = event.keysym.lower()

        if key == "space" and (not self.started or self.ended):
            self.start_game()
            return

        if key == "f" and self.started and not self.ended and self.battery > 0:
            self.flashlight = not self.flashlight

        self.keys.add(key)

    def key_up(self, event):
        self.keys.discard(event.keysym.lower())

    def start_game(self):
        self.reset()
        self.started = True
        self.root.focus_set()

    def is_wall(self, x, y):
        col = int(x // TILE)
        row = int(y // TILE)

        if row < 0 or col < 0 or row >= len(MAP) or col >= len(MAP[0]):
            return True

        return MAP[row][col] == "#"

    def can_move(self, body, x, y):
        r = body.radius
        return not (
            self.is_wall(x - r, y - r)
            or self.is_wall(x + r, y - r)
            or self.is_wall(x - r, y + r)
            or self.is_wall(x + r, y + r)
        )

    def move_body(self, body, dx, dy):
        if self.can_move(body, body.x + dx, body.y):
            body.x += dx
        if self.can_move(body, body.x, body.y + dy):
            body.y += dy

    def distance(self, a, b):
        return math.hypot(a.x - b.x, a.y - b.y)

    def cell(self, body):
        return int(body.x // TILE), int(body.y // TILE)

    def find_path(self, start, goal):
        queue = deque([start])
        visited = {start: None}
        directions = ((1, 0), (-1, 0), (0, 1), (0, -1))

        while queue:
            current = queue.popleft()

            if current == goal:
                break

            for dx, dy in directions:
                next_cell = (current[0] + dx, current[1] + dy)
                col, row = next_cell

                if row < 0 or col < 0 or row >= len(MAP) or col >= len(MAP[0]):
                    continue
                if next_cell in visited or MAP[row][col] == "#":
                    continue

                visited[next_cell] = current
                queue.append(next_cell)

        if goal not in visited:
            return []

        path = []
        current = goal
        while current != start:
            col, row = current
            path.append(((col + 0.5) * TILE, (row + 0.5) * TILE))
            current = visited[current]

        path.reverse()
        return path

    def set_message(self, text, duration=2.5):
        self.message = text
        self.message_timer = duration

    def update_player(self, dt):
        dx = 0
        dy = 0

        if "w" in self.keys or "up" in self.keys:
            dy -= 1
        if "s" in self.keys or "down" in self.keys:
            dy += 1
        if "a" in self.keys or "left" in self.keys:
            dx -= 1
        if "d" in self.keys or "right" in self.keys:
            dx += 1

        if dx == 0 and dy == 0:
            return

        length = math.hypot(dx, dy)
        sprint = "shift_l" in self.keys or "shift_r" in self.keys
        speed = 188 if sprint else 135

        self.move_body(self.player, dx / length * speed * dt, dy / length * speed * dt)

        if sprint and self.flashlight:
            self.battery = max(0, self.battery - dt * 1.8)

    def update_monster(self, dt):
        if not self.monster_awake:
            return

        self.repath_timer -= dt
        if self.repath_timer <= 0 or not self.monster_path:
            self.monster_path = self.find_path(self.cell(self.monster), self.cell(self.player))
            self.repath_timer = 0.22

        if self.monster_path:
            target_x, target_y = self.monster_path[0]
        else:
            target_x, target_y = self.player.x, self.player.y

        dx = target_x - self.monster.x
        dy = target_y - self.monster.y
        length = max(math.hypot(dx, dy), 1)
        speed = 61 + self.collected * 17 + (14 if not self.flashlight else 0)

        self.move_body(self.monster, dx / length * speed * dt, dy / length * speed * dt)

        if self.monster_path and math.hypot(target_x - self.monster.x, target_y - self.monster.y) < 7:
            self.monster_path.pop(0)

        if self.distance(self.player, self.monster) < 27:
            self.lose_game()

    def update_fuses(self):
        for fuse in self.fuses:
            if fuse.found:
                continue

            if self.distance(self.player, fuse) < 27:
                fuse.found = True
                self.collected += 1
                self.monster_awake = True

                if self.collected == 3:
                    self.set_message("Curent restabilit. Fugi la usa de iesire!", 100)
                else:
                    self.set_message("Ai gasit o siguranta. Ceva s-a trezit...", 3)

    def update_flashlight(self, dt):
        if self.flashlight and self.battery > 0:
            self.battery = max(0, self.battery - dt * 0.72)

        if self.battery <= 0:
            self.flashlight = False

    def update(self, dt):
        if not self.started or self.ended:
            return

        self.update_player(dt)
        self.update_monster(dt)
        self.update_fuses()
        self.update_flashlight(dt)

        if self.message_timer > 0 and self.collected < 3:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.message = "Gaseste cele 3 sigurante."

        exit_body = Body(1.5 * TILE, 1.5 * TILE, 1)
        if self.collected == 3 and self.distance(self.player, exit_body) < 35:
            self.win_game()

    def lose_game(self):
        self.ended = True
        self.jumpscare_timer = 0.85

    def win_game(self):
        self.ended = True
        self.message = "Ai scapat. Usa s-a deschis."

    def camera(self):
        world_width = len(MAP[0]) * TILE
        world_height = len(MAP) * TILE

        x = max(0, min(self.player.x - WIDTH / 2, world_width - WIDTH))
        y = max(0, min(self.player.y - HEIGHT / 2, world_height - HEIGHT))

        return x, y

    def light_at(self, x, y):
        if not self.flashlight or self.battery <= 0:
            return 0.08

        radius = 130 + self.battery * 1.05
        dist = math.hypot(x - self.player.x, y - self.player.y)

        if dist >= radius:
            return 0.06

        return 0.2 + 0.8 * (1 - dist / radius)

    def shade(self, color, x, y, minimum=0.06):
        color = color.lstrip("#")
        factor = max(minimum, self.light_at(x, y))

        r = int(int(color[0:2], 16) * factor)
        g = int(int(color[2:4], 16) * factor)
        b = int(int(color[4:6], 16) * factor)

        return f"#{r:02x}{g:02x}{b:02x}"

    def draw_world(self, cam_x, cam_y):
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#070b0c", outline="")

        for row, line in enumerate(MAP):
            for col, char in enumerate(line):
                sx = col * TILE - cam_x
                sy = row * TILE - cam_y
                wx = col * TILE + TILE / 2
                wy = row * TILE + TILE / 2

                if char == "#":
                    base = "#1f2a2c" if (row + col) % 2 else "#172224"
                    fill = self.shade(base, wx, wy, 0.09)
                    outline = self.shade("#344244", wx, wy, 0.08)
                    self.canvas.create_rectangle(sx, sy, sx + TILE, sy + TILE, fill=fill, outline=outline)
                else:
                    base = "#151d1e" if (row + col) % 2 else "#111819"
                    fill = self.shade(base, wx, wy, 0.07)
                    self.canvas.create_rectangle(sx, sy, sx + TILE, sy + TILE, fill=fill, outline="")

        self.draw_exit(cam_x, cam_y)
        self.draw_fuses(cam_x, cam_y)
        self.draw_monster(cam_x, cam_y)
        self.draw_player(cam_x, cam_y)

    def draw_exit(self, cam_x, cam_y):
        wx = 1.5 * TILE
        wy = 1.5 * TILE
        sx = wx - cam_x
        sy = wy - cam_y

        fill = "#94a46b" if self.collected == 3 else "#492323"
        outline = "#d5daaa" if self.collected == 3 else "#6a3131"

        self.canvas.create_rectangle(
            sx - 17,
            sy - 22,
            sx + 17,
            sy + 22,
            fill=self.shade(fill, wx, wy, 0.12),
            outline=self.shade(outline, wx, wy, 0.12),
        )

    def draw_fuses(self, cam_x, cam_y):
        for fuse in self.fuses:
            if fuse.found:
                continue

            sx = fuse.x - cam_x
            sy = fuse.y - cam_y

            self.canvas.create_rectangle(
                sx - 7,
                sy - 13,
                sx + 7,
                sy + 13,
                fill=self.shade("#b99c42", fuse.x, fuse.y, 0.16),
                outline=self.shade("#e4c361", fuse.x, fuse.y, 0.12),
            )

    def draw_monster(self, cam_x, cam_y):
        if not self.monster_awake:
            return

        sx = self.monster.x - cam_x
        sy = self.monster.y - cam_y

        self.canvas.create_oval(
            sx - 14,
            sy - 14,
            sx + 14,
            sy + 14,
            fill=self.shade("#240708", self.monster.x, self.monster.y, 0.12),
            outline="",
        )
        self.canvas.create_rectangle(sx - 8, sy - 5, sx - 4, sy - 2, fill="#ca2a25", outline="")
        self.canvas.create_rectangle(sx + 4, sy - 5, sx + 8, sy - 2, fill="#ca2a25", outline="")

    def draw_player(self, cam_x, cam_y):
        sx = self.player.x - cam_x
        sy = self.player.y - cam_y
        self.canvas.create_oval(sx - 11, sy - 11, sx + 11, sy + 11, fill="#c5d2d2", outline="")

    def draw_light_ring(self, cam_x, cam_y):
        if not self.flashlight:
            self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, outline="#080000", width=5)
            return

        sx = self.player.x - cam_x
        sy = self.player.y - cam_y
        radius = 130 + self.battery * 1.05
        self.canvas.create_oval(sx - radius, sy - radius, sx + radius, sy + radius, outline="#293536")

    def draw_noise(self):
        for _ in range(45):
            x = random.randint(0, WIDTH)
            y = random.randint(0, HEIGHT)
            color = random.choice(("#101818", "#151d1d", "#202828"))
            self.canvas.create_line(x, y, x + random.randint(1, 4), y, fill=color)

    def draw_hud(self):
        self.canvas.create_text(25, 26, text="SUBSOLUL 03", fill="#647272", anchor="w", font=("Courier New", 12))
        self.canvas.create_text(
            WIDTH - 25,
            26,
            text=f"SIGURANTE: {self.collected} / 3",
            fill="#d8dede",
            anchor="e",
            font=("Courier New", 12),
        )
        self.canvas.create_text(
            WIDTH - 25,
            50,
            text=f"LANTERNA: {math.ceil(self.battery)}%",
            fill="#d8dede",
            anchor="e",
            font=("Courier New", 12),
        )
        self.canvas.create_text(25, HEIGHT - 30, text=self.message, fill="#d8dede", anchor="w", font=("Courier New", 13))

    def draw_menu(self):
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#020303", outline="")
        self.canvas.create_rectangle(330, 165, 630, 435, outline="#1f2b2c", fill="#080b0c")
        self.canvas.create_text(480, 220, text="SUBSOLUL 03", fill="#eef1ea", font=("Courier New", 32))
        self.canvas.create_text(
            480,
            285,
            text="Gaseste cele 3 sigurante si intoarce-te la usa.",
            fill="#bcc7c8",
            font=("Courier New", 12),
        )
        self.canvas.create_text(
            480,
            325,
            text="WASD / sageti: miscare   F: lanterna   Shift: alergare",
            fill="#889393",
            font=("Courier New", 11),
        )
        self.canvas.create_rectangle(390, 365, 570, 405, outline="#495455", fill="#101718")
        self.canvas.create_text(480, 385, text="CLICK SAU SPACE", fill="#d8dede", font=("Courier New", 12))

    def draw_ending(self):
        if self.jumpscare_timer > 0:
            self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#070000", outline="")
            self.canvas.create_oval(330, 85, 630, 515, fill="#4a3732", outline="#c5c2ad")
            self.canvas.create_oval(385, 205, 455, 260, fill="#f5ece1", outline="")
            self.canvas.create_oval(505, 205, 575, 260, fill="#f5ece1", outline="")
            self.canvas.create_oval(410, 222, 435, 248, fill="#000000", outline="")
            self.canvas.create_oval(530, 222, 555, 248, fill="#000000", outline="")
            self.canvas.create_oval(405, 330, 555, 450, fill="#080000", outline="#ded5c8")
            return

        if self.collected == 3:
            title = "USA S-A DESCHIS"
            text = "Ai repornit curentul si ai iesit din Subsolul 03."
        else:
            title = "NU TE UITA INAPOI"
            text = "Subsolul a ramas fara martori. Incearca din nou."

        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#020303", outline="")
        self.canvas.create_rectangle(310, 190, 650, 410, outline="#1f2b2c", fill="#080b0c")
        self.canvas.create_text(480, 240, text=title, fill="#eef1ea", font=("Courier New", 24))
        self.canvas.create_text(480, 300, text=text, fill="#bcc7c8", font=("Courier New", 12), width=280)
        self.canvas.create_text(480, 360, text="CLICK SAU SPACE PENTRU RESTART", fill="#d8dede", font=("Courier New", 12))

    def draw(self):
        self.canvas.delete("all")

        if not self.started:
            self.draw_menu()
            return

        if self.ended:
            self.draw_ending()
            return

        cam_x, cam_y = self.camera()
        self.draw_world(cam_x, cam_y)
        self.draw_light_ring(cam_x, cam_y)
        self.draw_noise()
        self.draw_hud()

    def loop(self):
        now = time.perf_counter()
        dt = min(now - self.last_time, 0.05)
        self.last_time = now

        if self.jumpscare_timer > 0:
            self.jumpscare_timer -= dt

        self.update(dt)
        self.draw()
        self.root.after(16, self.loop)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    HorrorGame().run()
