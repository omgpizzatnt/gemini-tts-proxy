#!/usr/bin/env python3
"""
OpenAI to Gemini TTS Proxy Server

This program provides an HTTP proxy that converts OpenAI TTS API requests 
to equivalent Gemini TTS API requests. Docker optimized version.
"""

import json
import os
import urllib.request
import urllib.error
import logging
import base64
import subprocess
import tempfile
from typing import Dict, Any
from http.server import HTTPServer, BaseHTTPRequestHandler


class TTSConverter:
    """Main converter class for OpenAI to Gemini TTS requests."""
    
    # API endpoints
    GEMINI_TTS_URL_TEMPLATE = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    
    # Model mapping from OpenAI to Gemini
    MODEL_MAPPING = {
        "tts-1": "gemini-2.5-flash-preview-tts",
        "tts-1-hd": "gemini-2.5-pro-preview-tts",
        "gpt-4o-mini-tts": "gemini-2.5-pro-preview-tts"
    }
    
    # Complete voice mapping from OpenAI to Gemini
    VOICE_MAPPING = {
        "alloy": "Charon",
        "ash": "Kore",
        "ballad": "Puck",
        "coral": "Fenrir", 
        "echo": "Aoede",
        "fable": "Zephyr",
        "nova": "Leda",
        "onyx": "Orus",
        "sage": "Callirrhoe",
        "shimmer": "Autonoe"
    }
    
    # All valid Gemini voices for validation
    GEMINI_VOICES = {
        "Zephyr", "Puck", "Charon", "Kore", "Fenrir", "Leda", "Orus", "Aoede",
        "Callirrhoe", "Autonoe", "Enceladus", "Iapetus", "Umbriel", "Algieba",
        "Despina", "Erinome", "Algenib", "Rasalgethi", "Laomedeia", "Achernar",
        "Alnilam", "Schedar", "Gacrux", "Pulcherrima", "Achird", "Zubenelgenubi",
        "Vindemiatrix", "Sadachbia", "Sadaltager", "Sulafat"
    }
    
    # All valid Gemini models for validation
    GEMINI_MODELS = {
        "gemini-2.5-flash-preview-tts",
        "gemini-2.5-pro-preview-tts"
    }
    
    def __init__(self):
        """Initialize the converter."""
        self.logger = logging.getLogger(__name__)
    
    def convert_openai_to_gemini(self, openai_request: Dict[str, Any], model: str = "gemini-2.5-flash-preview-tts") -> Dict[str, Any]:
        """Convert OpenAI TTS request format to Gemini TTS request format."""
        if not isinstance(openai_request, dict):
            raise ValueError("Request must be a dictionary")
        
        # Extract required fields from OpenAI request
        input_text = openai_request.get("input")
        if not input_text:
            raise ValueError("Missing required 'input' field")
            
        voice = openai_request.get("voice", "alloy")
        
        # Handle voice mapping with passthrough support
        if voice in self.VOICE_MAPPING:
            gemini_voice = self.VOICE_MAPPING[voice]
        elif voice in self.GEMINI_VOICES:
            gemini_voice = voice
        else:
            self.logger.warning(f"Unknown voice '{voice}', attempting passthrough")
            if voice and isinstance(voice, str):
                gemini_voice = voice
            else:
                self.logger.warning(f"Invalid voice '{voice}', defaulting to 'alloy'")
                gemini_voice = self.VOICE_MAPPING["alloy"]
        
        # Build Gemini request with correct format
        gemini_request = {
            "contents": [{
                "parts": [{"text": input_text}]
            }],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {
                            "voiceName": gemini_voice
                        }
                    }
                }
            }
        }
        
        return gemini_request
    
    def make_gemini_request(self, gemini_request: Dict[str, Any], api_key: str, response_format: str = "mp3", model: str = "gemini-2.5-flash-preview-tts") -> bytes:
        """Make the actual request to Gemini TTS API and convert PCM to requested format."""
        headers = {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json"
        }
        
        gemini_url = self.GEMINI_TTS_URL_TEMPLATE.format(model=model)
        
        # Convert request data to JSON bytes
        request_data = json.dumps(gemini_request).encode('utf-8')
        
        # Create urllib request
        request = urllib.request.Request(
            gemini_url,
            data=request_data,
            headers=headers,
            method='POST'
        )
        
        try:
            with urllib.request.urlopen(request) as response:
                if response.status != 200:
                    error_msg = f"HTTP {response.status}: {response.reason}"
                    if hasattr(response, 'read'):
                        error_body = response.read().decode('utf-8', errors='ignore')
                        error_msg += f" - {error_body}"
                    raise RuntimeError(error_msg)
                
                response_data = response.read()
                
        except urllib.error.HTTPError as e:
            error_msg = f"HTTP {e.code}: {e.reason}"
            try:
                error_body = e.read().decode('utf-8', errors='ignore')
                error_msg += f" - {error_body}"
            except:
                pass
            raise RuntimeError(error_msg)
        except urllib.error.URLError as e:
            raise RuntimeError(f"URL Error: {e.reason}")
        
        # Parse JSON response
        response_json = json.loads(response_data.decode('utf-8'))
        
        # Extract PCM audio from response
        for candidate in response_json.get("candidates", []):
            for part in candidate.get("content", {}).get("parts", []):
                if "inlineData" in part and part["inlineData"].get("mimeType", "").startswith("audio/"):
                    audio_data = base64.b64decode(part["inlineData"]["data"])
                    
                    # Gemini returns PCM format: 16-bit little-endian, 24kHz, mono
                    try:
                        return self._convert_audio_with_sox(audio_data, response_format)
                    except Exception as e:
                        self.logger.warning(f"Audio conversion failed: {e}, returning raw PCM")
                        return audio_data
                    
        raise ValueError("No audio data found in Gemini response")
    
    def _convert_audio_with_sox(self, audio_data: bytes, response_format: str) -> bytes:
        """Convert audio using sox and lame instead of pydub."""
        target_format = response_format.lower()
        if target_format not in {"mp3", "wav", "opus", "flac"}:
            self.logger.warning(f"Unsupported format '{response_format}', defaulting to mp3")
            target_format = "mp3"
        
        with tempfile.NamedTemporaryFile(suffix='.pcm', delete=False) as input_file:
            input_file.write(audio_data)
            input_file.flush()
            input_path = input_file.name
        
        try:
            with tempfile.NamedTemporaryFile(suffix=f'.{target_format}', delete=False) as output_file:
                output_path = output_file.name
            
            if target_format == "mp3":
                # Use sox to convert PCM to WAV, then lame to convert to MP3
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as wav_file:
                    wav_path = wav_file.name
                
                try:
                    # Convert PCM to WAV using sox
                    sox_cmd = [
                        'sox', '-t', 'raw', '-r', '24000', '-e', 'signed-integer', 
                        '-b', '16', '-c', '1', '-L', input_path, wav_path
                    ]
                    subprocess.run(sox_cmd, check=True, capture_output=True)
                    
                    # Convert WAV to MP3 using lame
                    lame_cmd = ['lame', '-b', '128', wav_path, output_path]
                    subprocess.run(lame_cmd, check=True, capture_output=True)
                finally:
                    # Clean up WAV file
                    if os.path.exists(wav_path):
                        os.unlink(wav_path)
            else:
                # Use sox for other formats
                sox_cmd = [
                    'sox', '-t', 'raw', '-r', '24000', '-e', 'signed-integer', 
                    '-b', '16', '-c', '1', '-L', input_path, output_path
                ]
                subprocess.run(sox_cmd, check=True, capture_output=True)
            
            # Read the converted audio
            with open(output_path, 'rb') as f:
                converted_data = f.read()
            
            return converted_data
            
        finally:
            # Clean up temporary files
            if os.path.exists(input_path):
                os.unlink(input_path)
            if os.path.exists(output_path):
                os.unlink(output_path)


