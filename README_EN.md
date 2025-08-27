# Gemini TTS Proxy

[中文文档](README.md) | English Documentation

A highly optimized HTTP proxy server that converts OpenAI TTS API requests to equivalent Gemini TTS API requests.

## 🚀 Optimization Features

- **Ultra-Small Image**: Uses `sox` + `lame` instead of `ffmpeg`, significantly reducing image size
- **Multi-Stage Build**: Optimized Docker build process, minimizing final image
- **No pydub Dependency**: Removes Python audio library dependencies, reducing size
- **Alpine Base**: Uses Alpine Linux for minimal base image
- **Audio Format Support**: Supports MP3, WAV, OPUS, FLAC format output

## Installation Guide

1. **Ensure Docker is installed**
   ```bash
   # Check Docker version
   docker --version
   ```

2. **Get project files**
   ```bash
   # Clone project locally
   git clone https://github.com/your-username/gemini-tts-proxy.git
   ```

3. **Build service**

   ```bash
   cd gemini-tts-proxy
   docker build --compress --no-cache -t gemini-tts-proxy:latest .
   ```

2. **Run container**
   ```bash
   # Basic run
   docker run -d -p 10386:8080 --name gemini-tts-proxy gemini-tts-proxy:latest
   
   # With log level configuration
   docker run -d -p 10386:8080 -e LOG_LEVEL=DEBUG --name gemini-tts-proxy gemini-tts-proxy
   
   # View logs
   docker logs -f gemini-tts-proxy
   
   # Stop container
   docker stop gemini-tts-proxy
   docker rm gemini-tts-proxy
   ```

## Usage

### Service Endpoints

According to current configuration, the service runs on:
- **Service Address**: `http://localhost:10386`
- **TTS Endpoint**: `http://localhost:10386/v1/audio/speech`
- **Health Check**: `http://localhost:10386/health`

## Verify Installation

### 1. Health Check
```bash
curl http://localhost:10386/health
# Should return: {"status": "ok", "service": "gemini-tts-proxy"}
```

### 2. View Available Models
```bash
curl http://localhost:10386/v1/audio/models
```

### 3. View Available Voices
```bash
curl http://localhost:10386/v1/audio/voices
```
