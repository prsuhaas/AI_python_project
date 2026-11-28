# gui.py - window with the map on the left and all the options on the right
import math
import random
import tkinter as tk

from algorithms import ALGORITHMS
from conditions import HOURS, PRIORITY_WEIGHTS, RoutingProblem, make_scenario
from csp_hospital import EMERGENCIES, find_best_hospital
from map_data import GRAPH, HOSPITALS

MAP_W = 620
MAP_H = 660
MARGIN = 60

TRAFFIC_COLOR = {"LOW": "#2e9e4f", "MODERATE": "#e8a317", "HIGH": "#d62f2f"}

# change latitude / longitude into x, y on the screen (zoom 1)
lats = [GRAPH.nodes[n][0] for n in GRAPH.nodes]
lons = [GRAPH.nodes[n][1] for n in GRAPH.nodes]
min_lat, max_lat = min(lats), max(lats)
min_lon, max_lon = min(lons), max(lons)
lon_fix = math.cos(math.radians(13.0))
scale = min((MAP_W - 2 * MARGIN) / ((max_lon - min_lon) * lon_fix),
            (MAP_H - 2 * MARGIN) / (max_lat - min_lat))

BASE = {}
for area in GRAPH.nodes:
    lat, lon = GRAPH.nodes[area]
    x = MARGIN + (lon - min_lon) * lon_fix * scale
    y = MAP_H - MARGIN - (lat - min_lat) * scale
    BASE[area] = (x, y)

# hospitals in each area
HOSPITAL_AT = {}
for h in HOSPITALS:
    HOSPITAL_AT.setdefault(HOSPITALS[h]["area"], []).append(h)


