import random
import unittest

from solution import NOTES, Event, PianoKeys, active_after_each, sound_changes


def down(key):
    return Event("keydown", key)


def up(key):
    return Event("keyup", key)


def press(note, button=0):
    return Event("mousedown", note, button)


def release(note="", button=0):
    return Event("mouseup", note, button)


def move(note=""):
    return Event("mousemove", note)


BLUR = Event("blur")


def brute_active(history, slide):
    """Decide each note from the full history, with no stored state."""
    result = []
    for note in ("C", "D", "E", "F", "G", "A"):
        by_key = False
        for e in reversed(history):
            if e.kind == "blur":
                break
            if e.kind in ("keydown", "keyup") and e.value in (note, note.lower()):
                by_key = e.kind == "keydown"
                break
        # Find the latest event that decides whether the left button is down on a key.
        start = None
        for i in range(len(history) - 1, -1, -1):
            e = history[i]
            if e.kind == "blur" or (e.kind == "mouseup" and e.button == 0):
                break
            if e.kind == "mousedown" and e.button == 0:
                start = i
                break
        by_mouse = False
        if start is not None and history[start].value:
            place = history[start].value
            if slide:
                for e in history[start:]:
                    if e.kind == "mousemove":
                        place = e.value
            by_mouse = place == note
        if by_key or by_mouse:
            result.append(note)
    return result


def random_events(rng, size):
    events = []
    for _ in range(size):
        kind = rng.choice(["keydown"] * 4 + ["keyup"] * 4 + ["mousedown", "mouseup"] * 3
                          + ["mousemove"] * 3 + ["blur"])
        if kind in ("keydown", "keyup"):
            events.append(Event(kind, rng.choice("cdefgaCDEFGA") if rng.random() < 0.9
                                else rng.choice(["k", "Enter", "ArrowUp", "Shift", ""])))
        elif kind == "blur":
            events.append(BLUR)
        else:
            events.append(Event(kind, rng.choice(["C", "D", "E", "F", "G", "A", ""]),
                                rng.choice([0, 0, 0, 1, 2])))
    return events


class SourceExamples(unittest.TestCase):
    def test_chord_releases_one_key_at_a_time(self):
        self.assertEqual(active_after_each([down("c"), down("e"), up("c"), up("e")]),
                         [["C"], ["C", "E"], ["E"], []])
        self.assertEqual(active_after_each([down("c"), down("e"), up("e"), up("c")]),
                         [["C"], ["C", "E"], ["C"], []])

    def test_other_keys_change_nothing(self):
        for key in ("k", "Enter", "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"):
            with self.subTest(key=key):
                self.assertEqual(active_after_each([down("c"), down(key), up(key)]), [["C"]] * 3)
                self.assertEqual(active_after_each([down(key), up(key)]), [[], []])


