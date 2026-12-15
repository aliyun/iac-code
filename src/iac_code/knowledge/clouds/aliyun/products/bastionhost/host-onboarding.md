# 将主机纳入堡垒机纳管

`ALIYUN::BastionHost::Host` 在指定堡垒机实例下创建主机记录，把一台主机纳入纳管，输出属性为 `HostId`。本页按纳管决策组织：先确定实例来源，再按主机来源补齐身份与地域，最后按端点类型配置访问地址。属性约束依据官方 ROS 资源文档与离线 `GetResourceType` 属性摘要：https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-host#concept-b0f2903

## 先确定堡垒机实例：同栈创建还是复用已有

`InstanceId`（必填，string）是主机所属的**堡垒机实例 ID**，不是 ECS 实例 ID，也不是被纳管的资产实例 ID，易误判为可选或误填资产实例 ID。

- **同栈创建**：模板中已声明 `ALIYUN::BastionHost::Instance` 时，引用其输出属性（`InstanceId` 是官方列出的输出属性）。引用即建立隐式依赖，保证实例先于主机创建，无需额外 `DependsOn`；仅当顺序无法用引用表达时才使用 `DependsOn`。`Ref` 该实例资源的返回值未在离线摘要中列出，如需改用 `Ref` 取实例 ID，先按官方 schema/文档确认返回值。
- **复用已有实例**：由已声明参数传入实例 ID，不再创建实例资源；实例 ID 可调用 `DescribeInstances` 接口查询。静态校验不覆盖实例是否真实存在、可用。

最短局部片段（尖括号内为占位符，非完整模板、非命名建议）：

```json
"InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }
```

## 按主机来源补齐身份与地域

- `Source`（必填）允许 `Ecs`、`Local`、`Rds`，大小写敏感（`Ecs` 而非 `ECS`）：`Local` 为本地/线下主机，直接提供名称与地址纳管；`Ecs` 为 ECS 实例主机；`Rds` 为 RDS 专属集群主机。
- `SourceInstanceId`：被纳管的 ECS 实例或专属集群主机的 ID；`InstanceRegionId`：该 ECS 实例或专属集群主机所在地域 ID。导入 ECS 实例或专属集群主机（`Source=Ecs`/`Rds`）时准备这两个字段。注意证据不一致：离线官方 `GetResourceType` 摘要对这两个字段附有“特定条件下必填”的注记（触发取值文本截断），而官方文档页属性表标为可选、约束为“无”。涉及相应导入场景时，使用前以官方 schema（`GetResourceType`）核实触发条件，不得仅按文档页“可选”注记省略，也不得臆断必填场景。
- 语义区分：`InstanceId` 指堡垒机实例，`SourceInstanceId` 指被纳管的 ECS/专属集群主机，`InstanceRegionId` 指后者所在地域，三者勿混用。
- `OSType`（必填）允许 `Linux`、`Windows`，按主机实际操作系统填写；`HostName`（必填）为主机名称，最长 128 字符。

## 按端点类型配置访问地址

- `ActiveAddressType`（必填）决定主机端点类型：`Private` 为内网端点，`Public` 为公网端点。
- 地址字段随端点类型条件必填（官方文档条件注记）：`ActiveAddressType=Private` 时 `HostPrivateAddress` 必填；`ActiveAddressType=Public` 时 `HostPublicAddress` 必填。两者均支持域名或 IP 地址。
- 排查主机连通性问题时，先核对地址类型与已填地址字段是否对应。
- `Comment`（可选，string）为主机描述，最长 500 字符。

## 输出与易错边界

- 主机标识输出为 `HostId`，用 `Fn::GetAtt` 获取，可写入 `Outputs`。
- 枚举大小写敏感（`Private`/`Public`、`Linux`/`Windows`、`Ecs`/`Local`/`Rds`）；长度限制（`HostName` ≤128、`Comment` ≤500）超限会校验失败。
- 条件必填字段（地址、`SourceInstanceId`、`InstanceRegionId`）在触发条件满足时按官方条件补齐；未确认的触发条件先查 schema，无法确认时向用户说明。
