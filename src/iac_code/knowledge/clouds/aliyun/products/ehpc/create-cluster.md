# 创建 E-HPC 集群

返回 [弹性高性能计算 E-HPC 产品入口](knowledge://clouds/aliyun/products/ehpc/ehpc.md)。本专题说明 `ALIYUN::EHPC::Cluster` 的采用时机、前置依赖、关键配置判断与易错边界；完整属性、最新枚举、范围与嵌套列表项结构以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)为准。

## 何时采用

需要通过 ROS 交付完整 E-HPC 集群（管控节点、登录节点、计算节点，以及调度器、域账号、应用软件和共享存储）时，采用本资源。现有集群在节点规模、调度器、软件栈或共享存储方面不能满足要求时，也应创建新集群；集群已存在且本栈只需用户或节点信息时，改用[管理 E-HPC 集群用户](knowledge://clouds/aliyun/products/ehpc/manage-users.md)或[查询 E-HPC 集群节点](knowledge://clouds/aliyun/products/ehpc/query-nodes.md)。

## 前置依赖与复用决策

- **交换机与网络**：`VSwitchId` 为必填的 VPC 交换机 ID，可引用已有交换机或同栈交换机资源输出；`VpcId`、`ZoneId` 可在需要锁定 VPC 归属或可用区时显式指定。产品仅支持 VPC 网络，不要把经典网络方案套用到 E-HPC。
- **共享存储（NAS）**：`VolumeType` 仅支持 NAS 文件存储。复用已有文件系统时必须提供 `VolumeId`，并按官方规则配套挂载目标 `VolumeMountpoint`，遗漏挂载目标可能造成创建失败或挂载结果不符合预期；不指定 `VolumeId` 时默认创建 Performance 型 NAS，此时 `VolumeMountpoint` 可留空。`VolumeProtocol` 常见取值为 `nfs`、`smb`，默认 `nfs`；`AdditionalVolumes` 最多 10 项，用于附加 NAS，`RemoteDirectory` 与挂载点共同决定最终挂载路径（形如 `NasMountpoint:/RemoteDirectory`），列表项结构以目标 schema 为准。
- **安全组**：复用已有安全组时填 `SecurityGroupId`；让集群创建新安全组时填 `SecurityGroupName` 并应用默认策略。两种场景按实际归属二选一，不要随意混用。
- **镜像与软件**：`ImageId`、`OsTag` 可用 `ListImages` 查询，自定义镜像可用 `ListCustomImages` 查询；`ImageOwnerAlias` 区分 `system`、`self`、`others`、`marketplace`。`Application` 是最多 10 项的应用软件标签（`SoftwareTag`）列表，可用 `ListSoftwares` 查询，不要凭应用名直接拼值。
- **登录凭据**：登录节点 root 密码 `Password` 为 8–30 个字符且至少包含官方定义字符类别中的三类（完整类别以官方文档为准）；也可按集群访问设计选择 `KeyPairName`。密码属于敏感输入，经参数传入时在参数定义内设置 `NoEcho: true`，不要在模板或文档中固化具体值。

## 必填属性与规模

以下字段均位于资源 `Properties` 顶层，创建集群时缺一不可：

- `Name`：集群名称，2–64 个字符，仅允许中文、字母、数字、短划线（-）、下划线（_），并受 `ehpc.name` 自定义约束；官方摘要提示首字符规则但文本截断，完整规则以官方 schema 为准，不要自行补全成校验白名单。
- `VSwitchId`：VPC 交换机 ID。
- `EcsOrderLoginCount`：登录节点数量，固定为 1。
- `EcsOrderLoginInstanceType`：登录节点实例规格。
- `EcsOrderManagerInstanceType`：管控节点实例规格。
- `EcsOrderComputeCount`：计算节点数量，范围 0–99。
- `EcsOrderComputeInstanceType`：计算节点实例规格。

实例规格由调用方结合官方实例规格、可用区能力和业务需求确认；规格会影响成本、可用区和库存，资源文档不替调用方选择具体规格。

## 关键配置判断

以下仅整理会改变设计、配置或排查结论的字段，使用对应能力时才设置，不必主动补齐可选默认值：

- **部署形态与高可用**：`DeployMode` 常见示例包含 `Standard`（账号节点、调度节点、登录节点与多个计算节点），完整枚举与适用组合以官方 schema 为准。`HaEnable` 控制高可用，启用时应同步核对管控节点数量与实例规格；`EcsOrderManagerCount` 可为 1 或 2；`RamNodeTypes` 最多 4 项，指定绑定 RAM 角色的节点类型，取值与 `DeployMode` 相关；`SccClusterId` 指定后会将 SCC 实例移入新的 SCC 集群。
- **调度与域账号**：`SchedulerType` 可取 `pbs`、`slurm`、`opengridscheduler`、`deadline`，默认 `pbs`；`AccountType` 可取 `nis`、`ldap`，默认 `nis`；`JobQueue` 指定计算节点加入的队列。调度器、域账号和队列会改变作业提交、用户管理和运维方式，应在创建前按工作流确认。
- **版本与安装脚本**：`EhpcVersion`、`ClientVersion` 默认使用最新版本，`ClientVersion` 可用 `ListCurrentClientVersion` 查询；`PostInstallScript` 最多 16 项，列表项结构以目标 schema 为准。
- **计费与续费**：`EcsChargeType` 的规范取值为 `PostPaid`（按量付费）与 `PrePaid`（包年包月），schema 另接受 `PayAsYouGo`、`Subscription` 等别名或大小写写法，模板中优先使用规范值。选择 `PrePaid` 时配套 `Period` 与 `PeriodUnit`：`PeriodUnit` 的 schema 枚举为 `Week`、`Month`、`Year`，默认 `Month`，描述文字提到 `Hour` 但不在枚举内，以枚举为准；`Period` 的合法取值随 `PeriodUnit` 变化，完整组合以官方文档为准。`AutoRenew` 默认 `false`，而官方描述称选择 `PrePaid` 时默认开启自动续费，二者不一致；需要自动续费时显式设置 `AutoRenew`，必要时配套 `AutoRenewPeriod`（仅 `AutoRenew` 为 `true` 时生效）。
- **系统盘**：`SystemDiskType` 可取 `cloud_efficiency`、`cloud_ssd`、`cloud_essd`，默认 `cloud_ssd`；`SystemDiskSize` 为 40–500 GB，默认 40；`SystemDiskLevel` 表示 ESSD 性能等级，常见示例包含 `PL0`，完整等级以目标 schema 为准。
- **抢占式与弹性**：`ComputeSpotStrategy` 可取 `NoSpot`、`SpotWithPriceLimit`、`SpotAsPriceGo`；`ComputeSpotPriceLimit` 为计算节点每小时最高价，最多 3 位小数，须与抢占策略配合，完整生效条件以官方文档为准。`ComputeEnableHt` 控制计算节点超线程；`IsComputeEss` 默认 `false`，用于计算节点自动伸缩。
- **网络访问与其他**：`WithoutElasticIp` 默认 `false`，涉及登录节点弹性公网 IP（EIP）的使用，字段名与官方描述语义存在歧义，实际网络设计以官方文档为准；`NetworkInterfaceTrafficMode` 常见示例包含 `Standard`（TCP 通信模式）与 `HighPerformance`，后者的语义与启用条件以官方文档为准。`RemoteVisEnable` 默认 `false`，控制 VNC；`InputFileUrl` 指向上传到 OSS 的作业文件 URL；`Description` 为 2–256 个字符，不能以 `http://` 或 `https://` 开头；`ResourceGroupId`、`RamRoleName` 可分别通过 `ListResourceGroups` 与 RAM `ListRoles` 查询确认。

## 输出与后续依赖

`Fn::GetAtt` 可获取 `ClusterId`、`Name`、`SecurityGroupId` 和 `EcsInfo`。`ClusterId` 是后续添加用户或查询节点的关键输入：

```json
{"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}
```

该片段只演示输出引用。`EcsInfo` 内部结构未在离线摘要中给出，引用具体子字段前应查询目标 schema；`Name` 与 `SecurityGroupId` 可用于外部记录或网络关联，但 `SecurityGroupId` 不是用户资源的输入。该资源 `Ref` 的返回值语义未在离线资料中覆盖，需要时查询目标 schema，不要用属性名推断。

## 易错边界

- `EcsOrderLoginCount` 不是自由范围，固定为 1；0–99 的是 `EcsOrderComputeCount`。不要用计算节点数量推断管控节点数量。
- 只写 `Period` 不说明单位，或使用未列入 schema 的 `PeriodUnit`，都会造成计费配置歧义；冲突时按 schema 约束处理，不要把摘要片段当作完整枚举。
- 新建 NAS 与复用 NAS 的输入不同；复用已有 NAS 时遗漏挂载目标可能造成创建失败或挂载结果不符合预期。
- `AdditionalVolumes`、`Application`、`PostInstallScript`、`RamNodeTypes` 均为列表，不能按字符串拼接；列表项字段和层级以目标 schema 为准，不要凭 API/SDK 参数名推断 ROS 层级。
- 本资源创建集群，但不会创建集群用户，也不输出节点清单；账号与节点信息分别使用 `ALIYUN::EHPC::Users`、`DATASOURCE::EHPC::Nodes`。

## 官方资料

- [`ALIYUN::EHPC::Cluster` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)
- [E-HPC 产品概述](https://help.aliyun.com/zh/e-hpc/e-hpc-1-0/product-overview/what-is-e-hpc/)
