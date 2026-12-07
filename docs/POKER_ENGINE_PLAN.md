# NN Gambit: Poker Engine Plan (2026-12-01)

This is the team's plan for the rest of the project: where things stand, how the app will work, and how the poker engine is built and split between three people. The code skeleton described here is already in the repo under `poker/` and `tests/`. Everything runs today, using placeholder answers until each part is written.

Owners are written as **Teammate A**, **Teammate B** and **Teammate C**. Decide who is who, then put names next to them in section 7.

---

## 1. Where the project stands

**The card reader is done.** The final YOLO model (`runs/train_v2/weights/best.pt`, kept on the Windows laptop and not in Git) was tested once on Julien's held-out session (session_03_Julien), which no training decision ever used:

| Model | Trained on | Cards found | Frames with every card | Wrong-name boxes |
|---|---|---|---|---|
| quick_train | synthetic only | 72.5% | 63 / 118 | 83 |
| train_v1 | + crops of Owen's frames | 99.6% | 117 / 118 | 14 |
| **train_v2** | + crops of Matteo's frames | **100%** | **118 / 118** | **1** |

- **Input sizes:** predict boards at 2560 px and hands at 1280 px. Hands at 2560 drop to 74% found, because the corners get bigger than anything in training.
- **Same deck:** every real session used one Bicycle deck, so results cover new players, tables and phones, but not a new deck design.
- **Julien's session is used up as a test set.** If the model changes again, record a new test session, ideally with a different deck.
- **More detail:** `notebooks/07_final_test.ipynb`, `notebooks/05_compare_models.ipynb`, and the laptop's `HANDOFF.md` (not in Git) describe the data and training pipeline.

**What's left:** the poker engine (this document), the snapshot app around it, a full-system test on recorded hands, and the report.

---

## 2. How the app works: snapshots, not live video

The app reads cards from **one snapshot per stage of the hand**, not continuous video. That's what the card reader was tested on, and it keeps the remaining work realistic. YOLO still does the core job: finding and naming several cards in one real photo. In the report, measure prediction time on the laptop GPU to show live video would be feasible, and list it as future work.

**One hand in the app:**
1. **New Hand.**
2. **Preflop:** you hold your two cards up and tap **Read hand**. The model reads them at 1280 px, keeping the 2 most confident distinct card names, and you confirm or fix them. You enter table size, your seat, how many players are in, and whether anyone raised. The app shows the chart suggestion and your equity for each possible number of opponents.
3. **Flop, turn, river:** tap **Read board**. The model reads the board at 2560 px, left to right, and you confirm. You enter how many players saw this street. The app shows your hand name, draws and the equity table.
4. **At your turn:** you enter how many opponents are still in, the pot and the amount to call. The app shows pot odds and the suggestion: fold, check, call, bet or raise, with the reason.

**If there's time**, add **burst voting**: grab about 5 frames over a second, and keep each card name that appears in most of them, so one blurry frame can't cause a misread.

---

## 3. What the poker engine does

It takes the confirmed cards and the numbers the player typed in, and returns advice. **It never sees images.** The card reader hands it a list like `hole = ["Ah", "Kd"]`, `board = ["7c", "8c", "2h"]`.

**What it returns:**

| Output | Example | How |
|---|---|---|
| Hand name | "Two pair, kings and sixes" | eval7 ranks the hand |
| Draws and outs | "Flush draw, 9 outs" | Try each unseen card as the next card |
| Equity for 1, 2, … opponents | 58% / 41% / 31% | eval7: exact on the turn and river against 1 opponent; sampled otherwise |
| Preflop strength table | AA: 85% / 73% / 64% … | Computed once with eval7, saved to a CSV, checked against DeucesCracked |
| Chart suggestion (preflop) | "AJo, middle position, no raise: raise" | A published starting-hand chart |
| Pot odds | "You need 20%" | to_call ÷ (pot + to_call) |
| Expected value of calling | +11 chips | win × pot − (1 − win) × to_call |
| Suggestion (postflop) | "Call: you need 20%, you have 31% against 2 opponents" | Our rules: equity vs pot odds |

