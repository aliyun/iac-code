# 接入配套云服务

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。`ALIYUN::AgentRun::Template` 通过可选配置对象接入存储、网络、日志、监控与凭据等配套服务。本页按“是否启用、资源来源、启用时必须补齐什么”组织；完整嵌套字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template) 为准。

## 是否启用与资源来源

- 配套配置均为可选，仅在用户明确要求时写入，不为“更完整”而主动补齐；用户明确选择默认或自定义配套云服务时，将选择写入对应属性并回读确认没有遗漏。
- 复用已有资源：`WorkspaceId`、`ExecutionRoleArn`、存储桶名、VPC ID 等标识由调用方提供，模板不创建这些资源；交付前确认标识与权限已就绪。
- 同栈创建：配套资源由同一模板中的其他资源声明时，配置取值通过 `Ref` / `Fn::GetAtt` 引用已声明资源，不固化标识；函数用法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- `ExecutionRoleArn` 为执行角色 ARN，决定沙箱访问配套服务的权限；`WorkspaceId` 决定工作空间归属。二者均使用用户提供的取值。
- 敏感内容（ARMS 许可证密钥、凭据配置、环境变量等）经 `NoEcho: true` 的参数由调用方传入，不在模板中硬编码明文；`NoEcho` 语法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 启用各能力时必须补齐什么

提供某个配置对象或列表时，按下述结论补齐其必填子项；实际取值由调用方提供或通过已声明资源引用取得。

- **OSS 挂载（`OssConfiguration`）**：唯一的 list 型配置，提供时至少 1 项，空列表违反约束。每项必须同时给出 `BucketName`、`MountPoint`、`Permission`、`Prefix`、`Region`（均为字符串）；`Permission` 按读写需求选 `READ_ONLY` 或 `READ_WRITE`。
- **NAS 挂载（`NasConfig`）**：map。可选 `UserId`、`GroupId`（整数）与 `MountPoints`（对象列表，提供时至少一项）；列表项可含 `EnableTLS`（布尔值）、`MountDir`、`ServerAddr`（字符串）。
- **网络（`NetworkConfiguration`）**：`NetworkMode` 必填，按是否需要公网访问在 `PRIVATE`、`PUBLIC`、`PUBLIC_AND_PRIVATE` 中选择；可选 `VpcId`、`SecurityGroupId`（字符串）与 `VSwitchIds`（字符串列表，提供时至少一项）。私网接入需要调用方提供已有 VPC、交换机与安全组；条件必填关系以官方 schema 为准。
- **日志（`LogConfiguration`）**：启用时 `Project` 与 `Logstore`（字符串）必填，指向调用方提供的日志项目与日志库。
- **ARMS 监控（`ArmsConfiguration`）**：启用时 `ArmsLicenseKey`（字符串）与 `EnableArms`（布尔值）必填，`CmsWorkspace` 可选。
- **凭据（`CredentialConfiguration`）**：启用时 `CredentialName`（字符串）必填，引用调用方准备好的凭据。

## 易错边界

- 仅 `OssConfiguration` 是 list，其余 `*Configuration` 与 `NasConfig` 是 map，不要混用结构。
- 启用配置却漏填必填子项、OSS 提供空列表、`VSwitchIds` / `MountPoints` 提供空列表，均违反约束。
- 以上必填子项按官方资源文档核实；未覆盖的嵌套字段与条件必填关系按入口页的查阅顺序用 `GetResourceType` 查询，不得臆造。
