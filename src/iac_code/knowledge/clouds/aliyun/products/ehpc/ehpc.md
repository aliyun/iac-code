# 弹性高性能计算（E-HPC）ROS 参考

本页地址：`knowledge://clouds/aliyun/products/ehpc/ehpc.md`。本页面向阿里云 ROS 原生模板中 E-HPC 资源的编写与离线校验，覆盖集群资源 `ALIYUN::EHPC::Cluster` 与节点数据源 `DATASOURCE::EHPC::Nodes`。字段依据为离线官方 GetResourceType 属性摘要与官方资源文档（来源见文末）；摘要被截断或存在版本差异的字段，使用前应查询目标官方 schema（ROS `GetResourceType` 或对应官方文档），无法确认时在交付说明中如实注明，不得臆造。本页仅覆盖模板生成与离线校验，不构成对云端库存、权限、部署结果或运行时健康的验证。通用 ROS 语法（Conditions、内建函数、Outputs 规范）见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 导航

- 资源概览与依赖关系
- 集群资源 ALIYUN::EHPC::Cluster：必填属性、常用可选能力、输出属性
- 节点数据源 DATASOURCE::EHPC::Nodes：查询属性、输出与依赖
- 典型场景：创建集群并查询其节点
- 条件创建（ROS 通用机制）
- 通用编写与引用规则
- 查询顺序与重试指引
- 易错差异与必要校验
- 官方来源

## 资源概览与依赖关系

| 类型 | 种类 | 用途 | 必填属性 | 输出属性 |
| --- | --- | --- | --- | --- |
| `ALIYUN::EHPC::Cluster` | 资源 | 创建 E-HPC 集群（产品仅支持 VPC 网络） | `Name`、`VSwitchId`、`EcsOrderLoginCount`、`EcsOrderLoginInstanceType`、`EcsOrderManagerInstanceType`、`EcsOrderComputeCount`、`EcsOrderComputeInstanceType` | `ClusterId`、`EcsInfo`、`Name`、`SecurityGroupId` |
| `DATASOURCE::EHPC::Nodes` | 数据源 | 只读查询集群节点，不创建节点 | `ClusterId` | `NodeIds`、`Nodes` |

数据源 `ClusterId` 经 `Fn::GetAtt` 引用集群资源的输出属性时即建立隐式依赖，ROS 保证先创建集群再查询节点，无需额外 `DependsOn`；查询已有集群时，`ClusterId` 可引用调用方提供的 String 参数，无需声明集群资源。

## 集群资源 ALIYUN::EHPC::Cluster

### 必填属性

以下字段均为资源 `Properties` 下的直接属性：

| 属性 | 类型 | 经核实的约束 |
| --- | --- | --- |
| `Name` | string | 集群名称，2–64 字符，仅允许中文、字母、数字、短划线（-）、下划线（_）；CustomConstraint 为 `ehpc.name`；摘要提示须以字母开头但文本截断，完整首字符规则以官方 schema 为准 |
| `VSwitchId` | string | VPC 交换机 ID；产品当前仅支持 VPC 网络 |
| `EcsOrderLoginCount` | integer | 登录节点数量，固定为 1（Min=1，Max=1） |
| `EcsOrderLoginInstanceType` | string | 登录节点实例规格 |
| `EcsOrderManagerInstanceType` | string | 管控节点实例规格 |
| `EcsOrderComputeCount` | integer | 计算节点数量，范围 0–99 |
| `EcsOrderComputeInstanceType` | string | 计算节点实例规格 |

### 常用可选能力与启用条件

生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；下列可选能力仅在用户要求或满足启用条件时写入。以下均为 `Properties` 顶层字段；标注“摘要截断”的字段使用前应查询官方 schema 或文档确认。

