# 开源大模型私有化部署与 GPU 推理

## 容量与制品

- 先确认模型和许可、精度、上下文长度、并发和响应目标。稠密模型裸权重字节约为参数量乘每参数位数再除以 8，量化元数据、KV 缓存、推理工作区、并行请求和共存的嵌入模型还需额外显存。核对每卡容量和后端分卡能力，按目标负载实测，不能仅按总显存承诺可运行。
- 确认镜像、权重来源与出网条件。离线环境提前准备兼容的镜像、模型及校验信息。挂载持久卷后再下载权重，给更新和缓存留空间。引导脚本要等待网络、挂载与驱动就绪，下载设置超时、重试和失败退出，重启复用已有数据。

## 启动与验证

- Docker 用 NVIDIA GPU 推理需 NVIDIA Container Toolkit。用 `nvidia-smi` 核实驱动，缺失时先装驱动并安排重启续跑。按[官方指南](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)安装工具包。
- NVIDIA 软件源需验证签名。Debian/Ubuntu 用 <https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list>，RPM 系用 <https://nvidia.github.io/libnvidia-container/stable/rpm/nvidia-container-toolkit.repo>。
- 安装工具包后执行 `nvidia-ctk runtime configure --runtime=docker`，重启 Docker 并验证容器可见 GPU。
- **写入部署脚本前，核实镜像仓库中存在目标架构的完整标签，且版本兼容所选模型。** 以 [Ollama](https://hub.docker.com/r/ollama/ollama/tags) 为例，可用 `ollama/ollama:0.12.0`，不要截短成 `:0.12`、猜测补丁号或在拉取失败时静默改用 `latest`。
- 以 [Ollama 的 NVIDIA 容器](https://docs.ollama.com/docker)为例，可用 `docker run -d --name ollama --restart unless-stopped --gpus all -v /data/ollama:/root/.ollama -p 127.0.0.1:11434:11434 ollama/ollama:0.12.0` 供宿主应用调用。
- 等 `GET /api/tags` 正常，再按选型加载真实权重。例如 `docker exec ollama ollama pull qwen2.5:32b` 对应[量化模型](https://ollama.com/library/qwen2.5:32b)，知识检索还要准备嵌入模型。调用 [POST /api/chat](https://docs.ollama.com/api/chat) 传 `{"model":"qwen2.5:32b","messages":[{"role":"user","content":"你好"}],"stream":false}`，检查 `message.content` 非空，再用 `docker exec ollama ollama ps` 核实模型及 CPU/GPU 分配。
- [本地 API 默认无需鉴权](https://docs.ollama.com/api/authentication)。应用在另一容器时，用同一私有容器网络和服务名如 `http://ollama:11434`，容器里的 localhost 指向自身。避免将推理端口直接映射到公网。
