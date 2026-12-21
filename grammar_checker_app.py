import gradio as gr
import language_tool_python
from pathlib import Path

LANGUAGE = "en-US"
OUTPUT_FILE = Path("corrected_text.txt")
tool = language_tool_python.LanguageTool(LANGUAGE)

def check_grammar(text):
    cleaned_text = (text or "").strip()
    if not cleaned_text:
        return "", [], "Please paste some text first.", None
    matches = tool.check(cleaned_text)
    issue_rows = []
    for match in matches:
        original = cleaned_text[match.offset:match.offset + match.error_length]
        suggestions = match.replacements[:3]
        suggestion_text = " / ".join(suggestions) or "Review manually"
        issue_rows.append([
            match.rule_issue_type.title(),
            original,
            suggestion_text,
            match.message,
        ])
    corrected_text = tool.correct(cleaned_text)
    OUTPUT_FILE.write_text(corrected_text, encoding="utf-8")
    status = f"Found {len(matches)} possible issue(s)."
    return corrected_text, issue_rows, status, str(OUTPUT_FILE)

demo = gr.Interface(
    fn=check_grammar,
    inputs=gr.Textbox(label="Paste your text", lines=7),
    outputs=[
        gr.Textbox(label="Suggested correction", lines=7),
        gr.Dataframe(
            headers=["Type", "Original", "Suggestion", "Explanation"],
            label="Detected issues",
            interactive=False,
        ),
        gr.Textbox(label="Status"),
        gr.File(label="Download corrected text"),
    ],
    title="ClearWrite | Python Grammar Checker",
    description="Paste text, inspect suggestions, and download the corrected version."
)

if __name__ == "__main__":
    demo.launch()
