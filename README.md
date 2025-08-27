# Gemini TTS Proxy

[English Documentation](README_EN.md) | 中文文档

一个高度优化的 HTTP 代理服务器，将 OpenAI TTS API 请求转换为等效的 Gemini TTS API 请求。

## 🚀 优化特性

- **超小镜像**: 使用 `sox` + `lame` 替代 `ffmpeg`，显著减小镜像大小
- **多阶段构建**: 优化的 Docker 构建过程，最小化最终镜像
- **无 pydub 依赖**: 移除 Python 音频库依赖，减少体积
- **Alpine 基础**: 使用 Alpine Linux 获得最小化的基础镜像
- **音频格式支持**: 支持 MP3、WAV、OPUS、FLAC 格式输出

## 安装说明

1. **确保已安装 Docker**
   ```bash
   # 检查 Docker 版本
   docker --version
   ```

2. **获取项目文件**
   ```bash
   # 克隆项目到本地
   git clone https://github.com/your-username/gemini-tts-proxy.git
   ```

3. **构建服务**

   ```bash
   cd gemini-tts-proxy
   docker build --compress --no-cache -t gemini-tts-proxy:latest .
   ```

2. **运行容器**
   ```bash
   # 基本运行
   docker run -d -p 10386:8080 --name gemini-tts-proxy gemini-tts-proxy:latest
   
   # 带日志级别配置
   docker run -d -p 10386:8080 -e LOG_LEVEL=DEBUG --name gemini-tts-proxy gemini-tts-proxy
   
   # 查看日志
   docker logs -f gemini-tts-proxy
   
   # 停止容器
   docker stop gemini-tts-proxy
   docker rm gemini-tts-proxy
   ```

## 使用方法

### 服务端点

根据当前配置，服务运行在：
- **服务地址**: `http://localhost:10386`
- **TTS 端点**: `http://localhost:10386/v1/audio/speech`
- **健康检查**: `http://localhost:10386/health`

## 验证安装

### 1. 健康检查
```bash
curl http://localhost:10386/health
# 应该返回: {"status": "ok", "service": "gemini-tts-proxy"}
```

### 2. 查看可用模型
```bash
curl http://localhost:10386/v1/audio/models
```

### 3. 查看可用语音
```bash
curl http://localhost:10386/v1/audio/voices
```
