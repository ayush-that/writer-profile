import os
import unittest
from unittest.mock import patch

import httpx
import scrape_profiles as profiles


@patch.dict(os.environ, {"TWITTER_API_KEY": "legacy"}, clear=True)
class ProfileSampleTests(unittest.TestCase):
    @patch.object(httpx, "get")
    def test_uses_one_page_and_caps_the_local_sample(self, get):
        os.environ.update(PROFILE_X_PROVIDER="blipbird", BLIPBIRD_API_KEY="sample")
        get.return_value.json.return_value = {
            "data": {"tweets": [{"text": "first"}, {"text": "second"}]},
            "has_next_page": True,
            "next_cursor": "p2",
        }
        posts = profiles.fetch_tweets("demo", count=1)
        self.assertEqual(profiles.analyze_voice(posts)["example_posts"], ["first"])
        get.assert_called_once_with(
            "https://api.blipbird.com/twitter/user/last_tweets",
            params={"userName": "demo"},
            headers={"X-API-Key": "sample"},
            follow_redirects=False,
            timeout=30,
        )

    @patch.object(httpx, "get")
    def test_requires_a_separate_key(self, get):
        os.environ["PROFILE_X_PROVIDER"] = "blipbird"
        with self.assertRaisesRegex(SystemExit, "BLIPBIRD_API_KEY"):
            profiles.fetch_tweets("demo")
        get.assert_not_called()

    @patch.object(httpx, "get")
    def test_failed_legacy_read_cannot_replace_a_profile(self, get):
        os.environ["BLIPBIRD_API_KEY"] = "unused"
        get.side_effect = httpx.HTTPError("410 Gone")
        self.assertIsNone(profiles.build_profile("demo", "demo"))
        self.assertEqual(get.call_args.kwargs["headers"]["X-API-Key"], "legacy")
        self.assertEqual(get.call_args.kwargs["params"]["count"], 200)
        get.assert_called_once()