- 计费与续费：`EcsChargeType` 规范取值 `PostPaid`（按量付费）/`PrePaid`（包年包月），schema AllowedValues 另接受 `PayAsYouGo`、`Subscription` 等大小写/别名写法，生成模板优先用规范值；官方描述称选 `PrePaid` 时默认开启自动续费，而 `AutoRenew` 默认值为 `false`，两处描述不一致，需要自动续费时应显式设置。`PrePaid` 需配套 `Period`（购买时长，合法取值随 `PeriodUnit` 变化，摘要截断）与 `PeriodUnit`（AllowedValues 为 `Week`/`Month`/`Year`，默认 `Month`；描述文本与枚举不一致，见易错差异）；`AutoRenew`（boolean，默认 `false`）；`AutoRenewPeriod` 仅在 `AutoRenew` 为 `true` 时生效。
- 部署与高可用：`DeployMode` 已知枚举含 `Standard`（账号节点、调度节点、登录节点与多个计算节点），完整枚举摘要截断；`HaEnable`（boolean）高可用开关；`EcsOrderManagerCount`（integer）管控节点数量可为 1、2，完整取值以官方 schema 为准；`RamNodeTypes`（list，最多 4 项）绑定 RAM 角色的节点类型，取值与 `DeployMode` 相关（如 `Standard` 模式），完整组合规则摘要截断；`SccClusterId` 指定时该 SCC 实例移入新 SCC 集群；`ResourceGroupId`（可用 `ListResourceGroups` 查询）；`RamRoleName`（RAM 角色名，可用 RAM `ListRoles` 查询）。
- 调度与软件：`SchedulerType`（`pbs`/`slurm`/`opengridscheduler`/`deadline`，默认 `pbs`）；`AccountType` 域账号服务类型（`nis`/`ldap`，默认 `nis`）；`JobQueue` 计算节点加入的队列；`Application`（list，最多 10 项）应用软件标签 `SoftwareTag` 列表，可用 `ListSoftwares` 查询；`PostInstallScript`（list，最多 16 项）安装后脚本；`EhpcVersion`/`ClientVersion` 默认最新版本，`ClientVersion` 可用 `ListCurrentClientVersion` 查询。
- 镜像与系统盘：`ImageId`（可用 `ListImages`/`ListCustomImages` 查询）、`ImageOwnerAlias`（`system`/`self`/`others`/`marketplace`）、`OsTag`（可用 `ListImages` 查询）；`SystemDiskType`（`cloud_efficiency`/`cloud_ssd`/`cloud_essd`，默认 `cloud_ssd`）、`SystemDiskSize`（40–500 GB，默认 40）、`SystemDiskLevel`（ESSD 系统盘性能等级，已知含 `PL0`，完整枚举查询官方 schema）。
- 抢占与弹性：`ComputeSpotStrategy`（`NoSpot`/`SpotWithPriceLimit`/`SpotAsPriceGo`）；`ComputeSpotPriceLimit`（string，计算节点每小时最高价，最多 3 位小数，与抢占策略配合使用，生效条件摘要截断）；`ComputeEnableHt`（boolean）计算节点超线程开关；`IsComputeEss`（boolean，默认 `false`）计算节点自动伸缩开关。
- 共享存储（NAS）：`VolumeType` 仅支持 NAS 文件存储；`VolumeId` 留空时默认创建 Performance 型 NAS 文件系统，此时 `VolumeMountpoint` 可留空；指定已有文件系统时需配套挂载目标（完整规则以官方文档为准）；`VolumeProtocol`（`nfs`/`smb`，默认 `nfs`）；`AdditionalVolumes`（list，最多 10 项）附加 NAS 信息；`RemoteDirectory` 挂载的远程目录，最终挂载路径由 NAS 挂载点与远程目录组合而成（形如 `NasMountpoint:/RemoteDirectory`）。
- 网络与访问：`VpcId`、`ZoneId`；使用已有安全组填 `SecurityGroupId`，或用 `SecurityGroupName` 新建安全组（应用默认策略），按场景二选一；`WithoutElasticIp`（boolean，默认 `false`）涉及登录节点弹性公网 IP（EIP）的使用，字段名与描述语义存在歧义，以官方文档为准；`NetworkInterfaceTrafficMode`（`Standard` 为 TCP 通信模式，`HighPerformance` 的说明摘要截断，语义与启用条件查官方文档）；`KeyPairName` 密钥对名称；`Password` 登录节点 root 密码，8–30 字符且至少包含三类字符（完整字符类别摘要截断，以官方文档为准）。
- 其他：`RemoteVisEnable`（boolean，默认 `false`）VNC 开关；`InputFileUrl` 上传到 OSS 的作业文件 URL；`Description` 2–256 字符，不能以 `http://` 或 `https://` 开头。
- 列表/嵌套字段（如 `AdditionalVolumes`、`Application`、`PostInstallScript`、`RamNodeTypes`）的子字段结构未在离线摘要中给出，以官方 schema 为准，不得凭字段名或 API/SDK 参数推断 ROS 层级。

### 输出属性

