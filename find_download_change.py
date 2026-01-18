import gradio as gr
from huggingface_hub import HfApi, hf_hub_download, logging as hf_logging
import docker
import os
import requests
import shutil

# --- Configuration & Terminal Logging ---
hf_logging.set_verbosity_info() # Forces tqdm progress bars in terminal

MODELS_DIR = os.path.expanduser("~/models")
CONTAINER_NAME = "local-ai-llama-server"
api = HfApi()
client = docker.from_env()

os.makedirs(MODELS_DIR, exist_ok=True)

# --- Logic: Disk Space ---
def check_disk_space():
    """Returns free space in GB for the models directory."""
    total, used, free = shutil.disk_usage(MODELS_DIR)
    free_gb = free / (1024**3)
    return f" Free Disk Space: {free_gb:.2f} GB"

# --- Logic: Tab 1 - Discovery & Download ---
def search_hf_models(task_type):
    """Searches HF for popular GGUF models."""
    try:
        query = "gguf"
        if task_type == "Coding": query = "coder gguf"
        elif task_type == "Math": query = "math gguf"
        elif task_type == "Medical": query = "medical gguf"
        
        models = api.list_models(search=query, sort="downloads", limit=20)
        results = [(f"{m.modelId} ( {m.downloads})", m.modelId) for m in models if "gguf" in m.modelId.lower()]
        return gr.update(choices=results[:10], value=results[0][1] if results else None)
    except Exception:
        return gr.update(choices=[], value=None)

def get_files_in_repo(repo_id):
    """Lists files with size metadata."""
    if not repo_id: return gr.update(choices=[], value=None)
    try:
        repo_info = api.model_info(repo_id, files_metadata=True)
        files = [(f"{f.rfilename} ({f.size/(1024**3):.2f} GB)", f.rfilename) 
                 for f in repo_info.siblings if f.rfilename.endswith(".gguf")]
        return gr.update(choices=files, value=files[0][1] if files else None)
    except Exception:
        return gr.update(choices=[], value=None)

def start_download(repo_id, filename):
    """Downloads while printing progress to Terminal ONLY."""
    if not repo_id or not filename:
        return " Please select both a repo and a file."
    
    # Pre-download Space Check
    try:
        repo_info = api.model_info(repo_id, files_metadata=True)
        file_info = next(f for f in repo_info.siblings if f.rfilename == filename)
        file_size_gb = file_info.size / (1024**3)
        _, _, free = shutil.disk_usage(MODELS_DIR)
        free_gb = free / (1024**3)
        
        if file_size_gb > free_gb:
            return f" Error: Model is {file_size_gb:.2f}GB, but you only have {free_gb:.2f}GB free!"
    except: pass

    try:
        short_name = repo_id.split('/')[-1]
        target_dir = os.path.join(MODELS_DIR, short_name)
        os.makedirs(target_dir, exist_ok=True)
        
        print(f"\n STARTING DOWNLOAD: {filename}\n📂 TO: {target_dir}")
        path = hf_hub_download(repo_id=repo_id, filename=filename, local_dir=target_dir)
        return f" Download Complete!\nCheck 'Manage' tab: {path}"
    except Exception as e:
        return f" Download failed: {str(e)}"

# --- Logic: Tab 2 - Container Management ---
def get_local_model_list():
    """Scans the ~/models directory for .gguf files."""
    models = []
    for root, dirs, files in os.walk(MODELS_DIR):
        for file in files:
            if file.endswith(".gguf"):
                models.append(os.path.relpath(os.path.join(root, file), MODELS_DIR))
    return sorted(models) if models else ["No .gguf models found"]

def get_active_model_path():
    """Fetches currently loaded model from llama-server API."""
    try:
        # Replaces the curl | jq logic
        response = requests.get("http://localhost:8080/props", timeout=2)
        if response.status_code == 200:
            data = response.json()
            return f" Current Model: {data.get('model_path', 'Unknown')}"
        return " Server online but model path unknown."
    except:
        return " Server Offline or Unreachable."

