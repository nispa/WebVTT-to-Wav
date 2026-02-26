import re
import webvtt
import torch
import argparse
from pydub import AudioSegment
import os
import io
import numpy as np

# VibeVoice imports
from vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference
from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor

def text_to_speech(processor, model, text, speaker_wav):
    """
    Convert text to speech using VibeVoice model.
    """
    # Construct script for single speaker
    # VibeVoice expects "Speaker N: Text" format to identify speakers.
    # We assign "Speaker 1" to the provided speaker_wav.
    script = f"Speaker 1: {text}"

    # Process inputs
    # voice_samples expects a list of voice samples for each speaker in the script.
    # We pass [speaker_wav] corresponding to "Speaker 1".
    inputs = processor(
        text=script,
        voice_samples=[speaker_wav],
        return_tensors="pt",
        return_attention_mask=True,
    )

    # Move inputs to the correct device
    device = model.device
    for k, v in inputs.items():
        if torch.is_tensor(v):
            inputs[k] = v.to(device)

    # Generate audio
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=None, # Auto-determined
            cfg_scale=1.3,
            tokenizer=processor.tokenizer,
            generation_config={'do_sample': False},
            is_prefill=True, # Enable voice cloning
        )

    # Get audio data
    # outputs.speech_outputs[0] is the audio data (tensor or numpy array)
    if outputs.speech_outputs and outputs.speech_outputs[0] is not None:
        audio_data = outputs.speech_outputs[0]

        if hasattr(audio_data, 'cpu'):
            audio_data = audio_data.cpu().numpy()

        # Ensure it's 1D array
        if audio_data.ndim > 1:
            audio_data = audio_data.flatten()

        # Convert to 16-bit PCM for pydub
        # The model output is float32 in range [-1, 1]. Convert to int16.
        audio_data_int16 = (audio_data * 32767).astype(np.int16)

        # Create AudioSegment
        # VibeVoice default sample rate is 24000 Hz
        return AudioSegment(
            audio_data_int16.tobytes(),
            frame_rate=24000,
            sample_width=2, # 16-bit = 2 bytes
            channels=1
        )
    else:
        # Return silent segment if generation failed
        return AudioSegment.silent(duration=0)

def silence(duration):
    return AudioSegment.silent(duration=duration)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Converti un file WebVTT in un file WAV.')
    parser.add_argument('vtt_file', type=str, help='Il file VTT da convertire.')
    parser.add_argument('speaker_wav', type=str, help='Il file WAV dello speaker.')
    parser.add_argument('lang', type=str, help='Lingua da usare per la voce. Es. en per inglese, it per italiano, ecc...')
    args = parser.parse_args()

    captions = webvtt.read(args.vtt_file)
    final_audio = AudioSegment.empty()

    # Determine device
    device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Using device: {device}")

    # Model configuration
    model_path = "vibevoice/VibeVoice-1.5B"
    print(f"Loading VibeVoice model from {model_path}...")

    # Initialize processor
    try:
        processor = VibeVoiceProcessor.from_pretrained(model_path)
    except Exception as e:
        print(f"Error loading processor: {e}")
        raise e

    # Determine dtype and attention implementation
    if device == "mps":
        load_dtype = torch.float32
        attn_impl_primary = "sdpa"
    elif device == "cuda":
        load_dtype = torch.bfloat16
        attn_impl_primary = "flash_attention_2"
    else:
        load_dtype = torch.float32
        attn_impl_primary = "sdpa"

    # Initialize model
    try:
        model = VibeVoiceForConditionalGenerationInference.from_pretrained(
            model_path,
            torch_dtype=load_dtype,
            attn_implementation=attn_impl_primary,
            device_map=device if device != "mps" else None,
        )
        if device == "mps":
            model.to("mps")
    except Exception as e:
        print(f"Error loading model with {attn_impl_primary}: {e}")
        # Fallback to SDPA if flash_attention_2 fails
        if attn_impl_primary == 'flash_attention_2':
            print("Falling back to SDPA...")
            model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                model_path,
                torch_dtype=load_dtype,
                attn_implementation='sdpa',
                device_map=device
            )
        else:
            raise e

    model.eval()

    total_duration = 0

    for i in range(len(captions)):
        text = captions[i].text.replace('\n', ' ')
        sentences = re.split(r'(?<=[.!?]) +', text)
        for sentence in sentences:
            if not sentence.strip():
                continue

            # Use provided language argument if needed, but VibeVoice infers language.
            # We preserve the argument but don't pass it explicitly as VibeVoice API doesn't take 'lang' directly in generate().
            # It relies on the text content and model capabilities.

            print(f"Processing: {sentence}")
            speech = text_to_speech(processor, model, sentence, args.speaker_wav)
            speech_duration = len(speech)
            silence_duration = (captions[i].start_in_seconds * 1000) - total_duration

            if silence_duration > 0:
                final_audio += silence(silence_duration)
                total_duration += silence_duration

            final_audio += speech
            total_duration += speech_duration

    output_filename = os.path.splitext(os.path.basename(args.vtt_file))[0] + os.path.splitext(os.path.basename(args.speaker_wav))[0] + "_" + args.lang + '.wav'
    final_audio.export(output_filename, format='wav')
    print(f"Saved to {output_filename}")
