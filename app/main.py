"""NN Gambit: read your cards with the phone camera and get poker advice.

Run from the Final_Project folder:
    streamlit run app/main.py --server.address 0.0.0.0
"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import reader  # noqa: E402
from poker import HandState, InvalidHand, analyze, preflop  # noqa: E402
from poker.cards import DECK  # noqa: E402

STREET_NAMES = {0: "flop", 3: "turn", 4: "river"}


@st.cache_resource
def get_model():
    return reader.load_model() if reader.WEIGHTS.exists() else None


def new_hand():
    st.session_state.hand_number = st.session_state.get("hand_number", 0) + 1
    st.session_state.hole = []
    st.session_state.board = []
    st.session_state.hand_image = None
    st.session_state.board_image = None
    st.session_state.board_warning = None
    st.session_state.raised = False
    st.session_state.strong = 0
    st.session_state.my_turn = False


def read_hand():
    photo = st.session_state[f"hand_photo_{st.session_state.hand_number}"]
    if photo:
        st.session_state.hole, st.session_state.hand_image = reader.read_hand_photo(
            get_model(), photo
        )


def read_board():
    photo = st.session_state[f"board_photo_{st.session_state.hand_number}"]
    if not photo:
        return
    old = st.session_state.board
    count = 3 if not old else len(old) + 1
    new, st.session_state.board_image = reader.read_board_photo(
        get_model(), photo, count
    )
    missing = [card for card in old if card not in new]
    st.session_state.board_warning = (
        f"{', '.join(missing)} was on the board before but wasn't read this time. Check the cards below."
        if missing
        else None
    )
    st.session_state.board = new


def show_advice(state, waiting_for_pot):
    try:
        with st.spinner("Working out the odds..."):
            result = analyze(state)
    except InvalidHand as error:
        st.error(str(error))
        return

    st.subheader(f"{result.street.title()}: {result.hand_label}")
    if result.hand_name:
        st.write(result.hand_name)
    if result.action:
        st.success(f"**{result.action.upper()}**  \n{result.reason}")
    elif result.chart_action:
        st.info(f"The starting-hand chart says: **{result.chart_action}**")
    if waiting_for_pot:
        st.info("Enter the pot to get advice for your turn.")
    if result.equity_needed is not None:
        st.write(f"Calling needs {result.equity_needed:.0%} to break even.")
    for draw in result.draws:
        st.write(f"{draw.name}: {draw.outs} outs")

    st.write("Chance of winning by number of opponents still in:")
    st.dataframe(
        {
            "Opponents": list(result.equity_by_opponents),
            "Win": [f"{e.win:.0%}" for e in result.equity_by_opponents.values()],
        },
        hide_index=True,
    )
    for warning in result.warnings:
        st.caption(warning)


if "hand_number" not in st.session_state:
    new_hand()

model = get_model()
hand = st.session_state.hand_number
board = st.session_state.board

st.title("NN Gambit")

with st.sidebar:
    st.header("Game")
    table_size = st.number_input("Players at the table", 2, 9, 6)
    big_blind = st.number_input("Big blind (chips)", min_value=0.01, value=2.0)
    st.button("New hand", on_click=new_hand, type="primary")
    if model is None:
        st.info("Model weights not found, so enter cards by hand.")

st.subheader("Your seat")
before = st.number_input(preflop.SEAT_PROMPT, 0, table_size - 1, 0)
position = preflop.seat_from_players_before(table_size, before)
st.caption(preflop.describe_seat(position, table_size))

st.subheader("Your cards")
st.file_uploader(
    "Photo of your cards", type=["jpg", "jpeg", "png"], key=f"hand_photo_{hand}"
)
st.button("Read my cards", on_click=read_hand, disabled=model is None)
if st.session_state.hand_image is not None:
    st.image(st.session_state.hand_image)
st.multiselect(
    "Your 2 cards (fix any mistakes here)", DECK, max_selections=2, key="hole"
)

st.subheader("This hand")
players_in = st.number_input(
    "Players in at the start of this street, including you", 2, table_size, table_size
)
raised = False
if not board:
    raised = st.checkbox("Someone raised before you", key="raised")
st.session_state.strong = min(st.session_state.strong, players_in - 1)
st.number_input(
    "Opponents who showed strength (raised or bet big)", 0, players_in - 1, key="strong"
)

my_turn = st.toggle("It's my turn", key="my_turn")
opponents_now = pot = to_call = None
if my_turn:
    opponents_now = st.number_input(
        "Opponents still in", 1, players_in - 1, players_in - 1
    )
    pot = st.number_input(
        "Pot, including bets this street (chips)",
        min_value=0.0,
        value=None,
        placeholder="Enter the pot",
        key=f"pot_{hand}_{len(board)}",
    )
    to_call = st.number_input(
        "Amount to call (chips, 0 if nobody bet)",
        min_value=0.0,
        value=0.0,
        key=f"to_call_{hand}_{len(board)}",
    )
waiting_for_pot = my_turn and pot is None
if waiting_for_pot:
    opponents_now = to_call = None

state = None
if len(st.session_state.hole) == 2:
    state = HandState(
        hole=st.session_state.hole,
        board=board,
        table_size=table_size,
        position=position,
        players_in=players_in,
        opponents_now=opponents_now,
        raised_before=raised,
        pot=pot,
        to_call=to_call,
        big_blind=big_blind,
        strong_opponents=st.session_state.strong,
    )

if state and not board:
    show_advice(state, waiting_for_pot)

st.subheader("Board")
if len(board) < 5:
    st.file_uploader(
        "Photo of the board", type=["jpg", "jpeg", "png"], key=f"board_photo_{hand}"
    )
    st.button(
        f"Read the {STREET_NAMES[len(board)]}",
        on_click=read_board,
        disabled=model is None,
    )
if st.session_state.board_image is not None:
    st.image(st.session_state.board_image)
if st.session_state.board_warning:
    st.warning(st.session_state.board_warning)
st.multiselect(
    "Board cards, left to right (fix any mistakes here)",
    DECK,
    max_selections=5,
    key="board",
)

if state and board:
    show_advice(state, waiting_for_pot)