`Fn::GetAtt` 可获取：`ClusterId`（集群 ID，常用作数据源依赖输入或模板输出）、`Name`（集群名称）、`SecurityGroupId`（安全组 ID）、`EcsInfo`（ECS 信息，内部结构未在离线摘要中给出，使用前查询官方 schema）。离线资料未覆盖该资源 `Ref` 的返回值，需要时查询官方 schema，不得凭属性名推断。

## 节点数据源 DATASOURCE::EHPC::Nodes

### 查询属性

只读查询指定 E-HPC 集群的节点。以下字段均为数据源 `Properties` 下的直接属性，不是嵌套配置对象：

- 必填：`ClusterId`（string），目标集群 ID。
- 可选过滤：`Role`（节点类型：`Manager` 管控节点、`Login` 登录节点、`Compute` 计算节点）；`HostName`（节点名模糊查询，支持 MySQL 正则）；`HostNamePrefix`/`HostNameSuffix`（按主机名前缀/后缀过滤）；`PrivateIpAddress`（节点私网 IP）。
- `RefreshOptions`：栈更新时数据源资源的刷新策略，枚举 `Always`/`Never`（`Never` 表示栈更新时不刷新该数据源）。

### 输出与对集群资源的依赖

- 输出属性（`Fn::GetAtt` 可取）：`NodeIds`（节点 ID 列表）、`Nodes`（节点详情列表）。列表项内部字段未在离线摘要中给出，需要引用具体子字段时先查官方 schema 或文档，不得凭 API/SDK 返回参数推断 ROS 层级。
- 查询同模板创建的集群：`ClusterId` 写 `{"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}`，引用集群资源的输出属性并建立隐式依赖。
- 查询已有集群：`ClusterId` 写 `{"Ref": "<集群ID参数名>"}`，由调用方经 String 参数传入集群 ID。

## 典型场景：创建集群并查询其节点

先声明 `ALIYUN::EHPC::Cluster`（补齐上文全部必填属性），再声明 `DATASOURCE::EHPC::Nodes` 并将 `ClusterId` 指向该集群，最后输出 `NodeIds`。最短局部示例（占位符须替换为用户指定的逻辑 ID 与参数名，非完整模板；参数值由调用方提供，计数参数为 `Number` 类型，`EcsOrderLoginCount` 对应取值必须为 1，`EcsOrderComputeCount` 须在 0–99 内）：

```json
{
  "Resources": {
    "<集群逻辑ID>": {
      "Type": "ALIYUN::EHPC::Cluster",
      "Properties": {
        "Name": {"Ref": "<名称参数>"},
        "VSwitchId": {"Ref": "<交换机参数>"},
        "EcsOrderComputeCount": {"Ref": "<计算节点数参数>"},
        "EcsOrderComputeInstanceType": {"Ref": "<计算节点规格参数>"},
        "EcsOrderLoginCount": {"Ref": "<登录节点数参数>"},
        "EcsOrderLoginInstanceType": {"Ref": "<登录节点规格参数>"},
        "EcsOrderManagerInstanceType": {"Ref": "<管控节点规格参数>"}
      }
    },
    "<节点数据源逻辑ID>": {
      "Type": "DATASOURCE::EHPC::Nodes",
      "Properties": {
        "ClusterId": {"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}
      }
    }
  },
  "Outputs": {
    "<节点ID输出名>": {
      "Value": {"Fn::GetAtt": ["<节点数据源逻辑ID>", "NodeIds"]}
    }
  }
}
```

示例仅演示结构与依赖关系；实例规格、节点数量、镜像等取值须按用户要求与官方约束确定，必填属性缺一不可。仅查询已有集群时，省略集群资源，数据源 `ClusterId` 改用 `Ref` 引用参数。

## 条件创建（ROS 通用机制）

