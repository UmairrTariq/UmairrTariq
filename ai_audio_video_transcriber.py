from pathlib import Path
import tempfile
import gradio as gr
import torch
import whisper
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
WHISPER_NAME = "base" if DEVICE == "cuda" else "tiny"
SUMMARY_NAME = "google/flan-t5-small"
print(f"Loading models on {DEVICE}...")
asr = whisper.load_model(WHISPER_NAME, device=DEVICE)
tokenizer = AutoTokenizer.from_pretrained(SUMMARY_NAME)
summarizer = AutoModelForSeq2SeqLM.from_pretrained(SUMMARY_NAME).to(DEVICE)
summarizer.eval()

def make_chunks(text, chunk_size=360, overlap=40):
    token_ids = tokenizer.encode(text, add_special_tokens=False)
    chunks = []
    start = 0
    while start < len(token_ids):
        piece = token_ids[start:start + chunk_size]
        chunks.append(tokenizer.decode(piece, skip_special_tokens=True))
        if start + chunk_size >= len(token_ids):
            break
        start += chunk_size - overlap
    return chunks

def summarize_text(text):
    summaries = []
    for chunk in make_chunks(text):
        prompt = "Summarize this transcript in clear study notes: " + chunk
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
        inputs = {key: value.to(DEVICE) for key, value in inputs.items()}
        with torch.inference_mode():
            output = summarizer.generate(**inputs, max_new_tokens=100, num_beams=3)
        summaries.append(tokenizer.decode(output[0], skip_special_tokens=True).strip())
    return "\n\n".join(summaries) if summaries else "No transcript available."

def transcribe_and_summarize(file_path):
    if not file_path:
        raise gr.Error("Choose an audio or video file first.")
    result = asr.transcribe(
        str(file_path), fp16=(DEVICE == "cuda"), temperature=0, verbose=False
    )
    transcript = result.get("text", "").strip()
    if not transcript:
        raise gr.Error("No speech was detected in this file.")
    summary = summarize_text(transcript)

    folder = Path(tempfile.mkdtemp(prefix="audio_video_notes_"))
    transcript_path = folder / "transcript.txt"
    summary_path = folder / "summary.txt"
    transcript_path.write_text(transcript, encoding="utf-8")
    summary_path.write_text(summary, encoding="utf-8")
    return transcript, summary, str(transcript_path), str(summary_path)

with gr.Blocks(title="AI Audio and Video Notes") as demo:
    gr.Markdown("# AI Audio & Video Transcriber + Summarizer")
    gr.Markdown("Whisper creates the transcript. FLAN-T5 creates study notes.")
    media_input = gr.File(
        label="Choose an audio or video file", file_types=["audio", "video"],
        type="filepath"
    )
    run_button = gr.Button("Transcribe and summarize", variant="primary")
    with gr.Row():
        transcript_box = gr.Textbox(label="Full transcript", lines=14)
        summary_box = gr.Textbox(label="AI study notes", lines=14)
    with gr.Row():
        transcript_file = gr.File(label="Download transcript")
        summary_file = gr.File(label="Download summary")

    run_button.click(
        fn=transcribe_and_summarize, inputs=media_input,
        outputs=[transcript_box, summary_box, transcript_file, summary_file]
    )
if __name__ == "__main__":
    demo.queue().launch(share=False)
