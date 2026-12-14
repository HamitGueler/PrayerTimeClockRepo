import json
import tempfile
import unittest
from pathlib import Path

from HelperClasses.AdhanAudioProfile import AdhanAudioProfile, load_adhan_profiles


class AdhanAudioProfileTests(unittest.TestCase):
    def test_profile_interpolates_between_preanalysed_values(self):
        profile = AdhanAudioProfile(100, [0.0, 0.4, 1.0])

        self.assertEqual(profile.value_at(0), 0.0)
        self.assertEqual(profile.value_at(50), 0.2)
        self.assertEqual(profile.value_at(150), 0.7)
        self.assertEqual(profile.value_at(500), 1.0)

    def test_profiles_are_loaded_by_audio_basename(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "adhan.json").write_text(
                json.dumps({"intervalMs": 100, "values": [0.1, 0.5]}),
                encoding="utf-8",
            )

            profiles = load_adhan_profiles(path)

            self.assertEqual(profiles["adhan"].value_at(100), 0.5)

    def test_invalid_profile_falls_back_without_reactivity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "adhan.json").write_text("invalid", encoding="utf-8")

            self.assertEqual(load_adhan_profiles(path), {})


if __name__ == "__main__":
    unittest.main()


class ProfileDynamicsTest(unittest.TestCase):
    def test_packaged_profiles_have_visible_dynamics(self):
        # The ornament can only react if the profile actually moves: the old
        # profiles sat between 0.8 and 1.0 for most of the recording.
        directory = Path(__file__).resolve().parents[1] / "src" / "AudioProfiles"
        for name, profile in load_adhan_profiles(str(directory)).items():
            audible = sorted(value for value in profile.values if value > 0.02)
            spread = audible[int(len(audible) * 0.9)] - audible[int(len(audible) * 0.1)]
            self.assertGreater(spread, 0.35, name)
            self.assertLessEqual(profile.interval_ms, 50, name)