需要按环境选择是否创建或查询资源时，用 `Conditions` + `Fn::Equals` 定义条件（比较参数引用与期望取值），受控资源与引用该资源的输出设置相同 `Condition`。这是 ROS 通用机制，不是 E-HPC 的产品特有限制；条件名与取值按用户要求命名，写法详见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 通用编写与引用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 应逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。不固化具体场景 ID 不代表可以忽略当前用户的命名要求。
- `Ref` 的合法目标：已声明资源、已声明参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法属性；不能把参数或伪参数作为被取属性的资源。两条规则分别核对，不得合并为同一组合法目标。
- 属性补齐边界：仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；用户明确指定的模式、版本、规格即使等于服务默认值，也要显式写入对应 ROS 属性；每个资源显式给出 `Properties`。
- 参数引用与元数据：integer 属性可引用 `Number` 类型参数，string 属性引用 `String` 类型参数；`AssociationProperty`、`AssociationPropertyMetadata` 等参数元数据位于 `Parameters` 下对应参数的定义内，只按用户或任务明确指定的字段和值填写。
- 层级核对：嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 资源范围：本页的资源类型约束只适用于涉及的目标资源，不据此删除模板中既有的非目标资源。
- 未确认字段：任务必需但未确认的字段应查询目标官方 schema（`GetResourceType` 或官方资源文档）；仍无法确认时在交付说明中注明，不臆造取值。

## 查询顺序与重试指引

1. 先读本页与本地知识库，获取已核实的必填字段、枚举、范围与依赖关系。
2. 字段需要核实或本页未覆盖时，调用 ROS `GetResourceType` 元数据核对目标资源 schema。
3. 元数据不可用或描述冲突时，对照官方文档（文末 URL）；来源 URL 仅记录出处，无需联网抓取。

重试与降级：

- `GetResourceType` 临时不可用：短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，不得据此认定 API 不受支持或字段不存在。
- 文档搜索出现网络/DNS 失败（如域名解析失败）属临时环境问题：不要反复重试，改用随附离线官方知识与仓库代码证据，并明确标注无法确认的字段，不得因此臆造。
- 官方描述文本与 schema 约束冲突（如 `PeriodUnit`）时，以 schema AllowedValues 为准并说明差异。

## 易错差异

- `EcsOrderLoginCount` 固定为 1，不是自由范围；`EcsOrderComputeCount` 才是 0–99。
- `PeriodUnit` 的文字描述提到 `Hour`，但 AllowedValues 为 `Week`/`Month`/`Year`（默认 `Month`）；以 AllowedValues 为准，`Hour` 不在枚举内。`Period` 的合法取值随 `PeriodUnit` 变化，完整组合以官方文档为准。
- `EcsChargeType` 选 `PrePaid` 时官方描述称默认开启自动续费，而 `AutoRenew` 默认 `false`，两处描述不一致；需要自动续费时显式设置 `AutoRenew`（及 `AutoRenewPeriod`）。
- `SecurityGroupId` 与 `SecurityGroupName` 分别对应“已有安全组”和“新建安全组”两种场景，按场景二选一，不要同时随意填写。
- `Name` 有字符集与首字符限制（`ehpc.name`），离线校验时应检查。
- `WithoutElasticIp` 字段名与官方描述语义存在歧义，具体语义以官方文档为准。
- `DATASOURCE::EHPC::Nodes` 只读，不产生节点；其 `ClusterId` 必须指向真实集群（同模板资源输出或调用方提供的已有集群 ID）。

## 必要校验（离线）

- 模板 JSON 可解析（如 python3 `json.load`）；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源类型拼写正确。
- `ALIYUN::EHPC::Cluster` 的 7 个必填属性齐全；数据源 `ClusterId` 正确引用集群输出或参数。
- 枚举、范围、长度与 schema 一致：`EcsOrderComputeCount` 0–99、`EcsOrderLoginCount` 为 1、`Name` 2–64 及命名约束；条件生效字段（如 `AutoRenewPeriod`）满足启用条件。
- 引用合法性：`Ref` 指向已声明资源/参数/支持的伪参数；`Fn::GetAtt` 指向已声明资源的合法输出属性（如 `ClusterId`、`NodeIds`）；用户指定的逻辑 ID、参数名、属性引用与要求保留的内容逐项回读核对，逐字一致。
- 条件一致性：带 `Condition` 的资源，引用它的输出也带相同 `Condition`；`Fn::Equals` 比较的取值与参数 `AllowedValues`（如已声明）对应。
- 以上仅为模板编写与离线校验，不宣称库存、权限、云端部署或运行时健康已验证。

## 官方来源

- `ALIYUN::EHPC::Cluster` 官方资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604
- `DATASOURCE::EHPC::Nodes` 官方数据源文档：https://help.aliyun.com/zh/ros/developer-reference/datasource-ehpc-nodes#concept-a5e8377
- 字段类型、必填性、枚举与范围来自离线官方 GetResourceType 属性摘要；摘要截断或涉及版本差异时，以上述官方页面或目标 schema 为准。