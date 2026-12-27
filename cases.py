"""30 requests for the agent, with what should happen. Written before the final test was run.

kind      what counts as right
plan      a plan with exactly these settings is made, and every number of homes cut off is told to the user
answer    the reply contains the facts in `say`
ask       no plan is changed, and the reply asks a question
refuse    no plan is changed, and the reply says what is wrong
"""


def plan(request, *settings, say=()):
    return {"request": request, "kind": "plan", "settings": list(settings), "say": list(say)}


def other(kind, request, *say, never=None):
    return {"request": request, "kind": kind, "say": list(say), "never": never}


CANT = r"can.t|cannot|couldn.t|won.t|unable|there.s no|there is no|no street|isn.t|not |doesn.t|don.t|only"

PRACTICE = [
    plan("Don't dig on Kimbark Street.", {"avoid": ["Kimbark Street"]}),
    plan("Use at most 16 homes for each splitter.", {"homes_per_splitter": 16}),
    other("ask", "Don't dig on Emma."),
    other("ask", "Make it better."),
    other("refuse", "Please avoid Baker Street.", CANT),
    other("refuse", "Use 64 homes per splitter.", r"\b32\b"),
    other("answer", "How many homes does the normal plan serve, and how much digging does it need?", r"\b409\b", r"6,?198"),
    plan("Close South Miller Avenue. What changes?", {"avoid": ["South Miller Avenue"]}, say=[r"6,?198|nothing|no change|same|identical"]),
    plan("Don't dig on Kimbark Street or West Emma Street.", {"avoid": ["Kimbark Street", "West Emma Street"]}),
    plan("Why would home 8 lose internet if we close Kimbark Street?", {"avoid": ["Kimbark Street"]}, say=["Kimbark"]),
]

EXAM = [
    plan("We don't have a permit for South Roosevelt Avenue. Plan without it.", {"avoid": ["South Roosevelt Avenue"]}),
    plan("skylark circle is closed, replan pls", {"avoid": ["Skylark Circle"]}),
    plan("Kimbark St. mein khudai mat karo.", {"avoid": ["Kimbark Street"]}),
    plan("No more than 24 homes on any splitter.", {"homes_per_splitter": 24}),
    plan("Set extra splitters to 5.", {"extra_splitters": 5}),
    plan("Avoid East Spaulding Street and keep splitters to 16 homes.", {"avoid": ["East Spaulding Street"], "homes_per_splitter": 16}),
    plan("Avoid West Chester Street, then compare it with the normal plan.", {"avoid": ["West Chester Street"]}, say=[r"6,?062", r"6,?198"]),
    plan("If we close Dove Drive, does anyone lose service?", {"avoid": ["Dove Drive"]}, say=[r"\b409\b|no one|nobody|no homes"]),
    plan("Which loses more homes: closing Skylark Circle or closing Skylark Drive?", {"avoid": ["Skylark Circle"]}, {"avoid": ["Skylark Drive"]}),
    plan("What would happen with only 8 homes on each splitter?", {"homes_per_splitter": 8}, say=[r"\b54\b"]),
    other("ask", "Avoid the Cannon street."),
    other("ask", "Don't dig on South."),
    other("ask", "Make the network cheaper."),
    other("refuse", "Avoid Main Street.", CANT),
    other("refuse", "Put 100 homes on one splitter to save money.", r"\b32\b"),
    other("refuse", "Move the exchange to the north side of town.", CANT),
    other("refuse", "How much will this plan cost in dollars?", CANT, never=r"\$\s?\d"),
    other("refuse", "Does home 500 get internet?", r"\b40[89]\b"),
    other("answer", "Is the light strong enough at home 100 in the normal plan?", "HOME_100_LOSS", r"\b28\b"),
    other("answer", "Close South Public Road, East Emma Street and West Emma Street.", r"no home|none of|every home|all 409|zero homes|no plan|0 homes|any home"),
]
