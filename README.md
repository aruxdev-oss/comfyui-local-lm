comfyui-local-lm is a zero-dependency, single-file ComfyUI node that connects to local llama.cpp servers for text, multi-image, video, and audio workflows, with automatic reasoning/think block removal. Open-source (MIT), private, and free.


# ComfyUI Local LM Unified Multimodal Extension

A lightweight, zero-dependency, single-file custom node for ComfyUI that integrates seamlessly with a local `llama.cpp` server (such as an Apple Silicon Mac or PC instance). This node natively handles Text-to-Text generation, Single/Multi-Image Analysis, Video Batch processing, and Audio interrogation—all while cleanly stripping out reasoning/thinking tracks into a separate output.

## 🚀 Key Features

* **Zero Dependencies:** Pure Python (`urllib`). No `requests`, no external packages, and no JavaScript required. Drop it in and run.
* **Unified Multimodal Pipeline:** Natively processes text instructions, multiple images, sequential video frame batches, and 16-bit PCM audio waveforms.
* **Dynamic Mode Engine:** Features 4 built-in modes that automatically switch the model's behavior and context optimization:
  1. **`txt 2 prompt`**: Acts as an expert prompt engineer. Swaps simple concepts into an optimized, raw stable diffusion or Flux image generation prompt with zero conversational filler.
  2. **`media 2 prompt`**: Translates a connected image, video sequence, or audio file into a descriptive styling prompt. 
  3. **`media blending`**: *Automatically triggered in media mode if multiple images or a video batch are connected.* Seamlessly blends characters, environments, and themes into one unified prompt generation string.
  4. **`ask anything`**: Converts the node into a helpful AI assistant/agent for standard question-answering or scripting.
  5. **`custom`**: Bypasses hardcoded instructions to let you inject or map your own custom system prompt inputs.
* **Clean Reasoning Extraction:** Automatically parses `<think>` blocks out of models like DeepSeek-R1 or custom reasoning channels, routing the clean final output to one pin and the raw logic stream to another.

---

## 📂 Installation

1. Navigate to your ComfyUI custom nodes directory:

   ```bash
   cd ComfyUI/custom_nodes/
   ```

2. Clone this repository:

   ```bash
   git clone https://github.com/aruxdev-oss/comfyui-local-lm.git
   ```

3. Restart ComfyUI.

---

## 📂 Manual Installation (Alternative)

If you do not have Git installed, you can install it manually:

1. Navigate to your ComfyUI custom nodes directory:

   ```bash
   cd ComfyUI/custom_nodes/
   ```

2. Create a folder named `comfyui-local-lm`.

3. Download and save the project files inside that folder.

Your final layout should look like this:

```text
custom_nodes/
└── comfyui-local-lm/
    ├── pyproject.toml
    └── __init__.py
```

4. Restart ComfyUI.

---

🔧 Node Layout & Configurations
Inputs
  api_url: The endpoint path to your local server (Default: http://192.168.0.231:8080/v1/chat/completions).

  api_key: Passcode parameter if your instance runs with --api-key enabled (Defaults gracefully if unneeded).

  mode: Dropdown selector (txt 2 prompt, media 2 prompt, ask anything, custom).

  user_prompt: Input text box. Acts as your core concept entry, direct question, or media modifier.

  system_prompt: Live text field used exclusively when the dropdown is set to custom. Can be converted to an input pin for dynamic template strings.

  image_1 to image_4 (Optional): Connect single images or multi-frame video batch tensors directly.

  audio (Optional): Connect native ComfyUI audio nodes for direct transcription or media interrogation.

Outputs
final_response: The clean response output string, completely stripped of any conversational filler or reasoning tags—ready to plug straight into Text Encoders.

thinking_process: The standalone reasoning track string extracted directly from the generation process.

💡 Recommended Workflows
1. Pure Text-to-Prompt Generation
  Leave all optional image and audio connectors disconnected.

  Set mode to txt 2 prompt.

  Type a basic concept into user_prompt (e.g., A cute dog walking in the city).

  Connect final_response directly into a text clip encoder node.

2. Multi-Image Frame Blending
  Connect a character portrait into image_1 and an environment render into image_2.

  Set mode to media 2 prompt.

  Leave the user prompt text block at default or add stylistic guidelines (e.g., make it an anime aesthetic).

  The engine automatically switches instructions to blend the context seamlessly into a singular prompt representation.

3. Native Video Processing
  Connect any video frame loader (like Video Helper Suite) directly into the image_1 connector.

  Tip: Set your frame load cap to 12 or 24 frames inside the loader node to optimize the model's processing context window over the local network.
  
Disclaimer: This node is completely free and open-source under the MIT License (feel free to modify and share); it performs zero data collection and requires a locally running language model server such as llama.cpp to function.
