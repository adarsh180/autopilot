"""High-retention motion-graphics storyboard generator using Gemini API (with built-in rich demo fallback)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .config import get_env
from .trends import TrendCandidate

VALID_LAYOUTS = (
    "hook_slam",
    "chart_stat",
    "split_compare",
    "workflow_nodes",
    "glass_card",
    "closing_punch",
    "globe_3d",
    "dsa_stack",
    "dsa_queue",
    "dsa_array",
    "physics_reactor",
    "physics_neural",
    "physics_wave",
)


@dataclass
class ScenePlan:
    index: int
    narration: str
    visual_query: str
    badge_label: str
    badge_value: str
    mood: str
    layout: str = "glass_card"
    stat_number: int | None = None
    stat_prefix: str = "+"
    stat_suffix: str = "%"
    chart_bars: list[int] = field(default_factory=list)
    left_label: str = ""
    left_value: str = ""
    right_label: str = ""
    right_value: str = ""
    workflow_steps: list[str] = field(default_factory=list)
    globe_from: dict[str, Any] | None = None
    globe_to: dict[str, Any] | None = None
    dsa_items: list[str] = field(default_factory=list)
    dsa_target_index: int | None = None
    formula_text: str = ""


@dataclass
class VideoStoryboard:
    source_topic: str
    framework: str
    title: str
    hook: str
    description: str
    instagram_caption: str
    hashtags: list[str]
    tags: list[str]
    scenes: list[ScenePlan]

    @property
    def full_narration(self) -> str:
        return " ".join(s.narration.strip() for s in self.scenes if s.narration.strip())

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_topic": self.source_topic,
            "framework": self.framework,
            "title": self.title,
            "hook": self.hook,
            "description": self.description,
            "instagram_caption": self.instagram_caption,
            "hashtags": self.hashtags,
            "tags": self.tags,
            "scenes": [s.__dict__ for s in self.scenes],
        }


def _pick_daily_framework(frameworks: list[str]) -> str:
    if not frameworks:
        return "Data Shock & Actionable Takeaway"
    day_idx = datetime.now(timezone.utc).timetuple().tm_yday
    return frameworks[day_idx % len(frameworks)]


def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _auto_layout(idx: int, total: int, raw_layout: str) -> str:
    if raw_layout in VALID_LAYOUTS:
        return raw_layout
    if idx == 1:
        return "hook_slam"
    if idx == total:
        return "closing_punch"
    cycle = ["chart_stat", "split_compare", "glass_card", "workflow_nodes"]
    return cycle[(idx - 2) % len(cycle)]


def _build_prompt(
    cfg: dict[str, Any],
    candidates: list[TrendCandidate],
    framework: str,
    recent_topics: list[str],
    manual_topic: str | None = None,
) -> str:
    brand = cfg["brand"]
    scfg = cfg["script"]
    target_sec = scfg.get("target_duration_seconds", 45)
    target_words = int(target_sec * 2.65)

    if manual_topic:
        topic_block = f"MANDATORY TOPIC:\n- {manual_topic}"
    else:
        lines = []
        for i, c in enumerate(candidates[:12], 1):
            lines.append(f"{i}. [{c.region} | {c.source}] {c.title} — {c.summary[:180]}")
        topic_block = "TODAY'S LIVE US + INDIA TRENDING STORIES:\n" + "\n".join(lines)

    recent_block = "\n".join(f"- {t}" for t in recent_topics[-10:]) or "None yet."

    return f"""You are a senior motion-graphics director writing a fast-paced, high-retention vertical video (Vox / MagnatesMedia / Fireship style) for YouTube Shorts and Instagram Reels.

BRAND & AUDIENCE:
- Brand: {brand['name']}
- Niche: {brand['niche']}
- Dual Audience: {brand['audience']} (Sharp global English appealing to both US and Indian working professionals!)
- Today's Story Framework: {framework}

{topic_block}

RECENTLY COVERED TOPICS (DO NOT REPEAT):
{recent_block}

