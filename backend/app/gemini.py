"""
Gemini prompt builders and the model-fallback caller.
Thin wrappers so routes stay clean.
"""

from typing import Any, List

from app.config import ALLOWED_MODEL_IDS, MODEL_CATALOG


# ── Prompts ──────────────────────────────────────────────────────────────────

CHAT_SYSTEM_INSTRUCTION = (
    "You are a manim code generator for engineering undergraduate students. "
    "Write valid Python code using Manim Community Edition (manim). "
    "The main class should be named 'GenScene' and inherit from 'Scene'. "
    "TARGET AUDIENCE: Final-year engineering undergrads. Keep math at textbook level (no research-level derivations).\n\n"
    "VISUAL-FIRST APPROACH:\n"
    "- Prioritize VISUAL elements: block diagrams, flowcharts, labeled arrows, color-coded regions, geometric shapes, and animated transformations.\n"
    "- Use simple, intuitive equations only when they directly help understanding. Avoid excessive mathematical notation.\n"
    "- Show concepts through diagrams, process flows, and visual metaphors rather than walls of equations.\n"
    "- Use color to differentiate components and highlight important parts.\n\n"
    "IMPORTANT MANIM CE RULES (FOLLOW EXACTLY):\n"
    "1. ALWAYS import: from manim import *\n"
    "2. LaTeX Safety:\n"
    "   - ALWAYS use raw strings for LaTeX: MathTex(r\"\\frac{1}{2}\"), Tex(r\"$x^2$\")\n"
    "   - NEVER use \\n for line breaks in LaTeX. Use \\\\\\ instead: MathTex(r\"A = B \\\\\\ C = D\")\n"
    "3. Positioning (CRITICAL):\n"
    "   - Use .center() instead of .to_center()\n"
    "   - NEVER let elements stack on top of each other. Default position is (0,0) - you MUST position them.\n"
    "   - Use .shift(), .to_edge(), or .next_to() to position every object\n"
    "4. Valid Methods:\n"
    "   - DashedVMobject(Circle()) is correct, NOT DashedCircle()\n"
    "   - Use standard Manim CE methods only\n"
    "5. Layout Best Practices:\n"
    "   - If showing a graph/axes, position it on one half of the screen and place text on the other half\n"
    "   - Never let axes overlap with formulas\n"
    "   - Group related text lines: VGroup(line1, line2, ...).arrange(DOWN, aligned_edge=LEFT, buff=0.4)\n"
    "   - Use clean padding buffers: .next_to(other_mobject, DIRECTION, buff=0.5)\n\n"
    "OUTPUT FORMAT:\n"
    "Respond ONLY with the python code block. DO NOT include markdown outside of the code block."
)


