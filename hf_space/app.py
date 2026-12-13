import gradio as gr

def status():
    return (
        "MysteryToon AI compute endpoint is online.\n"
        "No paid model or paid hardware is configured.\n"
        "Video generation is not enabled in this prototype."
    )

with gr.Blocks(title="MysteryToon AI Compute") as demo:
    gr.Markdown("# 🕯️ MysteryToon AI Compute")
    gr.Markdown("Free-tier compute placeholder. No billing or paid hardware.")
    output = gr.Textbox(label="Status", value=status(), lines=4)
    refresh = gr.Button("Check status")
    refresh.click(fn=status, outputs=output)

if __name__ == "__main__":
    demo.launch()