class TTSProxyHandler(BaseHTTPRequestHandler):
    """HTTP handler for proxy mode."""
    
    def __init__(self, converter: TTSConverter, *args, **kwargs):
        self.converter = converter
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests."""
        # Open WebUI compatible endpoint
        if self.path == "/v1/audio/models":
            try:
                # Return list of available models
                models_response = {
                    "models": [
                        {"id": model_name}
                        for model_name in sorted(self.converter.GEMINI_MODELS)
                    ]
                }
                
                response_json = json.dumps(models_response)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(response_json)))
                self.end_headers()
                self.wfile.write(response_json.encode('utf-8'))
                
            except Exception as e:
                self.send_error(500, str(e))
         
        # Open WebUI compatible endpoint       
        elif self.path == "/v1/audio/voices":
            try:
                # Return list of available voices - all Gemini voices
                voices_response = {
                    "voices": [
                        {"id": voice_name, "name": voice_name} 
                        for voice_name in sorted(self.converter.GEMINI_VOICES)
                    ]
                }
                
                response_json = json.dumps(voices_response)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(response_json)))
                self.end_headers()
                self.wfile.write(response_json.encode('utf-8'))
                
            except Exception as e:
                self.send_error(500, str(e))
                
        elif self.path == "/health" or self.path == "/":
            # Health check endpoint
            try:
                health_response = {"status": "ok", "service": "gemini-tts-proxy"}
                response_json = json.dumps(health_response)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(response_json)))
                self.end_headers()
                self.wfile.write(response_json.encode('utf-8'))
            except Exception as e:
                self.send_error(500, str(e))
                
        else:
            self.send_error(404, "Endpoint not found")

    def do_POST(self):
        """Handle POST requests to OpenAI TTS endpoint."""
        if self.path == "/v1/audio/speech":
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                post_data = self.rfile.read(content_length)
                openai_request = json.loads(post_data.decode('utf-8'))
                
                # Extract API key from Authorization header
                auth_header = self.headers.get('Authorization', '')
                if not auth_header.startswith('Bearer '):
                    self.send_error(401, "Missing or invalid Authorization header")
                    return
                
                api_key = auth_header[7:]  # Remove "Bearer " prefix
                
                # Handle response_format parameter (default to mp3 like OpenAI)
                response_format = openai_request.get('response_format', 'mp3')
                
                # Handle model parameter with mapping
                openai_model = openai_request.get('model', 'tts-1')
                gemini_model = self.converter.MODEL_MAPPING.get(openai_model, 'gemini-2.5-flash-preview-tts')
                
                # Convert and make request
                gemini_request = self.converter.convert_openai_to_gemini(openai_request, gemini_model)
                audio_data = self.converter.make_gemini_request(gemini_request, api_key, response_format, gemini_model)
                
                # Return audio response
                self.send_response(200)
                self.send_header('Content-Type', f'audio/{response_format}')
                self.send_header('Content-Length', str(len(audio_data)))
                self.end_headers()
                self.wfile.write(audio_data)
                
            except Exception as e:
                logging.getLogger(__name__).error(f"Error processing request: {e}")
                self.send_error(500, str(e))
        else:
            self.send_error(404, "Endpoint not found")
    
    def log_message(self, format, *args):
        """Override to use our logger."""
        logging.getLogger(__name__).info(format % args)


def create_handler_with_converter(converter):
    """Factory function to create handler with converter instance."""
    def handler(*args, **kwargs):
        return TTSProxyHandler(converter, *args, **kwargs)
    return handler


def main():
    """Main entry point for proxy server."""
    # Setup logging
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    host = '0.0.0.0'
    port = 8080
    
    converter = TTSConverter()
    handler = create_handler_with_converter(converter)
    server = HTTPServer((host, port), handler)
    
    logger = logging.getLogger(__name__)
    logger.info(f"Starting Gemini TTS Proxy server on http://{host}:{port}")
    logger.info(f"OpenAI TTS endpoint: http://{host}:{port}/v1/audio/speech")
    logger.info(f"Health check: http://{host}:{port}/health")
    logger.info("Press Ctrl+C to stop")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()
