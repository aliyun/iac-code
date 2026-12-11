# 创建 E-HPC 集群

本页覆盖 `ALIYUN::EHPC::Cluster` 的选型、依赖与易错边界，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)。标注“摘要截断”的条目离线证据不完整，使用前查官方 schema（ROS `GetResourceType`）或官方文档，不据摘录推断完整枚举。

## 何时采用

需要新的 HPC 计算环境时声明本资源，由 ROS 一次性交付管控、登录、计算节点与配套存储、安全组。只是获取已有集群的节点清单时不要建集群，改用[查询集群节点](knowledge://clouds/aliyun/products/ehpc/query-cluster-nodes.md)。

## 依赖什么

- 网络：仅支持 VPC，`VSwitchId` 必填；`VpcId`、`ZoneId` 可选。安全组与登录访问见[共享存储与网络接入](knowledge://clouds/aliyun/products/ehpc/storage-and-network.md)。
- 存储：默认自动创建 Performance 型 NAS 文件系统；复用已有文件系统的条件见同一专题。
- 必填属性共 7 个，均为 `Properties` 顶层字段，缺一不可：`Name`、`VSwitchId`、`EcsOrderLoginCount`、`EcsOrderLoginInstanceType`、`EcsOrderManagerInstanceType`、`EcsOrderComputeCount`、`EcsOrderComputeInstanceType`。

## 节点构成与部署模式

- 登录节点固定 1 个（`EcsOrderLoginCount` Min=Max=1），不是自由范围；计算节点 `EcsOrderComputeCount` 0–99，0 为合法取值。登录、管控、计算节点规格分别由 `EcsOrderLoginInstanceType`、`EcsOrderManagerInstanceType`、`EcsOrderComputeInstanceType` 指定。
- 管控节点数量 `EcsOrderManagerCount` 可为 1、2，完整取值以官方 schema 为准；`HaEnable`（boolean）为高可用开关。
- `DeployMode` 已知取值含 `Standard`（账号节点、调度节点、登录节点与多个计算节点）；完整枚举在离线摘要中截断，选择其他模式前查官方 schema。
- `RamNodeTypes`（list，最多 4 项）指定绑定 RAM 角色的节点类型，取值与 `DeployMode` 相关（如 `Standard` 模式），完整组合规则截断；`RamRoleName` 为 RAM 角色名，可用 RAM `ListRoles` 查询。
- `SccClusterId` 指定已有 SCC 实例时，该实例会移入新 SCC 集群——复用 SCC 资源前确认这一副作用。
- `ResourceGroupId` 指定资源组，可用 `ListResourceGroups` 查询。

## 调度器、账号与软件

- `SchedulerType`：`pbs`/`slurm`/`opengridscheduler`/`deadline`，默认 `pbs`；`JobQueue` 指定计算节点加入的队列。
- `AccountType` 域账号服务类型：`nis`/`ldap`，默认 `nis`。
- `Application`（list，最多 10 项）为应用软件标签 `SoftwareTag` 列表，可用 `ListSoftwares` 查询；`PostInstallScript`（list，最多 16 项）为安装后脚本。
- `EhpcVersion`、`ClientVersion` 默认最新版本；`ClientVersion` 可用 `ListCurrentClientVersion` 查询。
- `InputFileUrl` 指向已上传到 OSS 的作业文件 URL。

## 镜像与系统盘

- `ImageId` 可用 `ListImages`/`ListCustomImages` 查询；`ImageOwnerAlias` 取 `system`/`self`/`others`/`marketplace`；`OsTag` 为操作系统镜像标签，可用 `ListImages` 查询。
- `SystemDiskType`：`cloud_efficiency`/`cloud_ssd`/`cloud_essd`，默认 `cloud_ssd`；`SystemDiskSize` 40–500 GB，默认 40；`SystemDiskLevel` 为 ESSD 系统盘性能等级，已知含 `PL0`，完整枚举查官方 schema。

## 命名与描述

- `Name` 2–64 字符，仅允许中文、字母、数字、短划线（-）、下划线（_），CustomConstraint 为 `ehpc.name`；摘要提示存在首字符限制但文本截断，完整规则以官方 schema 为准。
- `Description` 2–256 字符，不能以 `http://` 或 `https://` 开头。

## 输出与易错边界

- `Fn::GetAtt` 可取 `ClusterId`（常用作数据源依赖输入或模板输出）、`Name`、`SecurityGroupId`、`EcsInfo`；`EcsInfo` 内部结构未在离线摘要给出，引用子字段前查官方 schema。该资源 `Ref` 的返回值离线资料未覆盖，需要时查官方 schema，不得凭属性名推断。
- 列表/嵌套字段（`Application`、`PostInstallScript`、`RamNodeTypes`、`AdditionalVolumes`）的子字段结构未在离线摘要给出，以官方 schema 为准，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 登录节点数固定为 1，0–99 是计算节点数量范围，不要混用。
- 计费、抢占与弹性字段见[计费、续费与计算弹性](knowledge://clouds/aliyun/products/ehpc/billing-and-scaling.md)；密码、EIP、安全组见[共享存储与网络接入](knowledge://clouds/aliyun/products/ehpc/storage-and-network.md)。
