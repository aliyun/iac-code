# DeepSeek Harness（dsh）部署

## 应用身份与部署范围

- DeepSeek Harness 是 DeepSeek AI 开源的 Agent 应用，官方仓库为 `deepseek-ai/deepseek-harness`，npm 包为 `@deepseek-ai/dsh`，启动命令为 `dsh`。检索关键词包括 DeepSeek Harness、deepseek-harness、dsh。
- 部署 Harness 与部署 DeepSeek 模型权重是两件事。使用模型 API 的应用部署不默认需要 GPU、下载模型权重或自建推理服务；实例规格按目标版本的运行依赖、工作区任务和并发选择。
- 用户只给应用名时，先核对官方项目及已发布版本的安装方式；公开信息足以确定的内容可直接采用。存在同名项目歧义或必要的私有安装源时再澄清，不机械要求用户提供所有版本、端口和启动命令。

## 获取与启动

- 官方提供 npm 包启动和源码构建两条路径。云主机上优先采用已核实可用的发布包；按目标版本的 `engines.node` 准备 Node.js，不能假设操作系统自带版本满足要求。主干源码与 npm 发布版本可能不同，依赖和参数按实际安装版本核对。
- 官方快速启动方式为 `npx @deepseek-ai/dsh web`。自动化部署应在初始化时安装并固定具体版本，服务直接运行已安装的可执行文件，避免每次重启临时下载最新包。

下面是发布包方式的最小命令骨架。先查询元数据，再将 `DSH_VERSION` 设为已确认的具体版本；`/opt/deepseek-harness` 为示例安装目录，按实际运行用户和文件权限准备：

```bash
npm view @deepseek-ai/dsh version engines --json
npm install --prefix /opt/deepseek-harness --save-exact "@deepseek-ai/dsh@${DSH_VERSION}"
/opt/deepseek-harness/node_modules/.bin/dsh web
```

- 使用源码时，按该修订的官方 README 安装依赖、构建并启动；仓库克隆成功不等于应用已构建。安装或构建失败须保留失败状态和可诊断信息，不能继续用另一段自写服务顶替。
- 长期运行以 systemd 等进程管理器托管真实 `dsh` 入口，明确普通运行用户、Node.js 与命令的绝对路径、`HOME`、工作目录以及重启策略。安装包与实际运行进程应对应同一版本。
- `DSH_HOME` 指定 Harness 状态根目录，默认位于运行用户的 `~/.dsh`，Web profile 的配置位于其中的 `profiles/web/`。状态目录和工作区需由运行用户读写并按需持久化，不能随临时安装目录或服务重启丢失。

## 模型与工作区

- Web UI 可先启动，再在 Settings → Models 配置模型服务。DeepSeek API key 或兼容模型服务的端点、协议、模型及凭证是应用配置，不能用阿里云 AccessKey、虚构 key 或 iac-code 自己的模型配置代替。
- 模型凭证尚未提供时，仍可完成真实应用的安装和 Web 服务启动，并明确“模型待配置，尚未验证任务执行”。仅当用户要求直接完成模型调用配置、且必要输入无法取得时，再收集该输入。
- 新 Web UI 还需添加并选择工作区后才能发起任务；服务的工作目录是默认文件系统位置，不代表界面已选定工作区。凭证用应用支持的安全配置方式保存，不写入公开 Outputs、候选摘要或初始化日志。

## 远程访问

- Web UI 默认监听 `127.0.0.1:3080`。服务器有 EIP、安全组开放 80/443，不会自动把该监听变成公网应用入口；对外地址、实际监听、转发目标和访问权限必须连通。
- 管理用途可保持回环监听，通过受控 SSH 隧道访问。需要浏览器直接访问公网域名时，配置 HTTPS 反向代理及 WebSocket 转发，按目标版本核对 Host 信任与路径前缀；后端端口仅允许可信代理或网络访问。
- 临时 Demo 在没有现成证书时，可按用户确认保留 HTTP 与应用自带认证，简短说明公网明文访问的使用边界；HTTPS 作为后续加固项，不作为真实应用安装、模板生成或演示验收的前提。
- `--public-url` 声明浏览器使用的地址，不负责创建代理、开放端口或准入 Host；`--trusted-host` 声明可信 Host，也不替代身份认证。保留官方的启动令牌和会话认证；包含启动令牌的 URL 是凭证，不能作为公开模板输出。
- 该应用能执行命令、访问文件和网络，官方仍将其标为实验性软件。使用专用普通用户和必要权限，不把主机上的高权限云凭证暴露给应用。

## 初始化与有效验证

- 云主机初始化应包含目标版本所需运行时、真实包或源码获取、服务配置和启动；需要远程访问时，还需落实对应的网络或代理配置。ROS 中可复用 [ECS 初始化与命令执行](knowledge://clouds/aliyun/products/ecs/ecs.md) 和 [ROS 模板实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，不需要另造应用实现。
- **应用身份**：核对已安装包的名称、版本及可执行入口，服务启动命令确实指向该安装。目录叫 deepseek-harness、进程名相似或 HTTP 返回 running，都不足以证明安装了目标应用。
- **服务可用**：核对真实进程、监听及官方 Web UI，经所选访问路径打开页面并完成官方认证；单独的 HTTP 200 或模板校验通过不能替代这些检查。
- **任务可用**：模型和工作区准备好后，再用无敏感数据的简单任务检查调用链。尚未实际部署或缺少模型凭证时，分别说明已核对的模板实现与待验证项目，不把安装、Web 启动和模型任务成功混为一个结论。

## 参考资料

- [官方仓库与安装入口](https://github.com/deepseek-ai/deepseek-harness)
- [已发布包元数据示例：0.2.2-rc.5](https://registry.npmjs.org/@deepseek-ai/dsh/0.2.2-rc.5)，部署时重新核对所选版本及其 Node.js 要求。
- [官方 Web UI 与工作区指南](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/index.md)
- [官方模型配置指南](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/providers.md)
- [官方远程访问与反向代理指南](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/public-deployments.md)
- [官方安全说明](https://github.com/deepseek-ai/deepseek-harness/blob/master/SAFETY.md)