def change_model(new_model_path):
    if not new_model_path or "No .gguf" in new_model_path:
        return " Please select a valid model."
    try:
        container = client.containers.get(CONTAINER_NAME)
        image_name = container.image.tags[0]
        ports = container.attrs['HostConfig'].get('PortBindings')
        
        container_model_path = f"/models/{new_model_path.lstrip('/')}"
        mapping = {MODELS_DIR: {'bind': '/models', 'mode': 'rw'}}

        container.stop(timeout=2)
        container.remove()
        
        new_command = ["--model", container_model_path, "--host", "0.0.0.0", "--port", "8080"]
        client.containers.run(
            image=image_name, command=new_command, name=CONTAINER_NAME,
            detach=True, ports=ports, volumes=mapping, restart_policy={"Name": "always"}
        )
        return f" Swapped! Loading: {container_model_path}"
    except Exception as e:
        return f" Error: {str(e)}"

# --- UI Theme ---
my_theme = gr.themes.Monochrome(
    font=[gr.themes.GoogleFont("Inconsolata"), "Arial", "sans-serif"]
)

with gr.Blocks(title="AI Model Station") as demo:
    gr.Markdown("# AI Model Station")
    
    with gr.Row():
        disk_display = gr.Markdown(check_disk_space())
        refresh_disk_btn = gr.Button(" Refresh Space Info", scale=0)
    
    with gr.Tabs():
        # TAB 1: DOWNLOAD
        with gr.TabItem(" 1. Find & Download"):
            with gr.Row():
                task_radio = gr.Radio(["Chat", "Coding", "Math", "Medical"], label="Task", value="Chat")
                search_btn = gr.Button("Find Models", variant="primary")
            
            repo_dropdown = gr.Dropdown(label="Pick a Repository")
            
            with gr.Accordion("Advanced: Manual Repo Entry", open=False):
                manual_repo = gr.Textbox(label="Repo ID", placeholder="author/repo-name")
                btn_load_manual = gr.Button("Load Files from Manual ID")

            file_dropdown = gr.Dropdown(label="Pick a Version")
            download_btn = gr.Button(" Start Download (Check Terminal)", variant="secondary")
            dl_status = gr.Textbox(label="Status", interactive=False)

        # TAB 2: MANAGE
        with gr.TabItem(" 2. Manage & Swap"):
            active_model_box = gr.Markdown("⚪ Checking active model...")
            
            with gr.Row():
                local_model_dropdown = gr.Dropdown(choices=get_local_model_list(), label="Select Downloaded Model")
                refresh_local_btn = gr.Button(" Refresh List", scale=0)
            
            with gr.Row():
                apply_btn = gr.Button("Apply & Restart Server", variant="primary")
                health_btn = gr.Button("Show Active Model", variant="secondary")
            
            manage_status = gr.Textbox(label="Server Log", interactive=False)

    # --- Events ---
    refresh_disk_btn.click(fn=check_disk_space, outputs=disk_display)
    
    search_btn.click(fn=search_hf_models, inputs=task_radio, outputs=repo_dropdown)
    btn_load_manual.click(fn=get_files_in_repo, inputs=manual_repo, outputs=file_dropdown)
    repo_dropdown.change(fn=get_files_in_repo, inputs=repo_dropdown, outputs=file_dropdown)
    
    download_btn.click(fn=start_download, inputs=[repo_dropdown, file_dropdown], outputs=dl_status)

    refresh_local_btn.click(fn=lambda: gr.update(choices=get_local_model_list()), outputs=local_model_dropdown)
    health_btn.click(fn=get_active_model_path, outputs=active_model_box)
    apply_btn.click(fn=change_model, inputs=local_model_dropdown, outputs=manage_status)

if __name__ == "__main__":
    demo.queue().launch(server_name="0.0.0.0", server_port=7865, theme=my_theme)