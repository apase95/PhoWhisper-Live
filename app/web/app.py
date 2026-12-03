"""Build the optional UI without importing or loading model weights."""

import gradio as gr

from app.web.callbacks import clear_outputs, render_spectrogram, run_transcription


def build_app():
    """Wire local upload/recording, visualization and serialized inference."""
    with gr.Blocks(
        title="PhoWhisper CT2", theme=gr.themes.Soft(), analytics_enabled=False
    ) as demo:
        gr.Markdown(
            "# PhoWhisper CT2\nLocal WAV transcription with CTranslate2. "
            "Audio and transcripts are processed locally; "
            "Gradio may retain temporary audio files on this machine."
        )
        audio = gr.Audio(
            sources=["upload", "microphone"],
            type="filepath",
            format="wav",
            label="WAV audio",
        )
        plot = gr.Plot(label="Log-Mel spectrogram")
        button = gr.Button("Transcribe", variant="primary")
        transcript = gr.Textbox(label="Transcript", lines=8, interactive=False)
        gr.ClearButton([audio, plot, transcript])
        audio.change(clear_outputs, outputs=[plot, transcript], queue=False).then(
            render_spectrogram, inputs=audio, outputs=plot
        )
        button.click(
            run_transcription,
            inputs=[audio],
            outputs=transcript,
            concurrency_limit=1,
            concurrency_id="local-inference",
        )
    return demo.queue(default_concurrency_limit=1)


if __name__ == "__main__":
    from app.web.cli import main

    main()
