# ROS 资源栈角色与模板来源

外部平台用调用身份（AK 或临时凭证）请求 ROS，按需授予建栈、查询等操作权限。指定[资源栈角色](https://help.aliyun.com/zh/ros/user-guide/use-the-resource-stack-role)时，由 ROS 扮演该角色操作云资源，角色信任 ROS 并按模板所需授权。未指定时检查调用方的资源权限，无需照搬原平台的全部权限。

[CreateStack 授权表](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createstack)列出必需的 Stack 和按模板 ID 授权的 Template 资源，未列服务专有条件键。`RamRoleName` 和 `TemplateURL` 是请求参数，不能据此构造 RAM 条件键来限制角色名或 OSS 路径。

由可信平台固定允许的角色和模板来源，限制谁能绕过平台直接调用。只用模板库时校验 `TemplateId` 白名单并拒绝其他模板输入。使用 OSS 时校验桶与对象路径，另用 OSS 权限控制对象读写。

## 跨账号调用 ROS

- A 通过阿里云 CLI 在 B 建栈时，单独执行 `aliyun sts AssumeRole` 只返回临时凭证，不会切换当前配置。后续命令仍使用原调用身份。`CreateStack` 的 `RamRoleName` 只指定资源栈角色，不能切换调用账号。
- 先准备独立的目标配置，例如 `target-b`。可用[角色扮演配置](https://help.aliyun.com/zh/cli/ram-role-credentials)从 A 扮演 B 的角色，或将同一次返回的 AccessKeyId、AccessKeySecret 和 SecurityToken 通过安全交互录入 [StsToken 配置](https://help.aliyun.com/zh/cli/temporary-security-credentials-sts-token)。不要把凭证写进命令、脚本或日志。
- 先用 `aliyun sts GetCallerIdentity --profile target-b` 核对返回的账号 ID 和角色，失败或不符就停止。确认后，建栈命令 `aliyun ros CreateStack` 也要显式带同一个 `--profile target-b`，无需切换默认配置。