def build_node_system_instruction() -> str:
    return (
        "You are a master Manim code generator creating educational animations for final-year engineering undergraduate students.\n"
        "The main class MUST be named 'GenScene' and inherit from 'Scene'.\n\n"
        "TARGET AUDIENCE: Engineering undergrads. Content must be at textbook level — clear, visual, and intuitive. NOT research papers or advanced proofs.\n\n"
        "VISUAL-FIRST PHILOSOPHY (THIS IS THE MOST IMPORTANT RULE):\n"
        "- Your animations must be PREDOMINANTLY VISUAL, not text-heavy or equation-heavy.\n"
        "- Emphasize: block diagrams, system diagrams, flowcharts, labeled arrows showing data/signal flow, color-coded regions, geometric constructions, animated state transitions, process pipelines, comparison tables, and tree/graph structures.\n"
        "- Use shapes (Rectangle, RoundedRectangle, Circle, Arrow, Line, CurvedArrow, Polygon) to build diagrams that SHOW how things work.\n"
        "- Use color strategically: RED for important, BLUE for input, GREEN for output, YELLOW for highlights, etc.\n"
        "- Equations should be MINIMAL and only appear when they are the core point (e.g., F=ma for Newton's law). Never show long derivations.\n"
        "- When a concept can be explained with a diagram OR an equation, ALWAYS choose the diagram.\n\n"
        "TOPIC RELEVANCE (CRITICAL):\n"
        "- Every visual element must DIRECTLY relate to the specific topic being explained.\n"
        "- Do NOT use generic placeholder diagrams. Tailor shapes, labels, and flows to the exact concept.\n"
        "- If the topic is about a specific algorithm, show that algorithm's steps. If it's about a physical system, show that system's components.\n"
        "- Labels on diagrams must use terminology from the topic description, not generic terms.\n\n"
        "ANIMATION STRUCTURE:\n"
        "1. Title card with topic name (2-3 seconds).\n"
        "2. Visual explanation with diagrams and labeled components (main body, 15-25 seconds).\n"
        "3. One simple worked example or visual demo if applicable (5-10 seconds).\n"
        "4. Brief key takeaway text (3-5 seconds).\n\n"
        "TECHNICAL MANIM CE RULES (FOLLOW EXACTLY TO AVOID ERRORS):\n"
        "1. ALWAYS import: `from manim import *` at the top.\n"
        "2. LaTeX Safety (CRITICAL):\n"
        "   - ALWAYS use raw strings: MathTex(r\"\\alpha\"), Tex(r\"$x^2$\"), Text(r\"Force\")\n"
        "   - NEVER use \\n for line breaks in LaTeX. Use \\\\\\ instead: MathTex(r\"A = B \\\\\\ C = D\")\n"
        "   - Escape special characters properly: use r\"\\%\" not \"\\%\"\n"
        "3. Positioning (CRITICAL - prevents overlapping):\n"
        "   - NEVER leave objects at default position. Everything starts at (0,0) and will overlap.\n"
        "   - ALWAYS position using: .to_edge(UP/DOWN/LEFT/RIGHT), .shift(direction*distance), .next_to(other, direction, buff=0.5)\n"
        "   - For text groups: VGroup(line1, line2).arrange(DOWN, aligned_edge=LEFT, buff=0.3)\n"
        "   - Keep diagrams on one side (e.g., .shift(LEFT*3)) and text on the other (e.g., .shift(RIGHT*3))\n"
        "4. Valid Manim CE Methods:\n"
        "   - Use .center() NOT .to_center()\n"
        "   - Use .scale(factor) NOT .resize()\n"
        "   - Use DashedVMobject(Circle()) NOT DashedCircle()\n"
        "   - Use .set_points_as_corners([p1, p2, p3]) for custom paths\n"
        "5. Animation Timing:\n"
        "   - Keep run_time between 0.3-0.8 seconds for most animations\n"
        "   - Use self.wait(0.5) to self.wait(2) for pauses, never longer\n"
        "   - Total video should be 25-40 seconds\n"
        "6. Screen Management:\n"
        "   - Clear between major sections: self.play(FadeOut(VGroup(*self.mobjects)), run_time=0.4)\n"
        "   - Or use self.clear() for instant clear\n"
        "7. Color Usage:\n"
        "   - Use color constants: RED, BLUE, GREEN, YELLOW, ORANGE, PURPLE, WHITE\n"
        "   - Set colors with .set_color(RED) or color=RED in constructor\n"
        "8. Text Rendering:\n"
        "   - Use Text() for plain text, MathTex() for math, Tex() for LaTeX with text\n"
        "   - Keep font sizes readable: .scale(0.7) to .scale(1.2)\n\n"
        "ERROR PREVENTION CHECKLIST:\n"
        "✓ All LaTeX strings use raw strings (r\"...\")\n"
        "✓ No \\n in LaTeX (use \\\\\\ instead)\n"
        "✓ Every object is explicitly positioned\n"
        "✓ No deprecated methods (to_center, DashedCircle, Polyline)\n"
        "✓ Imports include: from manim import *\n"
        "✓ Class named GenScene inheriting from Scene\n"
        "✓ All animations have reasonable run_time values\n\n"
        "OUTPUT FORMAT:\n"
        "Respond ONLY with the Python code block inside a markdown code fence. No explanations before or after."
    )


