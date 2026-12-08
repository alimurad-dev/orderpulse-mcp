import gradio as gr
from backend.main import app as fastapi_app

with gr.Blocks(title="OrderPulse MCP Server") as demo:
    gr.Markdown(
        '''
        # OrderPulse MCP Server (Live)
        - **MCP Endpoint:** `/mcp` (Bearer Token Protected)
        - **Health Endpoint:** `/health`
        '''
    )

app = gr.mount_gradio_app(fastapi_app, demo, path="/")