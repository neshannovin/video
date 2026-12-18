import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from video_studio.core import (
    VideoInfo,
    build_assignments,
    build_ffmpeg_command,
    build_filter_complex,
    normalize_crop,
    safe_output_path,
)


class CoreTests(unittest.TestCase):
    def test_default_crop_filter_uses_full_width_and_top_region(self):
        filter_text = build_filter_complex({
            "output_width": 1080,
            "output_height": 1920,
            "crop": {"x": 0, "y": 0, "width": 100, "height": 68.3},
        })
        self.assertIn("scale=1080:1920", filter_text)
        self.assertIn("crop=1080:1310", filter_text)
        self.assertIn("overlay=0:0", filter_text)
        self.assertIn("[vout]", filter_text)

    def test_crop_is_clamped_to_frame(self):
        crop = normalize_crop({"x": 80, "y": 90, "width": 100, "height": 100})
        self.assertEqual(crop, {"x": 80.0, "y": 90.0, "width": 20.0, "height": 10.0})

    def test_command_maps_original_audio_and_limits_duration(self):
        info = VideoInfo("source.mp4", 12.5, 480, 854, 30)
        command = build_ffmpeg_command(
            "ffmpeg", "source.mp4", "replace.mp4", "out.mp4", info,
            {"output_width": 720, "output_height": 1280, "fps": 30,
             "preset": "medium", "crf": 20,
             "crop": {"x": 0, "y": 0, "width": 100, "height": 68.3}},
        )
        self.assertIn("-map", command)
        self.assertIn("0:a?", command)
        self.assertIn("12.500000", command)
        self.assertIn("-stream_loop", command)


    def test_cycle_assignment_is_ordered(self):
        plan = build_assignments(["a", "b", "c"], ["r1", "r2"], "cycle")
        self.assertEqual(plan, {"a": "r1", "b": "r2", "c": "r1"})

    def test_mixed_assignment_prefers_manual_choice(self):
        plan = build_assignments(
            ["a", "b"], ["r1", "r2"], "mixed", {"a": "r2"},
            rng=__import__("random").Random(1),
        )
        self.assertEqual(plan["a"], "r2")
        self.assertIn(plan["b"], {"r1", "r2"})

    def test_manual_assignment_leaves_unselected_rows_empty(self):
        plan = build_assignments(["a", "b"], ["r1"], "manual", {"a": "r1"})
        self.assertEqual(plan, {"a": "r1", "b": ""})

    def test_output_names_do_not_overwrite(self):
        with TemporaryDirectory() as temp:
            source = str(Path(temp) / "clip.mp4")
            first = safe_output_path(temp, source)
            Path(first).touch()
            second = safe_output_path(temp, source)
            self.assertNotEqual(first, second)
            self.assertTrue(second.endswith("clip_edited_2.mp4"))

    def test_output_paths_are_unique_within_one_batch(self):
        with TemporaryDirectory() as temp:
            reserved = set()
            first = safe_output_path(temp, "/folder_a/clip.mp4", reserved)
            second = safe_output_path(temp, "/folder_b/clip.mp4", reserved)
            self.assertNotEqual(first, second)
            self.assertTrue(second.endswith("clip_edited_2.mp4"))


if __name__ == "__main__":
    unittest.main()
