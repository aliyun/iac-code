# ACK Job 运行依赖与验收

## 运行前确认命令可用

- 一次性 Job 优先使用已包含所需工具并经过验证的镜像，固定版本，要求内容不变时使用镜像摘要。在实际镜像、目标架构和运行用户下验证命令路径及所需功能。例如证书任务先检查 `command -v openssl` 和 `openssl version`。已有可用命令就不必在线安装。
- 必须在启动时安装依赖时，先确认包管理器、安装权限、包源与网络可达性。能拉取镜像或存在 `dnf` 等命令不能证明包源可用。受限环境无法安装时，改用预装依赖的镜像。
- 为安装设置超时并检查退出码。安装成功后再次检查命令能否执行。超时、安装失败或命令仍不可用时，脚本非零退出，不生成或发布产物，保留已有文件。

## 按本轮执行结果验收

- Job 的 `spec.activeDeadlineSeconds` 限制整个作业的活跃时长，重试也消耗时间。为启动、安装、执行和结果上报预留时间。外层等待若需拿到终态，应覆盖作业时限并留出状态传播时间。
- 用本轮执行标识关联 Job、Pod 和进度记录，报告失败阶段、退出码和脱敏错误。新增日志、重新提交或同名旧记录都不能证明本轮成功。核实当前作业完成及预期产物可用后再确认修复。

参考 [Kubernetes 镜像](https://kubernetes.io/zh-cn/docs/concepts/containers/images/)和 [Job 时限](https://kubernetes.io/zh-cn/docs/concepts/workloads/controllers/job/#job-termination-and-cleanup)。