class BaseRules(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(NOTES, ("C", "D", "E", "F", "G", "A"))

    def test_every_key_by_both_inputs(self):
        for note in ("C", "D", "E", "F", "G", "A"):
            with self.subTest(note=note):
                self.assertEqual(active_after_each([down(note.lower()), up(note.lower())]), [[note], []])
                self.assertEqual(active_after_each([press(note), release(note)]), [[note], []])

    def test_all_six_together_from_left_to_right(self):
        self.assertEqual(active_after_each([down(k) for k in "agfedc"])[-1],
                         ["C", "D", "E", "F", "G", "A"])

    def test_same_note_from_both_inputs(self):
        self.assertEqual(active_after_each([down("d"), press("D"), release("D"), up("d")]),
                         [["D"], ["D"], ["D"], []])
        self.assertEqual(active_after_each([down("d"), press("D"), up("d"), release("D")]),
                         [["D"], ["D"], ["D"], []])

    def test_mouse_and_keyboard_on_different_notes(self):
        self.assertEqual(active_after_each([press("A"), down("c"), release(), up("c")]),
                         [["A"], ["C", "A"], ["C"], []])

    def test_repeated_keydown_needs_one_release(self):
        self.assertEqual(active_after_each([down("g")] * 3 + [up("g")]), [["G"]] * 3 + [[]])

    def test_release_outside_or_over_another_key(self):
        self.assertEqual(active_after_each([press("F"), release("")]), [["F"], []])
        self.assertEqual(active_after_each([press("F"), release("G")]), [["F"], []])

    def test_moving_does_not_change_the_pressed_key(self):
        self.assertEqual(active_after_each([press("F"), move("G"), move(""), release()]),
                         [["F"], ["F"], ["F"], []])

    def test_other_mouse_buttons(self):
        self.assertEqual(active_after_each([press("C", 2), press("C", 1)]), [[], []])
        self.assertEqual(active_after_each([press("C"), press("D", 2), release("D", 2), release("C")]),
                         [["C"], ["C"], ["C"], []])

    def test_new_press_after_a_lost_release(self):
        self.assertEqual(active_after_each([press("C"), press("D"), release()]), [["C"], ["D"], []])
        self.assertEqual(active_after_each([press("C"), press("")]), [["C"], []])

    def test_shift_between_press_and_release(self):
        self.assertEqual(active_after_each([down("c"), down("Shift"), up("C"), up("Shift")]),
                         [["C"], ["C"], [], []])
        self.assertEqual(active_after_each([down("E"), up("e")]), [["E"], []])

    def test_release_without_a_press(self):
        self.assertEqual(active_after_each([up("c"), release("C"), BLUR]), [[], [], []])

    def test_blur_clears_both_inputs_and_repeat_restores(self):
        self.assertEqual(active_after_each([down("c"), press("E"), BLUR, down("c")]),
                         [["C"], ["C", "E"], [], ["C"]])

    def test_empty_input(self):
        self.assertEqual(active_after_each([]), [])
        self.assertEqual(sound_changes([]), [])
        self.assertEqual(PianoKeys().active(), [])

    def test_instances_are_independent(self):
        one, two = PianoKeys(), PianoKeys()
        one.handle(down("c"))
        self.assertEqual((one.active(), two.active()), (["C"], []))

    def test_returned_list_is_a_copy(self):
        piano = PianoKeys()
        piano.handle(down("c")).clear()
        self.assertEqual(piano.active(), ["C"])

    def test_bad_events_raise_and_change_nothing(self):
        piano = PianoKeys()
        piano.handle(down("c"))
        bad = [Event("click", "C"), Event("", ""), Event("mousedown", "c"), Event("mousedown", "B"),
               Event("mouseup", "CD"), Event("mousemove", "H"), Event("mousedown", "C", -1),
               Event("mouseup", "C", True), Event("mousedown", "C", 0.0),
               Event("keydown", None), Event("keyup", 3), Event("mousedown", 0)]
        for event in bad:
            with self.subTest(event=event):
                with self.assertRaises(ValueError):
                    piano.handle(event)
                self.assertEqual(piano.active(), ["C"])


class Adversarial(unittest.TestCase):
    def test_late_keyup_after_blur_does_not_touch_the_mouse(self):
        self.assertEqual(active_after_each([down("c"), BLUR, press("C"), up("c"), release()]),
                         [["C"], [], ["C"], ["C"], []])

    def test_two_cases_of_one_letter_are_one_hold(self):
        self.assertEqual(active_after_each([down("a"), down("A"), up("a"), up("A")]),
                         [["A"], ["A"], [], []])

    def test_names_that_only_contain_a_letter_are_ignored(self):
        for key in ("End", "Delete", "F1", "Alt", "CapsLock", "c ", "\uff43", "\u0441", "", "0"):
            with self.subTest(key=key):
                self.assertEqual(active_after_each([down(key), down("e"), up(key)]), [[], ["E"], ["E"]])


class Variants(unittest.TestCase):
    def test_slide_follows_the_pointer(self):
        events = [press("C"), move("D"), move(""), move("E"), release("E"), move("F")]
        self.assertEqual(active_after_each(events, slide=True), [["C"], ["D"], [], ["E"], [], []])

    def test_slide_needs_a_press_that_starts_on_a_key(self):
        self.assertEqual(active_after_each([move("C"), press(""), move("C")], slide=True), [[], [], []])
        self.assertEqual(active_after_each([press("C", 2), move("D")], slide=True), [[], []])

    def test_slide_leaves_the_keyboard_alone(self):
        self.assertEqual(active_after_each([down("d"), press("D"), move("E"), release()], slide=True),
                         [["D"], ["D"], ["D", "E"], ["D"]])

    def test_slide_ends_at_blur(self):
        self.assertEqual(active_after_each([press("C"), BLUR, move("D")], slide=True), [["C"], [], []])

    def test_sound_starts_once_and_stops_at_the_last_release(self):
        events = [down("c"), down("c"), press("C"), up("c"), release()]
        self.assertEqual(sound_changes(events), [[("start", "C")], [], [], [], [("stop", "C")]])

    def test_sound_lists_stops_before_starts(self):
        self.assertEqual(sound_changes([press("C"), move("D")], slide=True),
                         [[("start", "C")], [("stop", "C"), ("start", "D")]])
        self.assertEqual(sound_changes([down("a"), down("c"), BLUR])[-1], [("stop", "C"), ("stop", "A")])


class Randomized(unittest.TestCase):
    def test_against_full_history_check(self):
        rng = random.Random(12)
        for _ in range(400):
            events = random_events(rng, rng.randrange(0, 40))
            for slide in (False, True):
                want = [brute_active(events[:i + 1], slide) for i in range(len(events))]
                self.assertEqual(active_after_each(events, slide), want)
                before = set()
                for changes, now in zip(sound_changes(events, slide), want):
                    self.assertEqual({n for w, n in changes if w == "start"}, set(now) - before)
                    self.assertEqual({n for w, n in changes if w == "stop"}, before - set(now))
                    before = set(now)


if __name__ == "__main__":
    unittest.main()
