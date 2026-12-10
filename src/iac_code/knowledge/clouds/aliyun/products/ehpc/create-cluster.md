# 创建与配置 E-HPC 集群

[返回 E-HPC ROS 入口](knowledge://clouds/aliyun/products/ehpc/ehpc.md)

本专题用于决定同栈创建 `ALIYUN::EHPC::Cluster` 后的配置；基础必填项与集群来源见主入口。字段语义见 [`ALIYUN::EHPC::Cluster` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)，结构化约束以目标 ROS `GetResourceType` 为准。

## 确定网络、节点与部署拓扑

- 产品仅支持 VPC。`VSwitchId` 决定交换机；同时填写 `VpcId`、`ZoneId` 时，应确认它们与交换机所属网络和可用区一致。实例规格还需结合实际地域、可用区、镜像兼容性和库存选择，不能复用一份跨环境固定白名单。
- `Name` 长 2–64 个字符，须以英文字母或汉字开头，可包含英文字母、汉字、数字、短划线（-）和下划线（_）；离线 schema 还标记 `CustomConstraint: ehpc.name`。
- 节点数量存在来源差异：随附离线 schema 将 `EcsOrderLoginCount` 固定为 1、`EcsOrderComputeCount` 限定为 0–99；当前官方资源页则均为 1–99。不要合并成更宽的范围；需要 0 台计算节点、多个登录节点或其他边界值时，先核对目标环境 schema。
- `EcsOrderManagerCount` 是可选的管控节点数量，离线摘要列出 1、2，不要与必填的 `EcsOrderManagerInstanceType` 混淆。`DeployMode` 决定部署拓扑，`Standard` 是资料中展示的常见示例而非完整枚举；它与 `HaEnable`、管控节点数量及 `RamNodeTypes` 的完整组合条件应查当前定义。

## 配置登录、网络与授权

- 官方资源文档要求 `Password` 和 `KeyPairName` 至少指定一个；同时指定时 `Password` 优先。`Password` 是登录节点 root 密码，长 8–30 个字符，至少包含大写字母、小写字母、数字、特殊字符中的三类。密码经参数传入时使用 `NoEcho`，不要写入公开示例、输出或日志。
- 复用已有安全组时使用 `SecurityGroupId`；需要新建时使用 `SecurityGroupName`，新安全组应用默认策略。不要把名称当作已有安全组 ID；两者同时提供时的行为未见于离线摘要，不应自行假定优先级。
- `WithoutElasticIp` 的名称与“登录节点是否使用 EIP”的描述容易反向理解，默认值 `false` 也不足以确定实际网络结果；公网访问属于设计要求时，应核对当前文档。`NetworkInterfaceTrafficMode` 的 `Standard` 表示 TCP 通信，`HighPerformance` 的完整语义与启用条件在摘要中截断。
- `RamRoleName` 指定实例 RAM 角色，可通过 RAM `ListRoles` 查询；`RamNodeTypes` 指定绑定角色的节点类型且最多 4 项，适用条件受 `DeployMode` 影响。`ResourceGroupId` 可通过 `ListResourceGroups` 查询。
- 指定 `SccClusterId` 会将 SCC 实例移入新 SCC 集群，属于有额外拓扑影响的集成选择，不是普通标签。`RemoteVisEnable` 控制 VNC，默认 `false`。

## 选择镜像、调度与软件

- `ImageOwnerAlias` 的取值为 `system`、`self`、`others`、`marketplace`。当前资源文档要求后三者指定 `ImageId`；`system` 模式由 `OsTag` 决定基础镜像。可通过 `ListImages`、`ListCustomImages` 查询 E-HPC 支持的镜像，不要用任意 ECS 镜像 ID 代替支持性确认。
- `SchedulerType` 支持 `pbs`、`slurm`、`opengridscheduler`、`deadline`，默认 `pbs`；`AccountType` 支持 `nis`、`ldap`，默认 `nis`。应按现有作业脚本和账号体系选择。`JobQueue` 决定计算节点加入的队列。
- `Application` 是最多 10 项的应用软件 `SoftwareTag` 列表，可用 `ListSoftwares` 查询标签；`PostInstallScript` 最多 16 项。列表项结构及脚本执行语义须核对 ROS schema，不从 API/SDK 参数猜测。
- `EhpcVersion`、`ClientVersion` 默认使用最新版本；需要可重复部署或兼容特定环境时，显式固定已核实版本。客户端版本可通过 `ListCurrentClientVersion` 查询。
- `SystemDiskType` 支持 `cloud_efficiency`、`cloud_ssd`、`cloud_essd`，默认 `cloud_ssd`；`SystemDiskSize` 为 40–500 GB，默认 40。`SystemDiskLevel` 用于 ESSD 系统盘性能等级，`PL0` 只是资料展示的常见示例，完整等级查目标 schema。

## 选择计费、抢占与弹性

`EcsChargeType` 的常见规范写法是 `PostPaid`（按量付费）和 `PrePaid`（包年包月）；schema 还接受别名及大小写形式，这两个常见示例不是完整 `AllowedValues`。

- 选择 `PrePaid` 时必须指定 `Period`，并结合 `PeriodUnit` 核对购买时长。离线描述文本提到 `Hour`，结构化 `AllowedValues` 却是 `Week`、`Month`、`Year`，默认 `Month`；校验采用目标 schema 的枚举，不把 `Hour` 当作已验证取值。各单位的 `Period` 完整组合查当前定义。
- 需要自动续费时显式设置 `AutoRenew: true`，`AutoRenewPeriod` 仅在该开关为 `true` 时生效。资料对预付费默认续费行为与 `AutoRenew` 默认 `false` 的描述不一致，不要依赖隐式续费。
- `ComputeSpotStrategy` 支持 `NoSpot`、`SpotWithPriceLimit`、`SpotAsPriceGo`。`ComputeSpotPriceLimit` 是计算节点每小时最高价字符串，最多三位小数；其精确生效条件应与所选策略一起查当前定义。
- `IsComputeEss` 控制计算节点自动伸缩，默认 `false`；`ComputeEnableHt` 控制超线程。是否启用取决于作业并行模型和实例支持，不应仅为补全属性而开启，也不能因此省略基础计算节点规格等必填项。

## 决定共享存储与作业输入

E-HPC 使用 NAS 为集群节点提供共享文件路径，`VolumeType` 仅支持 NAS。新建还是复用文件系统会改变挂载输入：

- 离线摘要说明，不指定 `VolumeId` 时默认创建 Performance 型 NAS 文件系统，此时 `VolumeMountpoint` 可省略。复用已有文件系统时，应按当前 `VolumeId`、`VolumeMountpoint` 配套规则选择挂载点，不能沿用自动创建场景的留空判断。
- `VolumeProtocol` 支持 `nfs`、`smb`，默认 `nfs`。`RemoteDirectory` 是共享存储远程目录，最终路径由挂载点与远程目录组合；需要精确格式时查当前文档。`AdditionalVolumes` 用于附加 NAS，最多 10 项，列表结构查 schema。
- `InputFileUrl` 可指向已上传到 OSS 的作业文件；它与 NAS 的节点共享路径用途不同，不能互相替代，仅在需要该作业输入时设置。

## 输出与易错边界

`Fn::GetAtt` 可获取 `ClusterId`、`Name`、`SecurityGroupId`、`EcsInfo`。其中 `ClusterId` 是同栈用户资源和节点数据源的依赖输入；`EcsInfo` 描述集群组件的 ECS 信息，访问内部字段前核对官方返回值结构。离线资料未明确集群资源的 `Ref` 返回语义，需要该引用时查询目标 schema，不凭 `ClusterId` 属性名猜测。

`Description` 不能以 `http://` 或 `https://` 开头；离线 schema 的长度为 2–256，当前官方资源页为 2–128，边界长度应按目标 schema 处理。`AdditionalVolumes`、`Application`、`PostInstallScript`、`RamNodeTypes` 等嵌套结构未在摘要中展开，不得猜写。

独立模板校验仍应检查 JSON、资源 schema 和引用，但离线通过不代表 NAS 挂载、镜像支持、库存、权限或运行时健康已经验证。