QUALITY & MOTION-GRAPHICS RULES:
1. Pick the single highest-impact story above (or use the mandatory topic) and give it an ORIGINAL, insightful editorial angle.
2. Scene 1 MUST open with a sharp 2-second curiosity gap — NO "Did you know", "Hey guys", or "In today's video".
3. Total spoken length: ~{target_words} words (~{target_sec} seconds at brisk creator pace).
4. Split into {scfg.get('min_scenes', 7)} to {scfg.get('max_scenes', 9)} punchy scenes (10–15 words each) so visuals whip-cut every 3–5 seconds.
5. Assign a rich Remotion motion-graphic `layout` to EVERY scene:
   - Scene 1: `"hook_slam"` (big kinetic headline in `badge_value`, 2–4 words)
   - Final scene: `"closing_punch"` (memorable takeaway in `badge_value`, 2–4 words)
   - Middle scenes: mix `"physics_reactor"`, `"physics_neural"`, `"physics_wave"`, `"globe_3d"`, `"dsa_stack"`, `"dsa_queue"`, `"dsa_array"`, `"chart_stat"`, `"split_compare"`, `"workflow_nodes"`, and `"glass_card"` so no two adjacent scenes share a layout!
   - Use `"physics_reactor"` when explaining nuclear fission, energy cores, turbines, or thermal power physics.
   - Use `"physics_neural"` when explaining AI models, predictive control, sensors, or machine learning inference (pass 2 short action labels in `workflow_steps`).
   - Use `"physics_wave"` when explaining base-level physics equations, energy conversion, chips, quantum, or electromagnetism (pass `formula_text` like `"E = mc²"` or `"P = V × I"`).
   - When `layout == "globe_3d"`, include `globe_from` (`{{"name": "SILICON VALLEY", "lon": -122.0, "lat": 37.4}}`) and `globe_to` (`{{"name": "BENGALURU", "lon": 77.6, "lat": 12.97}}`) for a 3D rotating Earth globe + glowing geodesic arc.
   - When `layout == "dsa_stack"` (LIFO push/pop), `"dsa_queue"` (FIFO enqueue/dequeue), or `"dsa_array"` (contiguous RAM memory scan), include `dsa_items` (list of 4–5 short values like `["14", "29", "45", "77", "92"]`) and optional `dsa_target_index` (int 0–4).
   - When `layout == "chart_stat"`, include `stat_number` (integer), `stat_prefix` (e.g. "+", "$"), `stat_suffix` (e.g. "%", "B", "x"), and 5 ascending `chart_bars` (ints 15–100).
   - When `layout == "split_compare"`, include `left_label`, `left_value`, `right_label`, `right_value`.
   - When `layout == "workflow_nodes"`, include `workflow_steps` (list of 3 crisp 2–4 word steps).
6. Every scene also includes `visual_query` (3–5 words for optional Pexels vertical B-roll) and `mood` (`"dark_tech"`, `"finance"`, `"electric"`, or `"warm_insight"`).

