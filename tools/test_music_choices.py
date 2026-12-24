import unittest
from music_choices import shortlist, selected


class MusicChoices(unittest.TestCase):
    def setUp(self):
        self.ids = ["501", "502", "503"]
        self.ctx = ("example", 28, "2026-01-02")
        self.rows = [dict(handle="example", observed=self.ctx[2], audio_type="music",
                          audio_id=i, title="Song " + i, artist="Example", duration_ms=28000,
                          temporary_link="discard") for i in self.ids]

    def test_order_and_choice(self):
        songs = shortlist(self.rows, self.ids[::-1], *self.ctx)
        self.assertEqual(selected(songs, 1, *self.ctx)["audio_id"], "503")
        self.assertEqual(selected(songs, 3, *self.ctx)["audio_id"], "501")
        self.assertNotIn("temporary_link", songs[0])
        self.assertTrue(songs[0]["preview"].endswith("/503/"))

    def test_no_default(self):
        for pick in (None, 0, 4, True):
            with self.assertRaises(ValueError):
                selected(self.rows, pick, *self.ctx)

    def test_reject_bad_sets(self):
        for ids in (self.ids[:2], ["501"] * 3, ["501", "502", "504"]):
            with self.assertRaises(ValueError):
                shortlist(self.rows, ids, *self.ctx)
        for change in (dict(handle="other"), dict(observed="2026-01-01"),
                       dict(duration_ms=27999), dict(audio_type="original_sound"),
                       dict(title="song  502 ")):
            with self.assertRaises(ValueError):
                shortlist([dict(self.rows[0], **change)] + self.rows[1:], self.ids, *self.ctx)