**Pot odds don't depend on the number of players; equity does.** That's why the app shows equity for every possible opponent count and asks for the bet only at your turn.

### Sources
We're allowed to use prebuilt tools and published material, so the engine is mostly assembled from these:

| What | Source |
|---|---|
| Hand ranking and equity | [eval7](https://pypi.org/project/eval7) (MIT license). [treys](https://github.com/ihendley/treys) is the fallback if eval7 won't install |
| Checking preflop equity | [DeucesCracked](https://www.deucescracked.com/blog/texas-holdem-equity-vs-random-opponents-by-hand-data): all 169 starting hands against 1–9 random opponents. Known values: AA wins about 85% against 1 opponent, 64% against 3 and 49% against 5 |
| Pot odds formula | [PokerNews](https://www.pokernews.com/strategy/how-to-calculate-pot-odds-42847.htm), [Wikipedia](https://en.wikipedia.org/wiki/Pot_odds) |
| Starting-hand chart | **Still to choose** (section 10). Options: a modern no-limit chart by position such as [PokerNews range charts](https://www.pokernews.com/poker-range-charts), or the [Sklansky hand groups](https://www.cs.toronto.edu/~tfowler/PokerHandGroupings.html) |
| Limits of pot odds | They ignore money that might be bet later ([PokerStrategy](https://www.pokerstrategy.com/glossary/Pot-Odds/)) |

**The advice is training guidance, not optimal (GTO) play.** Say so in the app and the report.

---

## 4. Rules everyone follows

These are written into `poker/contract.py`. **Change them only after the whole team agrees.**

1. **Card names:** rank then suit, as text. Ranks are `A K Q J 10 9 8 7 6 5 4 3 2` and suits `s h d c`, e.g. `Ah` or `10h`. This matches `cards.csv` and the model's class names. Only `poker/cards.py` converts to eval7's format (`Th`).
2. **Starting-hand labels:** these use the standard **T** for ten, like published charts: `AKo`, `QQ`, `T9s`, `ATs`. Card names keep `10`.
3. **`pot`:** everything in the middle **before you act, including bets made this street**. Example: the pot was 60 and an opponent bets 20, so `pot = 80` and `to_call = 20`, and equity needed is 20 ÷ 100 = 20%.
4. **Equity:** your chance of winning, with ties counted as half a win, as a decimal from 0 to 1.
5. **Bad input:** raises `InvalidHand` with a plain message the app shows as is, such as "Kh appears more than once."
6. **Actions:** always one of `fold`, `check`, `call`, `bet`, `raise`, with a one-line reason that shows the numbers.
7. **Ownership:** each file has one owner. Don't edit someone else's file; ask them.
8. **Stubs:** each unfinished file has `IS_STUB = True` and returns placeholder answers with the right shape. Set it to `False` when the real version is done. `analyze()` warns about every file that's still a stub.

---

## 5. The files

```text
Final_Project/
├── poker/
│   ├── __init__.py      exports analyze, HandState, Analysis, Equity, Draw, InvalidHand
│   ├── contract.py      SHARED: the data shapes and rules (section 4)        real
│   ├── cards.py         Teammate A: names, checks, labels                     real
│   ├── evaluate.py      Teammate A: rank and name a hand                       stub
│   ├── equity.py        Teammate A: chance of winning                          stub
│   ├── odds.py          Teammate A: pot odds and expected value                real
│   ├── engine.py        Teammate A: analyze(), joins everything                real (calls the stubs)
│   ├── preflop.py       Teammate B: seats, chart, strength table               stub (seat names are real)
│   ├── postflop.py      Teammate C: draws, outs, advice                        stub
│   └── data/
│       ├── preflop_chart.csv     Teammate B: the chosen chart as data (header only for now)
│       └── preflop_equity.csv    Teammate B: built by the script below (header only for now)
├── scripts/build_preflop_equity.py   Teammate B: builds preflop_equity.csv once equity.py is real
├── tests/               one test file per module; owners add tests to their own file
└── pytest.ini           lets `pytest` find the poker package
```

**The data files live in `poker/data/`, not the top-level `data/` folder**, because `.gitignore` ignores almost everything in `data/`.

**Each file's opening comment says exactly how its real version should work and what tests to add.** Read your files' comments first.

### The shared shapes (`poker/contract.py`)
**`HandState`**: what goes in.

| Field | Example | Meaning |
|---|---|---|
| `hole` | `["Ah", "Kd"]` | Your 2 cards |
| `board` | `["7c", "8c", "2h"]` | 0, 3, 4 or 5 board cards |
| `table_size` | `6` | Players dealt in, 2–9 |
| `position` | `"CO"` | Your seat, from `preflop.POSITIONS` |
| `players_in` | `4` | Players who started this street, including you |
| `opponents_now` | `2` or `None` | Opponents still in at your turn |
| `raised_before` | `False` | Preflop: did anyone raise before you? |
| `pot` | `80` or `None` | Section 4's rule |
| `to_call` | `20` or `None` | 0 if nobody bet |

**`Analysis`**: what comes out.

| Field | Filled when |
|---|---|
| `street` | Always |
| `hand_label` | Always |
| `hand_name` | Flop, turn, river |
| `draws` | Flop, turn |
| `equity_by_opponents` | Always: `{1: Equity, 2: Equity, …}` up to `players_in − 1` |
| `chart_action` | Preflop |
| `equity_needed` | Once `pot` and `to_call` are given |
| `ev_call` | Once `pot` and `to_call` are given, at your turn |
| `action`, `reason` | At your turn |
| `warnings` | Always: the random-hands assumption, plus any files still stubbed |

**`Equity(win, margin)`**, e.g. `Equity(0.41, 0.004)` = 41% ± 0.4%. **`Draw(name, outs, cards)`**, e.g. `Draw("Flush draw", 9, ["2c", …])`.

### Seats (agreed), first to act first
| Players | Seats |
|---|---|
| 2 | BTN (also posts the small blind), BB |
| 3 | BTN, SB, BB |
| 4 | CO, BTN, SB, BB |
| 5 | HJ, CO, BTN, SB, BB |
| 6 | LJ, HJ, CO, BTN, SB, BB |
| 7 | UTG, LJ, HJ, CO, BTN, SB, BB |
| 8 | UTG, MP, LJ, HJ, CO, BTN, SB, BB |
| 9 | UTG, UTG+1, MP, LJ, HJ, CO, BTN, SB, BB |

Teammate B decides which seats count as early, middle, late and blinds at each table size.

---

## 6. How the engine is used

```python
from poker import HandState, analyze

# 1. When the flop is read: no opponents_now / pot / to_call yet -> the equity table
state = HandState(hole=["Ah", "Kd"], board=["7c", "8c", "2h"], table_size=6, position="CO", players_in=4)
result = analyze(state)          # result.equity_by_opponents = {1: ..., 2: ..., 3: ...}, hand name, draws

# 2. At your turn: fill in the rest -> pot odds and advice (equity is cached, so this is instant)
state.opponents_now, state.pot, state.to_call = 2, 80, 20
result = analyze(state)          # result.equity_needed = 0.20, result.action, result.reason
```

**What `analyze()` does:**
1. **Check the input:** `cards.validate()` plus range checks on the numbers. Bad input raises `InvalidHand`.
2. **Work out the street** from the number of board cards.
3. **Preflop:** `preflop.preflop_advice()` gives the chart action, its reason and the strength table.
4. **Flop, turn, river:** `evaluate.hand_name()`, then `postflop.find_draws()` (not on the river), then `equity.equity()` for each opponent count.
5. **When pot and to_call are given:** compute `odds.equity_needed()`. At your turn, also compute `odds.ev_call()` and, postflop, `postflop.postflop_advice()`.
6. **Add warnings.**

**It never makes decisions itself.** Preflop decisions belong to Teammate B; postflop decisions to Teammate C.

---

## 7. Who does what

| | **Teammate A: core and joining** | **Teammate B: preflop** | **Teammate C: flop, turn, river** |
|---|---|---|---|
| Name | | | |
| Files | `cards.py`, `evaluate.py`, `equity.py`, `odds.py`, `engine.py` | `preflop.py`, `poker/data/*.csv`, `scripts/build_preflop_equity.py` | `postflop.py` |
| Builds | Real `evaluate.py` (hand rank, type, readable name) and `equity.py` (exact plus sampled, multi-opponent loop, margin, fixed seed); keeps `engine.py` working; later connects the engine to the snapshot app, since the model is on the laptop | Seat groups per table size; the chosen chart written as `preflop_chart.csv`; `chart_action`; `strength_table` reading `preflop_equity.csv`; runs the build script once `equity.py` is real | `find_draws` (outs by trying each unseen card, named draws); `postflop_advice` (the rules below, with the constants tuned on worked examples) |
| Tests | Wheel straight, kickers, board plays, flush beats straight; AA vs 1 ≈ 85%; exact vs sampled within margin; cross-check against treys on a few hundred hands | Every seat has a group; every hand has a chart answer; strength table matches DeucesCracked for 5+ hands | Flush draw = 9 outs, open-ended straight draw = 8, gutshot = 4; every advice branch; exactly breaking even; `to_call == 0` |
| Done when | `analyze()` returns real hand names and equity | Any 2 cards plus a seat gives a chart answer and a real strength table | Any board plus bets gives draws, outs and a real suggestion |
| Report section | System design: vision to poker; how equity is computed and checked (including a convergence chart) | How preflop advice works, its sources and limits | How postflop advice works, worked examples, limits |

**Postflop rules for Teammate C**, with fair share = 1 ÷ (opponents + 1):
- **Facing a bet:**
  - **Fold** if equity is below what's needed.
  - **Raise** if equity is at least `RAISE_MARGIN` above what's needed **and** at least `RAISE_SHARE` × fair share.
  - **Call** otherwise.
- **No bet:** **bet** if equity is at least `BET_SHARE` × fair share, otherwise **check**.
- **Starting constants:** `RAISE_MARGIN = 0.15`, `RAISE_SHARE = 1.5`, `BET_SHARE = 1.3`. These are guesses to tune, not established numbers; record any changes and why in the report.

**Teammate B's preflop rule:** the chart decides the action preflop, with no raise and facing a raise as separate columns. The strength table is shown next to it, but doesn't override it.

### Not waiting on each other
- **Teammate A:** `cards.py` and `odds.py` are already real, so make `evaluate.py` and `equity.py` real first, since B and C use them.
- **Teammate B:** seat groups and the chart need nothing from anyone, so start there. Build the equity CSV last; the script refuses to run while `equity.py` is a stub.
- **Teammate C:** start `find_draws` by calling eval7 directly, e.g. `eval7.evaluate` and `eval7.handtype` on `cards.to_eval7(...)`, then switch to `evaluate.hand_type` once it's real. `postflop_advice` needs only numbers, so it can be fully written and tested now.

---

## 8. Getting started

1. **Pull** the latest `main`.
2. **Install** into your environment: `pip install eval7 pytest`. If eval7 won't install (on Windows it may need a compiler if there's no ready-made wheel), tell the team. The fallback is treys, and only `evaluate.py` and `equity.py` change.
3. **Run `pytest`** from the `Final_Project` folder. Every test should pass on the stubs. `test_to_eval7` is skipped until eval7 is installed.
4. **Make a branch** for your part, e.g. `git switch -c <name>/preflop`.
5. **Build your part and add tests to your own test file.** Test with hand-made inputs too, not just the stubs' fixed 50%, so your code is checked at 10% and 90% equity.
6. **Before each pull request:** `pytest` passes, set `IS_STUB = False` in finished files, and get a teammate to review.
7. **Merge into `main`.** If you need a change to `contract.py`, agree it with the team first.

**Notebooks:** one per person, e.g. `poker_demo_<name>.ipynb`, because notebooks merge badly.

---

## 9. Timeline (due about mid-December; confirm the exact date)

| Dates | What |
|---|---|
| **Dec 1** | Agree on owners; commit this skeleton; everyone installs eval7 and runs `pytest` |
| **Dec 2–3** | A: real `evaluate.py` and `equity.py`. B: seat groups, chart CSV, `chart_action`. C: `postflop_advice`, then `find_draws` |
| **Dec 4** | B builds `preflop_equity.csv` and checks it against DeucesCracked; pull requests reviewed and merged |
| **Dec 5** | Joining day: run the same 5–10 worked example hands through `analyze()` together; tune C's constants; fix anything odd |
| **Dec 6–9** | Snapshot app: read hand at 1280, board at 2560, confirm screen, inputs, results display. Measure prediction time on the GPU. Burst voting if time allows |
| **Dec 10–12** | Record full test hands (new sessions, not Julien's frames); score the full system; write the report |
| **After** | Buffer before the due date |

If time runs short, cut burst voting and interface polish before cutting the system test or the report.

---

## 10. Still to decide

1. **Who is Teammate A, B and C.**
2. **The starting-hand chart.** For a no-limit game, a modern no-limit chart by position, such as PokerNews' range charts, fits better than the Sklansky groups, which were built for limit hold'em and appear online in versions that disagree. Whichever is chosen, cite it in `preflop_chart.csv`'s owner notes and in the report.
3. **Opponents who raised.** For now, equity assumes random hands, a known limitation stated in the warnings. If there's time, treat a raiser as holding a stronger range, e.g. a top-X% range parsed by eval7.

---

## 11. Report outline

1. **Problem and system overview:** camera to cards to advice; snapshot design and why.
2. **Data:** synthetic sets, our real sessions, labeling pipeline, crop training.
3. **Card reader results:** quick_train → v1 → v2 on Julien's held-out session; input sizes; same-deck caveat.
4. **Poker engine:** hand evaluation, equity (exact vs sampled, convergence chart, DeucesCracked check), preflop chart, postflop rules, worked examples.
5. **Full-system test:** recorded hands, complete-hand accuracy, prediction speed.
6. **Limitations and future work:** same deck; small test set; random-opponent assumption; pot odds ignore future bets; live video.

### Caveats to state
- **One deck:** all real sessions used one Bicycle deck design.
- **Small test set:** 118 test frames shows a low error rate, not zero.
- **Synthetic validation:** training curves are on synthetic images; only Julien's test shows real performance.
- **Equity assumes random opponents.**
- **Not optimal play:** the advice is training guidance, not GTO.

---

## 12. Gotchas

- **The model isn't in Git.** `runs/train_v2/weights/best.pt` (5.5 MB) is only on the Windows laptop. Copy it to any computer that needs to read cards.
- **Don't name a file `HANDOFF.md` in this repo.** The laptop has an untracked file with that name, so pulling a committed one would make Git stop with an error.
- **`T` vs `10`:** card names use `10`; starting-hand labels use `T`.
- **The `pot` definition** in section 4. Getting it wrong silently breaks pot odds.
- **Ruff:** the school workspace formats Python to 88 characters on save. If VS Code shows "Ruff encountered a problem", run **Ruff: Restart Server** from the Command Palette.
