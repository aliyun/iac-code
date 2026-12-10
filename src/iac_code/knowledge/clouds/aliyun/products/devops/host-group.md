# 创建主机组与圈选部署主机

本文说明 `ALIYUN::DEVOPS::HostGroup` 的采用时机、依赖与配置判断；字段完整定义以[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup)为准。

## 何时采用

- 流水线需要把制品部署到一组 ECS 主机时，用主机组为部署步骤定义目标主机集合。
- 复用已有主机组：把既有主机组 ID 提供给流水线编排或调用方，不声明本资源。
- 同栈创建：主机组需要随环境一起创建、更新、销毁时声明本资源，并导出 `HostGroupId` 供后续使用。

## 依赖与前提

- 必填属性：`Name`（主机组名称，string）、`OrganizationId`（企业 ID，string，从云效访问链接获取）、`ServiceConnectionId`（服务连接，integer）。
- 服务连接必须先存在，由调用方提供其 ID。资源 schema 类型为 integer：经参数传入时用 `Number` 类型参数并保证最终取值为整数，不能写成字符串，也不能因参数类型是 `Number` 就传入小数。
- 离线 ROS 资源目录未收录创建服务连接的类型；需要新建时先查官方 ROS 资源目录，不要臆造类型。
- 与同模板中的流水线共用同一企业 ID，指向同一云效企业。

## 主机圈选与可选配置判断

- 主机组类型 `Type` 当前仅支持 `ECS`，ECS 类型 `EcsType` 当前仅支持 `ECS_ALIYUN`。这是官方文档记载的当前取值，属版本敏感约束，交付前如有疑问以官方 schema 为准，不要当作永久枚举白名单。
- 按 ECS 标签圈选：`EcsLabelKey` 与 `EcsLabelValue`（均为 string）配合使用，适合主机集合随标签动态变化（如伸缩组）的场景。
- 显式机器清单：`MachineInfos`（list）。离线摘要未给出列表项结构，使用前必须查官方资源定义（ROS `GetResourceType` 或上述文档），不得凭 ECS API/SDK 参数推断列表项字段。
- 绑定环境用 `EnvId`（string），指定地域用 `AliyunRegion`（string），关联标签用 `TagIds`（list，长度约束 Min 0 / Max 10，超出即不满足 schema）。
- 可选属性仅在业务明确要求或条件需要时写入，不主动补默认值。

## 输出与下游

- 可用输出属性为 `HostGroupId`，取值如 `{"Fn::GetAtt": ["<主机组逻辑ID>", "HostGroupId"]}`；可写入 Outputs 导出，或拼入流水线 `Content`（编排方式见[流水线专题](knowledge://clouds/aliyun/products/devops/pipeline.md)），也可作为其他已声明资源的输入（须符合目标资源自身 schema 的属性路径与类型）。
- 离线摘要未提供 `Ref` 返回值，需要时查官方定义。
- 主机组按条件选择性创建时，引用 `HostGroupId` 的输出须挂同一条件，见[多环境按需创建](knowledge://clouds/aliyun/products/devops/conditional-creation.md)。

## 易错边界

- 把 `ServiceConnectionId` 写成字符串，或经 String 参数传入后未转换为整数。
- 臆造 ROS 层面“流水线直接引用主机组”的属性；两类资源的衔接在流水线 `Content` 的 YAML 内完成。
- 凭字段名或 ECS API 经验推断 `MachineInfos` 列表项结构；`TagIds`、`MachineInfos` 是 `Properties` 下的列表，不是独立资源，不得凭字段名推断 ROS 层级。
- 把“当前仅支持”的取值当作跨版本永久约束，或据部分示例推断完整枚举。
- 本页只覆盖模板字段约束；主机组内主机是否可达、服务连接是否有效需在云效侧确认。
