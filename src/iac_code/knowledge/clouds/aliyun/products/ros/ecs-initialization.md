# ROS 中的 ECS 初始化与服务验证

## RunCommand 等待长任务

需要根据任务结果决定资源是否成功时，保留 `Sync: true`。对 systemd 的 `Type=oneshot` 服务，普通 `systemctl start` 会等主进程结束，后置轮询无法及时输出进度或限制等待时间。

1. 启动前记录等待起点，检查本轮状态。服务已在启动或运行时接续观察，避免重复提交。需要启动时用 `systemctl start --no-block` 或等价方式，提交失败立即报错，入队成功只表示请求已接受。
2. 定期检查服务状态和本轮完成标记，按已用时间输出进度。处理排队中、执行失败和成功退出，排除旧标记，确认本轮成功后才执行后续步骤。
3. 内层等待上限应小于外层 `Timeout`，给准备和收尾留出时间。超限时以非零状态退出，说明后台任务是否继续运行及如何查看状态。停止等待与终止服务是两个操作。

参考 [systemctl 启动选项](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html#--no-block) 和 [oneshot 启动语义](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html#Type=)。

## Web 服务初始化与健康检查

多发行版镜像安装 Nginx 后，首页和健康检查文件都要写到实际接收请求的站点。Ubuntu 和 RPM 系软件包的默认目录可能不同。用 [`nginx -T`](https://nginx.org/en/docs/switches.html) 核对监听端口、默认站点、匹配的 `location` 和 `root`。

全新实例只需提供静态文件时，优先复用生效的默认站点。若显式配置统一根目录，检查主配置和所有包含文件，避免在同一监听地址和端口重复声明默认站点或同名站点。[默认站点由监听地址和端口决定](https://nginx.org/en/docs/http/request_processing.html)，单写 `server_name _` 不能保证接收探测请求。不要覆盖已有业务站点。

同步命令先用 `nginx -t` 检查配置，再启动或重载服务。按负载均衡的后端协议、端口、路径和 Host 在实例内发起请求，分别验证首页内容和健康检查的预期状态码及响应。仅进程存活或打开欢迎页不能证明服务就绪。重试应有上限，验证失败以非零状态退出，让 `Sync: true` 的初始化任务报错。
