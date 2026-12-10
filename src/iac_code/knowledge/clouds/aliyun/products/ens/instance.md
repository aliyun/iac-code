# ENS 实例创建与查询

返回[边缘节点服务 ENS 产品参考](knowledge://clouds/aliyun/products/ens/ens.md)。

## 何时采用

- `ALIYUN::ENS::Instance` 用于在指定 ENS 节点创建实例，适合当前栈需要拥有实例生命周期、交付实例 ID 或后续引用实例输出的场景。创建前先确认 `EnsRegionId`、`ImageId`、`InstanceType` 在目标节点可用，并确定磁盘、数量与预付费时长。
- `DATASOURCE::ENS::Instance` 用于按 `InstanceId` 查询单个已存在实例，只读、不创建资源。适合把既有实例的镜像、网络、磁盘等属性输出给同栈资源或在 `Outputs` 中披露。
- 不要用数据源“等待”或替代实例创建，也不要为了查询既有实例而重复创建 `ALIYUN::ENS::Instance`。新建实例后如需同栈查询，可引用实例资源的 `InstanceId` 输出作为数据源输入。

## 新建、复用与依赖

- 新建实例：声明 `ALIYUN::ENS::Instance`，由栈管理生命周期；后续引用使用该类型官方输出清单中的属性，例如 `InstanceId`、`ImageId`。
- 复用既有实例：只声明 `DATASOURCE::ENS::Instance`，`InstanceId` 来自已声明参数或字面量，不要重建实例。
- 同栈创建后查询：数据源的 `InstanceId` 可用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 获取。`Ref` 对实例资源的返回值未被官方摘录覆盖；需要实例 ID 作为值时优先使用 `InstanceId` 输出，不要假定 `Ref` 返回 ID。
- `VSwitchId` 表示接入已有交换机的 ID。若网络侧资源由同栈创建，引用前先核对对应 ROS 类型的官方输出与适用字段，不要把网络 ID、交换机 ID 或实例 ID 混用。

## ALIYUN::ENS::Instance 关键约束

依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-instance#concept-1917821)：

- 必填输入为 `DataDiskSize`、`EnsRegionId`、`ImageId`、`InstanceType`、`Period`、`Quantity`、`SystemDiskSize`。`DataDiskSize` 与 `SystemDiskSize` 是两个独立字段，不能互相替代或省略。
- `Period` 为预付费时长，单位月，官方摘录给出 1–9 或 12，默认值 1；它是必填属性，不能因默认值而省略。`PaymentType` 官方摘要仅支持 `Subscription`，需要固定预付费语义时应显式写入。
- `DataDiskSize` 官方摘要在该字段条目下给出 20–500 GB 及“使用自定义镜像时磁盘须大于镜像”的提示，但描述原文写作 system disk，语义疑似错位；不要把该范围或镜像比较条件自行转挂到 `SystemDiskSize`。`SystemDiskSize` 的完整范围未被摘要覆盖，使用前查官方 schema。
- `AutoRenew` 是字符串 `"True"` / `"False"`，不是布尔值；`AutoRenewPeriod` 官方摘要列出常见取值 1、2、3、6、12，默认 1，完整生效条件与校验规则以官方 schema 为准。`Period` 与 `AutoRenewPeriod` 的取值集合不同，不能互相替代。
- `InternetChargeType` 常见取值为 `95BandwidthByMonth`、`PayByBandwidth4thMonth`；`IpType` 常见取值为 `ipv4`、`ipv6`、`ipv4Andipv6`，默认 `ipv4`。这些取值影响计费与网络能力，完整枚举以官方 schema 为准。
- `Password` 须至少包含特殊字符、小写字母、大写字母、数字中的 3 类；它不在可引用输出中，不能通过 `Fn::GetAtt` 取回。
- `UserData` 官方摘要给出 1–16KB 字符，并要求不做 base64 预编码；后续编码语义被截断，需要传 base64 内容时先查官方 schema，不要从 ENS OpenAPI 的编码要求推断 ROS 层级。
- `UniqueSuffix` 为 boolean，只影响 `HostName` 与 `InstanceName` 的后缀行为，不改变 ROS 逻辑 ID 或引用目标。

官方摘录的可引用输出包括：`AutoRenew`、`AutoRenewPeriod`、`DataDiskSize`、`EnsRegionId`、`HostName`、`ImageId`、`InstanceId`、`InstanceName`、`InstanceType`、`InternetChargeType`、`IpType`、`KeyPairName`、`PaymentType`、`Period`、`PrivateIpAddress`、`PrivateIps`、`PublicIps`、`Quantity`、`SystemDiskSize`、`UniqueSuffix`、`UserData`、`VSwitchId`。

## DATASOURCE::ENS::Instance 关键约束

依据[官方数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instance)：

- `InstanceId` 为必填 string，指定待查询实例。
- `RefreshOptions` 为可选 string，官方 AllowedValues 为 `Always`、`Never`；`Never` 表示栈更新时不刷新该数据源。`Always` 的完整行为与默认值未被摘要覆盖，需要时查官方 schema。
- 可引用输出包括：`DataDisk`、`EnsRegionId`、`HostName`、`ImageId`、`InstanceId`、`InstanceName`、`InstanceType`、`InternetMaxBandwidthOut`、`NetworkId`、`PaymentType`、`PrivateIpAddress`、`SecurityId`、`SystemDisk`、`VSwitchId`。
- `DataDisk`、`SystemDisk` 是复合输出，官方摘要未给出子字段路径；不要凭字段名或 API/SDK 参数推断 ROS 层级，引用前核对完整属性路径。

## 易错边界

- 输出集合不能混用：`PrivateIps`、`PublicIps`、`UserData`、`Period`、`Quantity` 属于实例资源；`NetworkId`、`SecurityId`、`InternetMaxBandwidthOut`、`DataDisk`、`SystemDisk` 属于实例数据源。
- `InternetChargeType` 是实例输入属性；`InternetMaxBandwidthOut` 是数据源输出，不能把后者当作实例输入或输出。
- `InstanceId`、`PrivateIps`、`PublicIps` 是实例输出属性，不是实例输入 `Properties`；列表输出的内部结构未被摘要展开，引用子字段前先查官方 schema。
- 实例输入是 `PrivateIpAddress`，实例输出另有 `PrivateIps`、`PublicIps`；字段名相近但用途不同。
