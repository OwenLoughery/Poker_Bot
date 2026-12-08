"""Tests for app/reader.py using made-up boxes, so they run without the model."""

from app import reader
from PIL import Image


def test_two_corners_of_one_card_count_once():
    boxes = [("Ah", 0.9, 100), ("Ah", 0.7, 300), ("Kd", 0.8, 500)]
    assert reader.best_cards(boxes) == {"Ah": (0.9, 200), "Kd": (0.8, 500)}


def test_hand_keeps_the_two_most_confident_cards():
    boxes = [("Ah", 0.9, 100), ("Kd", 0.85, 400), ("Ah", 0.95, 120), ("4h", 0.3, 410)]
    assert reader.read_hand(boxes) == ["Ah", "Kd"]


def test_hand_with_only_one_card_found():
    assert reader.read_hand([("Ah", 0.9, 100)]) == ["Ah"]


def test_board_is_left_to_right():
    boxes = [("9d", 0.9, 700), ("Ks", 0.9, 100), ("6c", 0.9, 400), ("Ks", 0.8, 200)]
    assert reader.read_board(boxes, 3) == ["Ks", "6c", "9d"]


def test_board_drops_extra_low_confidence_cards():
    boxes = [("Ks", 0.9, 100), ("6c", 0.9, 400), ("9d", 0.9, 700), ("6s", 0.3, 410)]
    assert reader.read_board(boxes, 3) == ["Ks", "6c", "9d"]


def test_phone_photo_is_turned_upright(tmp_path):
    path = tmp_path / "sideways.jpg"
    exif = Image.Exif()
    exif[0x0112] = 6  # what an iPhone writes for an upright photo stored sideways
    Image.new("RGB", (40, 30)).save(path, exif=exif)
    assert reader.open_photo(path).size == (30, 40)
