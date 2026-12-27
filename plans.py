"""Makes plans and keeps them, so they can be compared. Claude's tools in server.py use this."""
from avoid import avoid_street, homes_cut_off
from design import RULES, place_splitters
from light import signal_loss, will_work
from network import load_network
from route import connect_homes, digging

START = {"avoid": [], "homes_per_splitter": RULES["homes_per_splitter"], "extra_splitters": RULES["extra_splitters"]}


class Planner:
    def __init__(self):
        self.graph, self.exchange, self.home_dots, self.homes, self.drops = load_network()
        self.streets = sorted({n for *_, name in self.graph.edges(data="street") for n in name.split(" / ")} - {"unnamed"})
        self.plans = []

    def find_street(self, text):
        """The full name of a street. Never guesses when more than one fits."""
        wanted = " ".join(text.lower().split())
        if not wanted:
            raise ValueError("Give a street name.")
        exact = [s for s in self.streets if s.lower() == wanted]
        found = exact or [s for s in self.streets if wanted in s.lower()]
        if len(found) == 1:
            return found[0]
        if found:
            raise ValueError(f"'{text}' fits more than one street: {', '.join(found)}. Ask which one.")
        raise ValueError(f"No street called '{text}'. The streets are: {', '.join(self.streets)}.")

    def get(self, number=None):
        if not self.plans:
            self.make(START)
        number = len(self.plans) if number is None else number
        if not 1 <= number <= len(self.plans):
            raise ValueError(f"There is no plan {number}. Plans go from 1 to {len(self.plans)}.")
        return self.plans[number - 1]

    def make(self, settings):
        most, extra = settings["homes_per_splitter"], settings["extra_splitters"]
        if not 1 <= most <= 32:
            raise ValueError("Homes per splitter must be from 1 to 32, because the plan uses 1:32 splitters.")
        if not 0 <= extra <= 50:
            raise ValueError("Extra splitters must be from 0 to 50.")
        open_streets = self.graph
        for name in settings["avoid"]:
            open_streets = avoid_street(open_streets, name)
        cut_off = set(homes_cut_off(open_streets, self.exchange, self.home_dots))
        served = [i for i in range(len(self.homes)) if i not in cut_off]
        if not served:
            raise ValueError("No home can be reached with these streets closed.")

        dots = [self.home_dots[i] for i in served]
        dug = connect_homes(open_streets, self.exchange, dots)
        splitters, _ = place_splitters(open_streets, dug, self.exchange, dots, most, extra)
        for s in splitters:  # back to the home numbers of the whole town
            s["homes"] = [served[i] for i in s["homes"]]
            s["light_travels"] = {served[i]: m for i, m in s["light_travels"].items()}
        km = {i: (m + self.drops[i]) / 1000 for s in splitters for i, m in s["light_travels"].items()}
        plan = {"number": len(self.plans) + 1, "settings": settings, "dug": dug, "splitters": splitters,
                "cut_off": sorted(cut_off), "km": km, "summary": {
                    "homes_with_internet": sum(map(will_work, km.values())),
                    "homes_cut_off": len(cut_off),
                    "homes_with_weak_light": sum(not will_work(k) for k in km.values()),
                    "digging_along_streets_m": round(digging(open_streets, dug)),
                    "splitters": len(splitters),
                    "fiber_along_streets_m": round(sum(s["fiber"] for s in splitters)),
                    "farthest_home_km": round(max(km.values()), 2),
                    "highest_loss_db": round(max(map(signal_loss, km.values())), 1)}}
        self.plans.append(plan)
        return plan

    def why(self, plan, home):
        """Why one home has or doesn't have internet."""
        if not 0 <= home < len(self.homes):
            raise ValueError(f"Home numbers go from 0 to {len(self.homes) - 1}.")
        if home not in plan["cut_off"]:
            loss = signal_loss(plan["km"][home])
            state = "gets enough light" if will_work(plan["km"][home]) else "does not get enough light"
            return f"Home {home} {state}: it loses {loss:.1f} dB and the limit is {RULES['limit_db']:.0f} dB."
        own = {n for *_, name in self.graph.edges(self.home_dots[home], data="street") for n in name.split(" / ")}
        closed = own & set(plan["settings"]["avoid"])
        if closed:
            return f"Home {home} is cut off because it is on {' and '.join(sorted(closed))}, which is closed for digging."
        return (f"Home {home} is on {' and '.join(sorted(own))}, which is open, but every way to it from the exchange "
                f"uses a closed street: {', '.join(plan['settings']['avoid'])}.")
