"""Gives Claude the planner's tools through MCP. Claude chooses a tool; the planner does the calculations."""
import functools

from mcp.server import MCPServer

from plans import START, Planner
from show_map import save_plan_map

server = MCPServer("fiber-planner", instructions=(
    "Plans a fiber network for 409 homes in Lafayette, Colorado. Never calculate or guess a number: use the tools. "
    "Always tell the user about homes that are cut off or have weak light. If a request is unclear, such as "
    "'make it better', ask what matters most before making a plan. If a request can't be done, say why."))
planner = Planner()


def tool(work):
    """Makes a function into a tool. A problem comes back as a clear message, not a crash."""
    @functools.wraps(work)
    def safe(*args, **kwargs):
        try:
            return work(*args, **kwargs)
        except ValueError as problem:
            return {"problem": str(problem)}
    return server.tool()(safe)


def report(plan):
    answer = {"plan": plan["number"], **plan["settings"], **plan["summary"], "map": str(save_plan_map(planner, plan))}
    if plan["cut_off"]:
        answer["warning"] = f"{len(plan['cut_off'])} homes have no internet in this plan. Tell the user."
        answer["cut_off_home_numbers"] = plan["cut_off"]
    return answer


@tool
def make_plan() -> dict:
    """Makes a new plan from the beginning: no closed streets and the normal rules."""
    return report(planner.make(START))


@tool
def avoid_street(street: str, from_plan: int | None = None) -> dict:
    """Makes a new plan that doesn't dig on one street. Streets closed before stay closed.
    Starts from the newest plan unless from_plan is given."""
    old = planner.get(from_plan)["settings"]
    name = planner.find_street(street)
    if name in old["avoid"]:
        raise ValueError(f"{name} is already closed in that plan.")
    return report(planner.make({**old, "avoid": [*old["avoid"], name]}))


@tool
def set_rules(homes_per_splitter: int | None = None, extra_splitters: int | None = None, from_plan: int | None = None) -> dict:
    """Makes a new plan with a changed rule. homes_per_splitter: the most homes on one splitter,
    1 to 32, because the plan uses 1:32 splitters.
    extra_splitters: how many above the smallest possible number, 0 to 50; more means shorter cables."""
    changes = {k: v for k, v in (("homes_per_splitter", homes_per_splitter), ("extra_splitters", extra_splitters)) if v is not None}
    if not changes:
        raise ValueError("Say which rule to change.")
    return report(planner.make({**planner.get(from_plan)["settings"], **changes}))


@tool
def compare_plans(first: int, second: int) -> dict:
    """Shows two plans and the change from the first to the second."""
    a, b = planner.get(first), planner.get(second)
    return {"first": {**a["settings"], **a["summary"]}, "second": {**b["settings"], **b["summary"]},
            "change": {k: round(b["summary"][k] - a["summary"][k], 2) for k in a["summary"]}}


@tool
def explain_problem(home: int, plan: int | None = None) -> dict:
    """Says why one home, given by its number, has or doesn't have internet. Uses the newest plan unless one is given."""
    return {"answer": planner.why(planner.get(plan), home)}


if __name__ == "__main__":
    server.run()