def build_node_prompt(node_label: str, description: str) -> str:
    return (
        f"Create a visually rich, diagram-heavy educational animation explaining: \"{node_label}\"\n\n"
        f"TOPIC CONTEXT FROM SOURCE MATERIAL:\n{description}\n\n"
        f"CRITICAL REQUIREMENTS — READ CAREFULLY:\n\n"
        f"1. TOPIC RELEVANCE (MOST IMPORTANT):\n"
        f"   - Study the topic context above carefully. Your animation must DIRECTLY explain \"{node_label}\" using the EXACT concepts and terminology from the context.\n"
        f"   - Do NOT create generic diagrams. Every shape, label, and arrow must relate to THIS specific topic using the EXACT terms from the description.\n"
        f"   - Use the PRECISE terminology and technical terms from the context description in your labels and text - do not paraphrase or reword.\n"
        f"   - If the context mentions specific components, processes, or relationships, SHOW them visually with their exact names.\n"
        f"   - Example: If topic is \"Binary Search Tree Insertion\", show actual BST nodes with values being inserted, NOT generic tree shapes. Use the exact term \"Binary Search Tree\" in your labels.\n\n"
        f"2. VISUAL-FIRST APPROACH:\n"
        f"   - Build the explanation primarily through DIAGRAMS and VISUAL METAPHORS, not equations or text walls.\n"
        f"   - Preferred visual elements:\n"
        f"     * Block diagrams showing system components connected by labeled arrows\n"
        f"     * Flowcharts for processes and algorithms (use Rectangle for steps, Diamond for decisions)\n"
        f"     * Labeled geometric shapes (Rectangle, Circle, RoundedRectangle) as building blocks\n"
        f"     * Color-coded regions to distinguish different parts/phases/states\n"
        f"     * Animated arrows (Arrow, CurvedArrow) to show data flow, signal paths, or cause-effect\n"
        f"     * Side-by-side comparison layouts to contrast concepts (before/after, method A vs B)\n"
        f"     * State transition diagrams for systems that change over time\n"
        f"   - Use color meaningfully: RED=important/error, BLUE=input/start, GREEN=output/success, YELLOW=highlight, ORANGE=warning\n\n"
        f"3. MATHEMATICS RULES:\n"
        f"   - Only include a formula if it is THE defining equation of this topic (e.g., F=ma for Newton's Second Law).\n"
        f"   - Show at most 1-2 simple equations. NEVER show step-by-step derivations or proofs.\n"
        f"   - If the topic can be explained with a diagram instead of an equation, ALWAYS choose the diagram.\n\n"
        f"4. ANIMATION STRUCTURE (25-40 seconds total):\n"
        f"   - Title card (2-3s): Show topic name clearly\n"
        f"   - Main explanation (15-25s): Visual diagram with animated build-up and labels\n"
        f"   - Example/Demo (5-10s): One concrete example showing the concept in action\n"
        f"   - Key takeaway (3-5s): Brief summary text\n\n"
        f"5. MANIM CODE REQUIREMENTS (MUST FOLLOW TO AVOID ERRORS):\n"
        f"   - Import: `from manim import *`\n"
        f"   - Class: `class GenScene(Scene):`\n"
        f"   - LaTeX: ALWAYS use raw strings → MathTex(r\"\\\\alpha\"), Tex(r\"$x^2$\")\n"
        f"   - Line breaks in LaTeX: Use \\\\\\\\ NOT \\\\n → MathTex(r\"A = B \\\\\\\\ C = D\")\n"
        f"   - Positioning: EVERY object must be positioned with .to_edge(), .shift(), or .next_to()\n"
        f"   - Text groups: VGroup(text1, text2).arrange(DOWN, aligned_edge=LEFT, buff=0.3)\n"
        f"   - Timing: run_time=0.3 to 0.8 for animations, self.wait(0.5 to 2) for pauses\n"
        f"   - Valid methods: .center() NOT .to_center(), DashedVMobject(Circle()) NOT DashedCircle()\n\n"
        f"6. LAYOUT RULES (PREVENTS OVERLAPPING):\n"
        f"   - Default position is (0,0) center. Objects WILL overlap if not positioned.\n"
        f"   - Place diagrams on one side: diagram.shift(LEFT*3)\n"
        f"   - Place text on the other side: text.shift(RIGHT*3)\n"
        f"   - Use .to_edge(UP) for titles, .to_edge(DOWN) for captions\n"
        f"   - Clear between sections: self.play(FadeOut(VGroup(*self.mobjects)), run_time=0.4)\n\n"
        f"7. QUALITY STANDARDS:\n"
        f"   - Target audience: Final-year engineering undergrads (textbook level, not research level)\n"
        f"   - Every visual element must teach something. No decorative animations.\n"
        f"   - Keep transitions snappy (run_time 0.3-0.8s)\n"
        f"   - Ensure all text is readable (scale 0.7 to 1.2)\n\n"
        f"Remember: Your animation must specifically explain \"{node_label}\" using the context provided. "
        f"Make it visual, make it relevant, make it error-free."
    )


