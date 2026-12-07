import unittest

from app.agents.competitor import CompetitorAgent
from app.agents.writer import WriterAgent
from app.services.youtube_data import extract_id


class FakeLLM:
    def __init__(self, response):
        self.response = response

    def generate_json(self, system, prompt):
        return self.response


class PipelineComponentTests(unittest.TestCase):
    def test_extract_youtube_video_and_channel_urls(self):
        self.assertEqual(extract_id("https://www.youtube.com/watch?v=abcdefghijk"), ("video", "abcdefghijk"))
        self.assertEqual(extract_id("https://youtu.be/abcdefghijk"), ("video", "abcdefghijk"))
        self.assertEqual(extract_id("https://www.youtube.com/@samplechannel"), ("channel", "@samplechannel"))

    def test_competitor_agent_counts_real_sample(self):
        agent = CompetitorAgent()
        agent.llm = FakeLLM({"recurring_questions": ["Why?"], "audience_needs": [], "objections": [], "content_gaps": [], "recurring_topics": [], "competitor_patterns": [], "opportunities": [], "limitations": []})
        discovery = {
            "status": "partial", "requested_channels": 10,
            "channels": [{"channel": "Sample", "source": "https://youtube.com/@sample", "videos": [
                {"views": 100, "comments": [{"text": "Why does this happen?"}]},
                {"views": 200, "comments": [{"text": "Very useful"}]},
            ], "comments_count": 2}],
        }
        result = agent.run(discovery, "science")
        self.assertEqual(result["channels_found"], 1)
        self.assertEqual(result["comments_sampled"], 2)
        self.assertEqual(result["question_comments_sampled"], 1)
        self.assertEqual(result["status"], "partial")

    def test_no_comments_means_no_audience_claims(self):
        agent = CompetitorAgent()
        agent.llm = FakeLLM({"recurring_questions": ["invented"], "audience_needs": ["invented"], "objections": ["invented"], "content_gaps": ["invented"], "recurring_topics": ["invented"], "competitor_patterns": ["pattern"], "opportunities": [], "limitations": []})
        result = agent.run({"status": "complete", "channels": [{"channel": "Sample", "videos": []}]}, "science")
        self.assertEqual(result["insights"]["recurring_questions"], [])
        self.assertEqual(result["insights"]["audience_needs"], [])
        self.assertEqual(result["insights"]["competitor_patterns"], ["pattern"])

    def test_writer_marks_complete_script_and_counts_words(self):
        narration = " ".join(["Подтверждённое объяснение и конкретный пример." for _ in range(300)])
        agent = WriterAgent()
        agent.llm = FakeLLM({
            "title_options": ["Title 1", "Title 2", "Title 3"],
            "segments": [{"time": "00:00-01:00", "purpose": "hook", "narration": narration, "visual": "scene", "audio_editing": "music", "sources": []}],
            "full_narration": narration,
        })
        result = agent.run({}, "topic", target_minutes=3)
        self.assertGreater(result["quality"]["word_count"], 250)
        self.assertFalse(result["quality"]["is_template"])
        self.assertEqual(result["quality"]["length_check"], "pass")


if __name__ == "__main__":
    unittest.main()
