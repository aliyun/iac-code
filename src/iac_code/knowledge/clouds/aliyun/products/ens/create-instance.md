# 新建 ENS 实例

本页说明用 `ALIYUN::ENS::Instance` 新建边缘实例时的取舍、依赖与易错点，字段完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-instance#concept-1917821)；未覆盖字段、截断描述与版本差异以该 schema 或 `GetResourceType` 查询结果为准，核实入口见[字段核实与查询入口](knowledge://clouds/aliyun/products/ens/field-verification.md)。

## 何时采用

- 业务要在运营商边缘新增算力，实例由本栈创建和回收。
- 只是读取栈外已有实例的信息时，改用[查询与复用已有 ENS 实例](knowledge://clouds/aliyun/products/ens/query-existing-instance.md)，不要用创建资源去接管已有实例。
- 计费只能是预付费：`PaymentType` 仅支持 `Subscription`，与必填的 `Period` 配套；批量交付用 `Quantity`。是否自动续费属于运营决策，`AutoRenew` 默认 `"False"`，不主动开启。

## 依赖什么

创建前必须定下来的必填输入，七项都要显式写入 `Properties`，取值等于服务默认值也不能省略：

- `EnsRegionId`：目标 ENS 区域 ID，字段名不是 `RegionId`；摘要未枚举取值，按 ENS 官方资料核对。
- `InstanceType`：ENS 支持的实例规格，须与目标区域匹配。
- `ImageId`：创建实例所用镜像 ID，须在目标区域可用。
- `SystemDiskSize`：系统盘容量（整数），摘要未给出取值范围。
- `DataDiskSize`（整数）：摘要在该条目下给出 20–500 GB 范围与“使用自定义镜像时磁盘容量须大于镜像”的提示（提示原文截断），但描述原文写作 "Disk size of the system disk"，与字段名不一致，疑似上游文案复用或错位。范围与提示按来源记录在本条目，不要自行转挂到 `SystemDiskSize`；把该范围当硬约束前先经官方 schema 核实。
- `Period`：预付费时长，单位月，取值 1–9 或 12（不含 10、11），官方默认 1；必填，须显式写入。
- `Quantity`：创建实例数量（整数），摘要未给出范围，需要边界时查官方 schema。

`DataDiskSize` 与 `SystemDiskSize` 相互独立，不能互相替代。区域、规格、镜像的可用组合与磁盘范围不在离线摘要内，创建前按 [ENS 官方文档](https://help.aliyun.com/zh/ens/)核对。可选属性按需启用，不主动补齐默认值。

## 计费与续费

- `InternetChargeType`（可选）：带宽计费方式，摘录常见示例为 `95BandwidthByMonth`、`PayByBandwidth4thMonth`，完整取值以官方 schema 为准。
- `AutoRenew`（可选）：是字符串 `"True"`/`"False"`，不是布尔值；官方默认 `"False"`。
- `AutoRenewPeriod`（可选，整数）：摘录常见示例为 1、2、3、6、12，官方默认 1；与 `AutoRenew` 配合使用，生效条件在摘录中描述不完整，以官方 schema 为准。取值集合与 `Period` 不同，两者不要混用。

## 登录与初始化

- `Password`（可选）：至少包含特殊字符、小写字母、大写字母、数字中的 3 类。`Password` 不在输出清单中，创建后不能经 `Fn::GetAtt` 取回，口令的保存与传递须由调用方在模板输出之外自行安排。
- `KeyPairName`（可选）：指定 SSH 密钥对名称，适合免密码登录的自动化场景；与 `Password` 的取舍或共存条件摘要未说明，需要时查官方 schema。
- `UserData`（可选）：长度 1–16KB 字符，摘要要求不做 base64 预编码；涉及 base64 的后续说明截断，需传 base64 内容时先查官方 schema 确认处理方式，不要凭 API/SDK 惯例推断。
- `HostName`、`InstanceName`（可选）：设置主机名与实例名。`UniqueSuffix` 是 boolean（注意与字符串型 `AutoRenew` 区分），为两者自动追加顺序后缀，适合 `Quantity` 大于 1 的批量创建；只影响主机名/实例名，不改变 ROS 逻辑 ID。摘录描述截断，完整语义见官方 schema。

## 网络接入

- `VSwitchId`（可选）：接入已有交换机；需要新建 ENS 网络侧资源时先查官方 ROS 资源目录，离线资料未收录该类资源。
- `PrivateIpAddress`（可选）：指定实例私网 IP；这是输入属性，实例输出中的 `PrivateIps`、`PublicIps` 是另外的字段，不要混淆。
- `IpType`（可选）：摘录常见示例为 `ipv4`、`ipv6`、`ipv4Andipv6`，官方默认 `ipv4`；需要双栈时显式指定。

以上部分取值摘录只是常见示例，不是完整枚举或校验白名单，完整定义以官方资源 schema 为准。

## 可引用的输出与易错边界

`Fn::GetAtt` 可用属性：AutoRenew、AutoRenewPeriod、DataDiskSize、EnsRegionId、HostName、ImageId、InstanceId、InstanceName、InstanceType、InternetChargeType、IpType、KeyPairName、PaymentType、Period、PrivateIpAddress、PrivateIps、PublicIps、Quantity、SystemDiskSize、UniqueSuffix、UserData、VSwitchId。

- `InstanceId`、`ImageId` 是常用引用目标；`InstanceId` 可传给数据源的 `InstanceId` 属性或其他资源。
- `InstanceId`、`PrivateIps`、`PublicIps` 仅作输出，不是输入 `Properties`。
- `PrivateIps`、`PublicIps` 等列表/对象输出的内部结构摘要未展开，引用子字段前先查官方 schema 确认完整属性路径，区分 `Properties`、配置对象与列表项。
- 数据源侧独有的 `NetworkId`、`SecurityId`、`InternetMaxBandwidthOut`、`DataDisk`、`SystemDisk` 不在本清单内；把创建结果交给数据源回读或供其他资源引用的接法见[查询与复用已有 ENS 实例](knowledge://clouds/aliyun/products/ens/query-existing-instance.md)。