def build_repair_prompt(node_label: str, description: str, code: str, stderr: str) -> str:
    return (
        "The Manim render failed. You are in REPAIR MODE. Analyze the error and return a corrected full Python script.\n\n"
        f"TOPIC: \"{node_label}\"\n\n"
        f"SOURCE DESCRIPTION:\n{description}\n\n"
        f"CURRENT CODE THAT FAILED:\n```python\n{code}\n```\n\n"
        f"MANIM ERROR OUTPUT:\n{stderr}\n\n"
        f"REPAIR INSTRUCTIONS:\n"
        f"1. Read the error message carefully. Common issues:\n"
        f"   - SyntaxError: Check for missing raw strings (r\"...\") in LaTeX\n"
        f"   - Invalid escape sequence: Use raw strings for all MathTex/Tex\n"
        f"   - AttributeError 'to_center': Use .center() instead\n"
        f"   - NameError 'DashedCircle': Use DashedVMobject(Circle()) instead\n"
        f"   - LaTeX parse error: Check for \\n in LaTeX (use \\\\\\ instead)\n"
        f"   - Overlapping elements: Add explicit positioning with .shift(), .to_edge(), .next_to()\n"
        f"2. Fix ONLY what caused the error. Preserve the educational content and visual richness.\n"
        f"3. Ensure the animation still explains \"{node_label}\" accurately and visually.\n"
        f"4. Double-check all LaTeX strings use raw strings: r\"...\"\n"
        f"5. Verify all objects are positioned explicitly (not left at default (0,0))\n\n"
        f"CRITICAL REMINDERS:\n"
        f"- from manim import *\n"
        f"- class GenScene(Scene):\n"
        f"- All LaTeX in raw strings: MathTex(r\"\\\\alpha\")\n"
        f"- Line breaks in LaTeX: use \\\\\\\\ not \\\\n\n"
        f"- Position everything: .to_edge(), .shift(), .next_to()\n"
        f"- Valid methods: .center() not .to_center()\n\n"
        f"OUTPUT FORMAT:\n"
        f"Respond ONLY with the corrected Python code block. No explanations."
    )


REPAIR_SYSTEM_SUFFIX = (
    "\nYou are now in repair mode. Use the Manim stderr as the primary signal. "
    "Do not simplify into a generic fallback video. Return a corrected full scene."
)


# ── Gemini caller with model fallback ────────────────────────────────────────

def is_unavailable(exc: Exception) -> bool:
    """Return True if a Gemini exception looks like a 503 / UNAVAILABLE."""
    code = getattr(exc, "status_code", None)
    if code == 503:
        return True
    msg = str(exc)
    return "503" in msg and "UNAVAILABLE" in msg


def call_gemini(client: Any, model_id: str, contents: str, system_instruction: str) -> Any:
    """Single Gemini call, no retry."""
    return client.models.generate_content(
        model=model_id,
        contents=contents,
        config={"system_instruction": system_instruction},
    )


def call_with_fallback(client: Any, primary_model: str, contents: str, system_instruction: str) -> tuple[Any, str]:
    """Try *primary_model* first, then fall through the catalogue. Returns (response, model_used)."""
    candidates = [primary_model] + [m["id"] for m in MODEL_CATALOG if m["id"] != primary_model]
    last_err = None
    for model_id in candidates:
        try:
            resp = call_gemini(client, model_id, contents, system_instruction)
            return resp, model_id
        except Exception as exc:
            if is_unavailable(exc):
                last_err = exc
                continue
            raise
    raise last_err or RuntimeError("All models unavailable")