Return STRICT JSON:
{{
  "source_topic": "Exact headline chosen",
  "title": "Punchy <= 62 char YouTube Shorts title",
  "hook": "Opening 1-sentence hook",
  "description": "3-sentence YouTube Shorts description + CTA",
  "instagram_caption": "Engaging Instagram Reels caption with hook, key bullets, comment question, and 8 hashtags",
  "hashtags": ["#Shorts", "#TechCareers", "#SmartMoney", "#AI", "#FutureOfWork"],
  "tags": ["tech career", "us india tech", "ai tools", "smart money", "productivity"],
  "scenes": [
    {{
      "index": 1,
      "layout": "hook_slam",
      "narration": "Punchy opening line.",
      "visual_query": "glass skyscraper city night",
      "badge_label": "2026 SHIFT",
      "badge_value": "Budget Rewired",
      "mood": "dark_tech"
    }}
  ]
}}
"""


def generate_storyboard(
    cfg: dict[str, Any],
    candidates: list[TrendCandidate],
    recent_topics: list[str],
    manual_topic: str | None = None,
    demo_mode: bool = False,
) -> VideoStoryboard:
    """Generate a motion-graphics storyboard via Gemini API or built-in rich demo fallback."""
    framework = _pick_daily_framework(cfg["script"].get("story_frameworks", []))
    api_key = get_env("GEMINI_API_KEY")

    if demo_mode or not api_key:
        if not demo_mode and not api_key:
            print("[scriptwriter] GEMINI_API_KEY not set — falling back to built-in motion-graphics demo script.")
        return _demo_storyboard(framework, manual_topic)

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    model_name = cfg["script"].get("model", "gemini-2.5-flash")
    prompt = _build_prompt(cfg, candidates, framework, recent_topics, manual_topic)

    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.75,
            response_mime_type="application/json",
        ),
    )

    data = _extract_json(response.text)
    raw_scenes = [s for s in data.get("scenes", []) if str(s.get("narration", "")).strip()]
    total = len(raw_scenes)
    scenes = [
        ScenePlan(
            index=idx,
            narration=str(s["narration"]).strip(),
            visual_query=str(s.get("visual_query", "modern technology office vertical")).strip(),
            badge_label=str(s.get("badge_label", "")).strip()[:24],
            badge_value=str(s.get("badge_value", "")).strip()[:32],
            mood=str(s.get("mood", "dark_tech")).strip(),
            layout=_auto_layout(idx, total, str(s.get("layout", ""))),
            stat_number=int(s["stat_number"]) if s.get("stat_number") is not None else None,
            stat_prefix=str(s.get("stat_prefix", "+")),
            stat_suffix=str(s.get("stat_suffix", "%")),
            chart_bars=[int(x) for x in s.get("chart_bars", [])][:5],
            left_label=str(s.get("left_label", "")),
            left_value=str(s.get("left_value", "")),
            right_label=str(s.get("right_label", "")),
            right_value=str(s.get("right_value", "")),
            workflow_steps=[str(x) for x in s.get("workflow_steps", [])][:3],
            globe_from=s.get("globe_from"),
            globe_to=s.get("globe_to"),
            dsa_items=[str(x) for x in s.get("dsa_items", [])][:5],
            dsa_target_index=int(s["dsa_target_index"]) if s.get("dsa_target_index") is not None else None,
            formula_text=str(s.get("formula_text", "")).strip()[:24],
        )
        for idx, s in enumerate(raw_scenes, 1)
    ]

    if not scenes:
        raise RuntimeError("Gemini returned an empty scene list.")

    return VideoStoryboard(
        source_topic=str(data.get("source_topic", manual_topic or "Daily Tech & Money Trend")),
        framework=framework,
        title=str(data.get("title", "The Hidden Tech Shift Nobody Talks About"))[:95],
        hook=str(data.get("hook", scenes[0].narration)),
        description=str(data.get("description", "")),
        instagram_caption=str(data.get("instagram_caption", "")),
        hashtags=[str(h) for h in data.get("hashtags", cfg["upload"]["default_hashtags"])],
        tags=[str(t) for t in data.get("tags", [])],
        scenes=scenes,
    )


def _demo_storyboard(framework: str, manual_topic: str | None = None) -> VideoStoryboard:
    topic = manual_topic or "How Global Apps Move Your Data Across Earth Using Arrays, Stacks & Queues"
    scenes = [
        ScenePlan(
            index=1,
            layout="hook_slam",
            narration="Every single tap on your phone triggers three classic data structures in under fifty milliseconds.",
            visual_query="glowing fiber optic server room dark",
            badge_label="HOW TECH WORKS",
            badge_value="50ms Global Engine",
            mood="dark_tech",
        ),
        ScenePlan(
            index=2,
            layout="globe_3d",
            narration="First, your request races across undersea cables from Silicon Valley servers straight to Bengaluru and back.",
            visual_query="earth from space night lights",
            badge_label="3D GLOBAL ROUTE",
            badge_value="14,000 KM IN 48ms",
            mood="dark_tech",
            globe_from={"name": "SILICON VALLEY", "lon": -122.0, "lat": 37.4},
            globe_to={"name": "BENGALURU", "lon": 77.6, "lat": 12.97},
        ),
        ScenePlan(
            index=3,
            layout="dsa_array",
            narration="Inside RAM, an Array stores values side by side in contiguous memory addresses so your CPU jumps straight to index three in O of one time.",
            visual_query="microchip circuit board macro",
            badge_label="DATA STRUCTURE #1",
            badge_value="Contiguous Array",
            mood="finance",
            dsa_items=["14", "29", "45", "77", "92"],
            dsa_target_index=3,
        ),
        ScenePlan(
            index=4,
            layout="dsa_stack",
            narration="Next, your browser history and Undo button use a Stack. Last in, first out—so popping removes the top frame instantly.",
            visual_query="coding screen terminal dark",
            badge_label="DATA STRUCTURE #2",
            badge_value="Stack (LIFO)",
            mood="electric",
            dsa_items=["10", "24", "42", "99"],
        ),
        ScenePlan(
            index=5,
            layout="dsa_queue",
            narration="Meanwhile, millions of incoming requests line up inside a Queue. First in, first out—enqueued at the rear and served cleanly from the front.",
            visual_query="highway traffic light trails night",
            badge_label="DATA STRUCTURE #3",
            badge_value="Queue (FIFO)",
            mood="warm_insight",
            dsa_items=["R1", "R2", "R3", "R4"],
        ),
        ScenePlan(
            index=6,
            layout="closing_punch",
            narration="Master how Arrays, Stacks, and Queues actually move in memory, and every tech interview suddenly makes sense.",
            visual_query="software engineer confident desk",
            badge_label="BOTTOM LINE",
            badge_value="Visualize The Code",
            mood="dark_tech",
        ),
    ]
    return VideoStoryboard(
        source_topic=topic,
        framework=framework,
        title="How Arrays, Stacks & Queues Power Global Apps in 50ms #Shorts",
        hook=scenes[0].narration,
        description=(
            "Every time you tap an app, your request flies across the planet and hits Arrays, Stacks, and Queues in RAM.\n\n"
            "Watch how contiguous memory indexing, LIFO stack push/pop, and FIFO queue pipelines actually move.\n\n"
            "Follow for daily 6 PM IST visual tech & career breakdowns! #Shorts #DSA #ComputerScience"
        ),
        instagram_caption=(
            "Every tap on your phone triggers 3 classic data structures in under 50 milliseconds.\n\n"
            "- Array: Contiguous RAM addresses -> O(1) index jump\n"
            "- Stack (LIFO): Push & Pop from the TOP\n"
            "- Queue (FIFO): Enqueue at REAR, Dequeue from FRONT\n\n"
            "Which algorithm should we animate next—Binary Search, Trees, or Dijkstra's Shortest Path?\n\n"
            "#DSA #ComputerScience #Coding #TechCareers #SoftwareEngineering #Algorithms #IndiaTech #SiliconValley"
        ),
        hashtags=["#Shorts", "#DSA", "#Algorithms", "#ComputerScience", "#TechCareers"],
        tags=["data structures", "stack queue array", "algorithms visual", "coding interview", "computer science"],
        scenes=scenes,
    )
