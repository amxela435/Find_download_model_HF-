# AI Model Station

AI Model Station is a Gradio-based interface for discovering, downloading, and managing **GGUF models** from Hugging Face, with seamless integration into a local **llama-server Docker container**.  

It provides:
-  Easy search and download of Hugging Face GGUF models  
-  Disk space monitoring before downloads  
-  Management and swapping of models inside a running container  
-  A clean, minimal Gradio UI  

---

##  Features

- **Disk Space Check**: Displays available free space in `~/models` before downloads.  
- **Model Discovery**: Search Hugging Face for GGUF models by task (Chat, Coding, Math, Medical).  
- **File Metadata**: Shows file sizes before downloading.  
- **Download Manager**: Downloads selected GGUF files with progress logs in the terminal.  
- **Local Model List**: Scans `~/models` for available GGUF models.  
- **Active Model Check**: Queries the running llama-server for the currently loaded model.  
- **Model Swapping**: Stops and restarts the container with a new model.  
- **Gradio UI**: Simple two-tab interface for download and management.  

---

##  Requirements

- Python 3.9+  
- [Gradio](https://www.gradio.app/)  
- [Hugging Face Hub](https://huggingface.co/docs/huggingface_hub)  
- [Docker SDK for Python](https://docker-py.readthedocs.io/en/stable/)  
- [Requests](https://docs.python-requests.org/)  

Install dependencies:

```bash
pip install gradio huggingface_hub docker requests

##  Usage

### Tab 1:  Find & Download
- Select a task type (Chat, Coding, Math, Medical).  
- Search Hugging Face for GGUF models.  
- Pick a repository and file version.  
- Start download (progress shown in terminal).  


---

### Tab 2:  Manage & Swap
- View the currently active model in the container.  
- Refresh and select from locally downloaded models.  
- Apply & restart the server with the new model.  

