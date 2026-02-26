# from WebVTT subtitles to WAV Converter by nispa

This project contains a Python script that converts VTT (WebVTT) subtitles files into WAV audio files using the VibeVoice speech synthesis model.

This script uses the **VibeVoice-1.5B** model, which offers high-quality voice cloning and long-form speech generation.

## Requirements

- Python 3.9 or higher (Recommended for VibeVoice)
- Python Libraries: `webvtt-py`, `torch`, `argparse`, `pydub`, `vibevoice` (installed via git)

## Features

- **VibeVoice Integration**: Uses the advanced VibeVoice-1.5B model for superior voice cloning and prosody.
- **Voice Cloning**: Precise voice cloning from a reference WAV file.
- **Hardware Acceleration**: Automatically detects and uses CUDA (NVIDIA GPUs) or MPS (Mac Silicon) if available.

## Usage

After cloning the project...

### Automatically on Windows
Run the script `run.bat yourfile.vtt speaker.wav en`, replacing "yourfile.vtt" with the path of your VTT file and `speaker.wav` with the path of the wav file of the speaker's voice to clone and the language to use (`en` for english, `it` for italian, etc).
Note: The `en` (language) argument is kept for compatibility but VibeVoice automatically infers the language from the text and model capabilities.

### Manual

1. From within the directory, activate the venv environment using `python -m venv venv`
2. Create the virtual environment, for example, on windows it's `.\venv\Scripts\activate`
3. Install the necessary dependencies with `pip install -r requirements.txt`.
   *Note: This will install VibeVoice directly from GitHub.*
4. Run the script with `python main.py yourfile.vtt speaker.wav en`, replacing "yourfile.vtt" with the path of your VTT file and `speaker.wav` with the path of the wav file of the speaker's voice to clone and the language to use (`en` for english, `it` for italian, etc).

For windows users there is a Run.bat script that simplifies the execution of the script.

## License

This project is distributed under the MIT license.