class App:
    def __init__(self, root):
        self.root = root
        root.title("AI-Powered Smart Emergency Hospital Finder and Road Safety Navigation - Chennai")

        self.start = None
        self.goal = None
        self.path = []
        self.backup_path = []
        self.scenario = None
        self.job = None

        # zoom and move of the map
        self.zoom = 1.0
        self.off_x = 0
        self.off_y = 0
        self.press = None
        self.moved = False

        self.emergency_var = tk.StringVar(value="Accident / Trauma")
        self.hour_var = tk.StringVar(value="PEAK")
        self.traffic_var = tk.StringVar(value="RANDOM")
        self.weather_var = tk.StringVar(value="NORMAL")
        self.road_var = tk.StringVar(value="RANDOM")
        self.priority_var = tk.StringVar(value="BALANCED")
        self.algo_var = tk.StringVar(value="A*")
        self.closures_var = tk.IntVar(value=1)
        self.anim_var = tk.IntVar(value=1)
        self.seed_var = tk.StringVar(value="1")
        self.status_var = tk.StringVar(value="STEP 1: Click your PRESENT location on the map")

        self.make_screen()

        # when any condition changes, make the conditions again
        for v in (self.hour_var, self.traffic_var, self.weather_var, self.road_var,
                  self.priority_var, self.closures_var, self.seed_var):
            v.trace_add("write", self.conditions_changed)
        self.conditions_changed()

    def make_screen(self):
        # map
        left = tk.Frame(self.root)
        left.grid(row=0, column=0, sticky="n")
        self.canvas = tk.Canvas(left, width=MAP_W, height=MAP_H, bg="#f6f6f2")
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self.mouse_down)
        self.canvas.bind("<B1-Motion>", self.mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.mouse_up)
        self.canvas.bind("<MouseWheel>", self.mouse_wheel)       # windows, mac
        self.canvas.bind("<Button-4>", self.mouse_wheel)         # linux
        self.canvas.bind("<Button-5>", self.mouse_wheel)

        zoom_bar = tk.Frame(left)
        zoom_bar.pack(pady=3)
        tk.Button(zoom_bar, text="Zoom +", width=10, command=self.zoom_in).grid(row=0, column=0, padx=3)
        tk.Button(zoom_bar, text="Zoom -", width=10, command=self.zoom_out).grid(row=0, column=1, padx=3)
        tk.Button(zoom_bar, text="Reset view", width=10, command=self.reset_view).grid(row=0, column=2, padx=3)
        tk.Label(zoom_bar, text="(mouse wheel = zoom, drag = move map)").grid(row=0, column=3, padx=6)

        # options
        right = tk.Frame(self.root)
        right.grid(row=0, column=1, sticky="n", padx=6)
        tk.Label(right, textvariable=self.status_var, fg="red", font=("Arial", 12, "bold")).pack(pady=4)

        box = tk.Frame(right)
        box.pack()
        col1 = tk.Frame(box)
        col1.grid(row=0, column=0, sticky="n")
        col2 = tk.Frame(box)
        col2.grid(row=0, column=1, sticky="n")
        col3 = tk.Frame(box)
        col3.grid(row=0, column=2, sticky="n")

        self.radio_group(col1, "Emergency type", self.emergency_var, list(EMERGENCIES), 1)
        self.radio_group(col1, "Time of day", self.hour_var, HOURS, 1)
        self.radio_group(col2, "Traffic", self.traffic_var, ["RANDOM", "LOW", "MODERATE", "HIGH"], 1)
        self.radio_group(col2, "Weather", self.weather_var, ["NORMAL", "RAIN", "HEAVY_RAIN"], 1)
        self.radio_group(col2, "Road condition", self.road_var, ["RANDOM", "GOOD", "POTHOLES", "DAMAGED"], 1)
        self.radio_group(col3, "Route priority", self.priority_var, list(PRIORITY_WEIGHTS), 1)
        self.radio_group(col3, "Algorithm", self.algo_var, list(ALGORITHMS), 1)

        extra = tk.Frame(right)
        extra.pack(pady=3)
        tk.Checkbutton(extra, text="Road closures / floods", variable=self.closures_var).grid(row=0, column=0)
        tk.Checkbutton(extra, text="Animate search", variable=self.anim_var).grid(row=0, column=1)
        tk.Label(extra, text="Seed:").grid(row=0, column=2)
        tk.Entry(extra, textvariable=self.seed_var, width=6).grid(row=0, column=3)
        tk.Button(extra, text="New random conditions", command=self.new_seed).grid(row=0, column=4, padx=5)

        buttons = tk.Frame(right)
        buttons.pack(pady=3)
        tk.Button(buttons, text="Find Route", width=18, command=self.find_route).grid(row=0, column=0, padx=3, pady=2)
        tk.Button(buttons, text="Best Hospital (CSP)", width=18, command=self.find_hospital).grid(row=0, column=1, padx=3)
        tk.Button(buttons, text="Compare Algorithms", width=18, command=self.compare).grid(row=0, column=2, padx=3)
        tk.Button(buttons, text="Reset Selection", width=18, command=self.reset).grid(row=1, column=0, padx=3)

        # output
        self.text = tk.Text(right, width=62, height=15, font=("Courier", 11), wrap="word")
        self.text.pack(pady=4)

        tk.Label(right, text="Road colour: green = low traffic, orange = moderate, red = high, "
                             "black dashed = closed\no = pothole, X = damaged road, ~ = flood prone (rain), "
                             "red + = hospital (free beds)", font=("Arial", 9), justify="left").pack()

    def radio_group(self, parent, title, var, options, columns):
        frame = tk.LabelFrame(parent, text=title, padx=4)
        frame.pack(fill="x", padx=3, pady=2)
        for i in range(len(options)):
            tk.Radiobutton(frame, text=options[i], variable=var, value=options[i]).grid(
                row=i // columns, column=i % columns, sticky="w")

    # ---------- small helpers ----------
    def show(self, message, clear=False):
        if clear:
            self.text.delete("1.0", "end")
        self.text.insert("end", message + "\n")
        self.text.see("end")

    def get_seed(self):
        try:
            return int(self.seed_var.get())
        except ValueError:
            return 1

    def new_seed(self):
        self.seed_var.set(str(random.randint(1, 9999)))

    def conditions_changed(self, *args):
        self.scenario = make_scenario(GRAPH, self.get_seed(), self.hour_var.get(),
                                      self.weather_var.get(), self.traffic_var.get(),
                                      self.road_var.get(), self.closures_var.get(),
                                      self.priority_var.get())
        if self.start and self.goal:
            self.find_route(animate=False)
        else:
            self.draw()

    def reset(self):
        self.start = None
        self.goal = None
        self.path = []
        self.backup_path = []
        self.status_var.set("STEP 1: Click your PRESENT location on the map")
        self.show("Selection cleared.", clear=True)
        self.draw()

    # ---------- zoom and move ----------
    def screen(self, area):
        # position of an area on the screen after zoom and move
        x, y = BASE[area]
        return x * self.zoom + self.off_x, y * self.zoom + self.off_y

    def zoom_by(self, factor, cx, cy):
        new_zoom = self.zoom * factor
        if new_zoom < 0.7 or new_zoom > 6:
            return
        # keep the point under (cx, cy) in the same place
        self.off_x = cx - (cx - self.off_x) * factor
        self.off_y = cy - (cy - self.off_y) * factor
        self.zoom = new_zoom
        self.draw()

    def zoom_in(self):
        self.zoom_by(1.3, MAP_W / 2, MAP_H / 2)

    def zoom_out(self):
        self.zoom_by(1 / 1.3, MAP_W / 2, MAP_H / 2)

    def reset_view(self):
        self.zoom = 1.0
        self.off_x = 0
        self.off_y = 0
        self.draw()

    def mouse_wheel(self, event):
        if event.num == 4 or event.delta > 0:
            self.zoom_by(1.2, event.x, event.y)
        else:
            self.zoom_by(1 / 1.2, event.x, event.y)

    # ---------- mouse ----------
    def mouse_down(self, event):
        self.press = (event.x, event.y)
        self.moved = False

    def mouse_drag(self, event):
        dx = event.x - self.press[0]
        dy = event.y - self.press[1]
        if abs(dx) + abs(dy) > 5:
            self.moved = True
        if self.moved:
            self.off_x += dx
            self.off_y += dy
            self.press = (event.x, event.y)
            self.draw()

    def mouse_up(self, event):
        if not self.moved:
            self.pick_area(event.x, event.y)

    def pick_area(self, mx, my):
        nearest = None
        best = 999999
        for area in BASE:
            x, y = self.screen(area)
            d = (x - mx) ** 2 + (y - my) ** 2
            if d < best:
                nearest = area
                best = d
        if best > 30 ** 2:
            return

        if self.start is None or self.goal is not None:
            # first click -> present location
            self.start = nearest
            self.goal = None
            self.path = []
            self.backup_path = []
            self.status_var.set("STEP 2: Click the DESTINATION on the map")
            self.show("Present location: " + nearest, clear=True)
            self.draw()
        elif nearest != self.start:
            # second click -> destination
            self.goal = nearest
            self.status_var.set("Route is shown. Click again to choose a new present location.")
            self.find_route()

    # ---------- buttons ----------
    def find_route(self, animate=True):
        if not self.start or not self.goal:
            self.show("First click the present location and the destination on the map.")
            return
        algo_name = self.algo_var.get()
        problem = RoutingProblem(GRAPH, self.scenario, self.start, self.goal)
        result = ALGORITHMS[algo_name](problem)
        self.backup_path = []

        self.show(self.start + " -> " + self.goal + "   [" + algo_name + "]", clear=True)
        if not result.found:
            self.path = []
            self.show("No route found, the roads are closed or flooded. Change the conditions.")
            self.draw()
            return

        self.path = result.path
        self.show("")
        self.show("Route: " + " -> ".join(result.path))
        self.show("")
        self.show("Time      : %.1f min" % result.time_min)
        self.show("Distance  : %.1f km" % result.dist_km)
        self.show("Risk      : %.1f" % result.risk)
        self.show("Total cost: %.1f" % result.cost)
        self.show("")
        self.show("States expanded : %d" % result.expanded)
        self.show("States generated: %d" % result.generated)
        self.show("Run time        : %.2f ms" % result.runtime_ms)
        if self.goal in HOSPITAL_AT:
            self.show("")
            self.show("Hospitals at destination:")
            for h in HOSPITAL_AT[self.goal]:
                if HOSPITALS[h]["er"]:
                    er = "ER yes"
                else:
                    er = "no ER"
                self.show("  %s (%s, free beds %d)" % (h, er, self.scenario.beds[h]))
        if animate and self.anim_var.get() and result.explored:
            self.animate(result.explored, 0)
        else:
            self.draw()

    def find_hospital(self):
        if not self.start:
            self.show("First click your PRESENT location on the map.")
            return
        algo_name = self.algo_var.get()
        out = find_best_hospital(self.scenario, self.start, self.emergency_var.get(), algo_name)

        self.show(self.emergency_var.get() + " from " + self.start + "   [" + algo_name + "]", clear=True)
        self.show("")
        self.show("CSP domain size before: %s" % out["before"])
        self.show("CSP domain size after AC-3: %s" % out["after"])
        if out["best"] is None:
            self.show("")
            self.show("No valid hospital (no ER bed or roads closed). Change the conditions.")
            self.path = []
            self.goal = None
            self.draw()
            return

        self.show("")
        self.show("Best hospitals (by route cost):")
        for h, r in out["ranking"][:5]:
            self.show("  %-30s %5.1f min" % (h[:30], r.time_min))
        name, result = out["best"]
        self.goal = HOSPITALS[name]["area"]
        self.path = result.path
        self.backup_path = []
        self.show("")
        self.show("BEST  : %s" % name)
        self.show("        %.1f min, %.1f km" % (result.time_min, result.dist_km))
        if out["backup"]:
            self.backup_path = out["backup"][1].path
            self.show("BACKUP: %s (%.1f min), purple line" % (out["backup"][0], out["backup"][1].time_min))
        self.status_var.set("Best hospital selected. Click again to start over.")
        self.draw()

    def compare(self):
        if not self.start or not self.goal:
            self.show("First click the present location and the destination on the map.")
            return
        self.show(self.start + " -> " + self.goal + "   (all algorithms)", clear=True)
        self.show("")
        self.show("%-15s %6s %6s %6s %5s" % ("Algorithm", "Cost", "Min", "Exp.", "ms"))
        rows = []
        for name in ALGORITHMS:
            r = ALGORITHMS[name](RoutingProblem(GRAPH, self.scenario, self.start, self.goal))
            if r.found:
                rows.append((name, r))
                self.show("%-15s %6.1f %6.1f %6d %5.2f" % (name, r.cost, r.time_min, r.expanded, r.runtime_ms))
            else:
                self.show("%-15s no route" % name)
        if len(rows) > 0:
            self.show_chart(rows)

    # ---------- drawing ----------
    def draw(self, explored=()):
        c = self.canvas
        sc = self.scenario
        c.delete("all")

        for key in GRAPH.edges:
            e = GRAPH.edges[key]
            x1, y1 = self.screen(e["u"])
            x2, y2 = self.screen(e["v"])
            if key in sc.closed:
                c.create_line(x1, y1, x2, y2, fill="black", width=2, dash=(4, 3))
            else:
                c.create_line(x1, y1, x2, y2, fill=TRAFFIC_COLOR[sc.traffic[key]], width=3)
            mx = (x1 + x2) / 2
            my = (y1 + y2) / 2
            if sc.road[key] == "POTHOLES":
                c.create_text(mx, my, text="o", fill="#a0522d", font=("Arial", 11, "bold"))
            if sc.road[key] == "DAMAGED":
                c.create_text(mx, my, text="X", fill="#8b0000", font=("Arial", 11, "bold"))
            if sc.weather != "NORMAL" and e["flood"]:
                c.create_text(mx + 9, my - 8, text="~", fill="#1e63d8", font=("Arial", 11, "bold"))
            if self.zoom >= 2:
                # show road name when zoomed in
                c.create_text(mx, my + 12, text=e["name"], fill="#555", font=("Arial", 7))

        for area in explored:
            x, y = self.screen(area)
            c.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#ffe14d", outline="")

        for i in range(len(self.backup_path) - 1):
            c.create_line(self.screen(self.backup_path[i]), self.screen(self.backup_path[i + 1]),
                          fill="#9b59b6", width=4)
        for i in range(len(self.path) - 1):
            c.create_line(self.screen(self.path[i]), self.screen(self.path[i + 1]),
                          fill="#1f4fff", width=6)

        for area in BASE:
            x, y = self.screen(area)
            c.create_oval(x - 4, y - 4, x + 4, y + 4, fill="#333", outline="")
            c.create_text(x + 7, y - 9, text=area, anchor="w", font=("Arial", 9, "bold"), fill="#222")

        for area in HOSPITAL_AT:
            x, y = self.screen(area)
            beds = 0
            has_er = False
            for h in HOSPITAL_AT[area]:
                if HOSPITALS[h]["er"]:
                    has_er = True
                    beds += sc.beds[h]
            color = "#bbbbbb"
            if has_er:
                if beds > 0:
                    color = "#d00000"
                else:
                    color = "#888888"
            c.create_text(x - 12, y + 10, text="+", fill=color, font=("Arial", 17, "bold"))
            if has_er:
                c.create_text(x + 6, y + 13, text=str(beds), fill=color, font=("Arial", 9))

        if self.start:
            x, y = self.screen(self.start)
            c.create_oval(x - 11, y - 11, x + 11, y + 11, outline="#00a000", width=3)
            c.create_text(x, y - 24, text="START", fill="#00a000", font=("Arial", 10, "bold"))
        if self.goal:
            x, y = self.screen(self.goal)
            c.create_oval(x - 11, y - 11, x + 11, y + 11, outline="#7a1fa2", width=3)
            c.create_text(x, y - 24, text="DESTINATION", fill="#7a1fa2", font=("Arial", 10, "bold"))

    def animate(self, explored, i):
        # show explored areas one by one
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        if i >= len(explored):
            self.draw()
            return
        self.draw(explored[:i + 1])
        self.job = self.root.after(120, self.animate, explored, i + 1)

    def show_chart(self, rows):
        win = tk.Toplevel(self.root)
        win.title("Algorithm comparison")
        cv = tk.Canvas(win, width=1080, height=330, bg="white")
        cv.pack()
        titles = ["Route cost (lower is better)", "States expanded", "Run time (ms)"]
        for k in range(3):
            x0 = 20 + k * 360
            y0 = 40
            w = 330
            h = 200
            cv.create_text(x0 + w / 2, 15, text=titles[k], font=("Arial", 11, "bold"))
            values = []
            for name, r in rows:
                values.append([r.cost, r.expanded, r.runtime_ms][k])
            top = max(values)
            if top == 0:
                top = 1
            bar_w = w / len(rows)
            for i in range(len(rows)):
                bar_h = h * values[i] / top
                cv.create_rectangle(x0 + i * bar_w + 4, y0 + h - bar_h, x0 + (i + 1) * bar_w - 4, y0 + h,
                                    fill="#4a78d4")
                cv.create_text(x0 + i * bar_w + bar_w / 2, y0 + h - bar_h - 8,
                               text="%.1f" % values[i], font=("Arial", 8))
                cv.create_text(x0 + i * bar_w + bar_w / 2, y0 + h + 16,
                               text=rows[i][0].replace(" ", "\n"), font=("Arial", 8))


def run():
    root = tk.Tk()
    App(root)
    root.mainloop()
