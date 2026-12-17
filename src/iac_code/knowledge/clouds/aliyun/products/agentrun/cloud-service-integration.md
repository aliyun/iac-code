# 接入配套云服务

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。`ALIYUN::AgentRun::Template` 通过可选配置接入存储、网络、日志、监控、凭据、执行角色和工作空间。本页按“是否启用、资源来源、启用时补齐什么”组织；顶层属性类型见入口「参数类型与返回值」，完整嵌套字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template) 为准。

## 何时启用

- 配套配置均为可选，声明取舍按主入口「可选能力按需声明」。用户明确选择默认或自定义配套服务时，把选择写入对应属性并回读确认没有遗漏；选择默认不代表要写入所有可选配置。
- 启用存储、日志、监控或网络能力前，先确认账号具备对应服务和权限；资源存在性与权限不属于离线模板校验范围。
- 更新已部署资源栈时的变更决策与既有资源保护见[配置变更与既有资源保护](knowledge://clouds/aliyun/products/agentrun/configuration-changes-and-protection.md)。

## 复用已有资源还是同栈创建

- **复用已有资源**：`WorkspaceId`、`ExecutionRoleArn`、存储桶名、VPC ID、交换机 ID、安全组 ID、日志项目等由调用方提供。模板只引用这些标识，不创建资源；由调用方确认标识、权限和地域可用。
- **同栈创建**：配套资源在同一 ROS 模板中声明时，配置取值通过 `Ref` 或 `Fn::GetAtt` 引用已声明资源，不固化标识。函数合法目标与通用约定见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- `ExecutionRoleArn` 是执行角色 ARN，决定沙箱访问配套服务的权限；`WorkspaceId` 决定工作空间归属。二者取值来源由用户指定，模板不得自行替换。
- 敏感内容（ARMS 许可证密钥、凭据配置、环境变量等）由调用方通过 `NoEcho: true` 的 ROS 参数传入，不在模板中硬编码明文；`NoEcho` 语法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 启用各能力时补齐什么

提供下列配置对象或列表时，按官方摘要补齐必填子项；实际取值由调用方提供或通过已声明资源引用取得。

- **OSS 挂载（`OssConfiguration`）**：提供时至少 1 项，空列表违反约束。每项必须同时给出 `BucketName`、`MountPoint`、`Permission`、`Prefix`、`Region`（均为字符串）；`Permission` 按读写需求选 `READ_ONLY` 或 `READ_WRITE`。
- **NAS 挂载（`NasConfig`）**：可选 `UserId`、`GroupId`（整数）与 `MountPoints`（对象列表，提供时至少一项）；列表项可含 `EnableTLS`（布尔值）、`MountDir`、`ServerAddr`（字符串）。
- **网络（`NetworkConfiguration`）**：`NetworkMode` 必填，按是否需要公网访问在 `PRIVATE`、`PUBLIC`、`PUBLIC_AND_PRIVATE` 中选择；可选 `VpcId`、`SecurityGroupId`（字符串）与 `VSwitchIds`（字符串列表，提供时至少一项）。私网接入依赖调用方提供已有 VPC、交换机与安全组，或同栈创建后引用；条件必填关系以官方 schema 为准。
- **日志（`LogConfiguration`）**：启用时 `Project` 与 `Logstore`（字符串）必填，指向调用方提供的日志项目与日志库。
- **ARMS 监控（`ArmsConfiguration`）**：启用时 `ArmsLicenseKey`（字符串）与 `EnableArms`（布尔值）必填，`CmsWorkspace` 可选。
- **凭据（`CredentialConfiguration`）**：启用时 `CredentialName`（字符串）必填，引用调用方准备好的凭据。

## 易错边界

- 启用配置却漏填必填子项、OSS 提供空列表、`VSwitchIds` 或 `MountPoints` 提供空列表，均违反约束；顶层 map/list 结构按入口「参数类型与返回值」写，不要混用。
- 以上必填子项按官方资源文档核实；未覆盖的嵌套字段与条件必填关系，按[Schema 核实与降级处理](knowledge://clouds/aliyun/products/agentrun/schema-verification.md)查询，不得臆造。
