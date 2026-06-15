import io
import re
import json
import base64
import urllib.request
import urllib.error
import torch
from PIL import Image

class LlamaCppVisionMultiImage:
    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "api_url": ("STRING", {"default": "http://192.168.0.231:8080/v1/chat/completions"}),
                "api_key": ("STRING", {"default": "your api key"}),
                "mode": (["txt 2 prompt", "media 2 prompt", "ask anything", "custom"], {"default": "txt 2 prompt"}),
                "user_prompt": ("STRING", {"multiline": True, "default": "Describe the input media / answer the question OR enter your text-to-image concept here."}),
                "system_prompt": ("STRING", {"multiline": True, "default": ""}),
            },
            "optional": {
                "image_1": ("IMAGE",),
                "image_2": ("IMAGE",),
                "image_3": ("IMAGE",),
                "image_4": ("IMAGE",),
                "audio": ("AUDIO",),
            }
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("final_response", "thinking_process")
    FUNCTION = "send_request"
    CATEGORY = "LocalLM"

    def process_image_tensor(self, image_tensor, content_list):
        """Processes an image tensor. If it's a batch/video sequence, loops through all frames."""
        if len(image_tensor.shape) == 4:
            num_frames = image_tensor.shape[0]
            for i in range(num_frames):
                frame = image_tensor[i]
                b64_str = self.single_frame_to_base64(frame)
                content_list.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{b64_str}"}
                })
        else:
            b64_str = self.single_frame_to_base64(image_tensor)
            content_list.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{b64_str}"}
            })

    def single_frame_to_base64(self, single_tensor):
        """Converts a single [H, W, C] frame tensor to base64 JPEG."""
        img_np = (single_tensor.cpu().numpy() * 255.0).clip(0, 255).astype("uint8")
        pil_img = Image.fromarray(img_np)
        buffer = io.BytesIO()
        pil_img.save(buffer, format="JPEG", quality=85)
        buffer.seek(0)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def audio_to_base64(self, audio_dict):
        """Converts standard ComfyUI audio dictionary waveform data to base64 format."""
        try:
            waveform = audio_dict.get("waveform")
            if waveform is None:
                return None

            if waveform.shape[0] > 1:
                waveform = torch.mean(waveform, dim=0, keepdim=True)

            wav_buf = io.BytesIO()
            samples = (waveform.cpu().numpy().flatten() * 32767.0).clip(-32768, 32767).astype("int16")

            num_samples = len(samples)
            sample_rate = audio_dict.get("sample_rate", 16000)
            byte_rate = sample_rate * 2

            wav_buf.write(b'RIFF')
            wav_buf.write((36 + num_samples * 2).to_bytes(4, 'little'))
            wav_buf.write(b'WAVEfmt ')
            wav_buf.write((16).to_bytes(4, 'little'))
            wav_buf.write((1).to_bytes(2, 'little'))
            wav_buf.write((1).to_bytes(2, 'little'))
            wav_buf.write(sample_rate.to_bytes(4, 'little'))
            wav_buf.write(byte_rate.to_bytes(4, 'little'))
            wav_buf.write((2).to_bytes(2, 'little'))
            wav_buf.write((16).to_bytes(2, 'little'))
            wav_buf.write(b'data')
            wav_buf.write((num_samples * 2).to_bytes(4, 'little'))
            wav_buf.write(samples.tobytes())

            wav_buf.seek(0)
            return base64.b64encode(wav_buf.getvalue()).decode("utf-8")
        except:
            return None

    def send_request(self, api_url, api_key, mode, user_prompt, system_prompt,
                     image_1=None, image_2=None, image_3=None, image_4=None, audio=None):

        target_url = api_url.strip()
        clean_key = api_key.strip().replace('"', '').replace("'", "") if api_key else ""

        # 1. Count how many media inputs are active to determine instructions dynamically
        active_images = [img for img in [image_1, image_2, image_3, image_4] if img is not None]

        total_frames = 0
        for img in active_images:
            if len(img.shape) == 4:
                total_frames += img.shape[0]
            else:
                total_frames += 1

        # 2. Select or dynamically adapt the Hardcoded Prompt Instruction based on Mode & Media Count
        active_system_prompt = ""

        if mode == "txt 2 prompt":
            active_system_prompt = (
                "You are an expert prompt engineer. The user will give you a simple concept. "
                "You must immediately generate ONE highly detailed, descriptive, and optimized text-to-image prompt "
                "for a generative image model. Do not include any conversational filler, introductory text, "
                "markdown bolding for titles, or explanatory bullet points. Output ONLY the raw text prompt string."
            )
        elif mode == "media 2 prompt":
            if total_frames > 1:
                # DYNAMIC MULTI-IMAGE / VIDEO BLENDER INSTRUCTION
                active_system_prompt = (
                    "You are an advanced creative vision and media blending engine. Analyze all the provided images, "
                    "video frames, or media inputs. Your task is to intelligently combine, merge, and blend their key visual elements "
                    "(such as the subject from one, the artistic style/texture from another, the lighting, and the atmosphere) "
                    "into ONE single, cohesive, highly detailed text-to-image generation prompt. "
                    "Do not list out descriptions for each image separately. Do not include conversational text or introductions. "
                    "Start immediately with the blended visual description. Output ONLY the raw text prompt string."
                )
            else:
                # SINGLE IMAGE INSTRUCTION
                active_system_prompt = (
                    "You are an advanced vision and media analysis engine. Analyze the provided media and translate it "
                    "into a descriptive text-to-image prompt that captures its exact style, composition, lighting, "
                    "subject matter, and mood. Do not say 'This image shows...' or 'In this video...'. Start immediately "
                    "with the visual description. Output ONLY the raw text prompt string without any conversational text."
                )
        elif mode == "ask anything":
            active_system_prompt = (
                "You are a helpful local AI assistant. Answer the user's question, execute their code, "
                "or fulfill their instructions accurately and directly based on any provided media or text inputs."
            )
        elif mode == "custom":
            active_system_prompt = system_prompt.strip()

        # 3. Append text/media elements to payload
        cleaned_user_prompt = user_prompt.strip()

        # Smart fallback if the user left the box completely blank
        if not cleaned_user_prompt:
            if mode == "txt 2 prompt":
                cleaned_user_prompt = "A beautiful, highly detailed fantasy landscape."
            else:
                cleaned_user_prompt = "Describe the provided media in detail."

        content_list = []
        content_list.append({"type": "text", "text": cleaned_user_prompt}) # <-- Updated to use our safe variable

        for img_tensor in active_images:
            self.process_image_tensor(img_tensor, content_list)

        if audio is not None:
            audio_b64 = self.audio_to_base64(audio)
            if audio_b64:
                content_list.append({
                    "type": "input_audio",
                    "input_audio": {"data": audio_b64, "format": "wav"}
                })

        messages = []
        if active_system_prompt:
            messages.append({"role": "system", "content": active_system_prompt})

        messages.append({"role": "user", "content": content_list})

        payload = {
            "model": "local-model",
            "messages": messages,
            "stream": False
        }

        # 4. Request dispatch
        req = urllib.request.Request(
            target_url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST"
        )
        req.add_header("Content-Type", "application/json")
        if clean_key:
            req.add_header("Authorization", f"Bearer {clean_key}")

        try:
            with urllib.request.urlopen(req) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                assistant_response = res_data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            try: err_body = e.read().decode("utf-8")
            except: err_body = e.reason
            return (f"Server Error ({e.code}): {err_body}", f"Server Error ({e.code})")
        except Exception as e:
            return (f"Connection Error: {str(e)}", f"Connection Error")

        # 5. Filter reasoning tags out of the response stream
        think_pattern = r"<think>(.*?)(?:</think>|$)|<\|channel\|>thought\n(.*?)(?:<\|channel\|>|$)"
        think_matches = re.findall(think_pattern, assistant_response, re.DOTALL)

        extracted_thoughts = []
        for m in think_matches:
            extracted_thoughts.extend([item.strip() for item in m if item.strip()])

        thinking_process = "\n".join(extracted_thoughts).strip()
        final_response = re.sub(r"<think>.*?(?:</think>|$)|<\|channel\|>thought\n.*?(?:<\|channel\|>|$)", "", assistant_response, flags=re.DOTALL).strip()

        if not thinking_process:
            thinking_process = "No reasoning blocks detected."

        return (final_response, thinking_process)

# --- Registration ---
NODE_CLASS_MAPPINGS = {"LlamaCppVisionMultiImage": LlamaCppVisionMultiImage}
NODE_DISPLAY_NAME_MAPPINGS = {"LlamaCppVisionMultiImage": "Local LM Unified Multimodal (Clean Think)"}
