# 创建 ENS 实例

返回产品入口：[边缘节点服务 ENS](knowledge://clouds/aliyun/products/ens/ens.md)。字段完整定义见 [ALIYUN::ENS::Instance 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-instance#concept-1917821)。下文区分「官方资源页」与「GetResourceType 属性摘要」两处来源，不一致时以官方资源页为准并标注。

## 何时采用

需要在边缘节点新建预付费计算实例，且调用方能提供节点、镜像、规格、磁盘、时长与数量。只读取已有实例配置时改用[查询已有 ENS 实例](knowledge://clouds/aliyun/products/ens/instance-query.md)，不要用创建资源去「获取」实例。

## 必须先定下来的输入

7 个属性必填并显式写在 `Properties` 下：`EnsRegionId`、`ImageId`、`InstanceType`、`SystemDiskSize`、`DataDiskSize`、`Period`、`Quantity`；integer 属性配 `Number` 参数，string 属性配 `String` 参数。

- **节点与规格**：`EnsRegionId` 是 ENS 节点 ID，不是 `RegionId`。官方集成示例中的常见取值形如 `cn-chengdu-telecom-3`、规格 `ens.sn1.stiny`，只是示例而非可用清单；规格详情见官方[使用限制](https://help.aliyun.com/document_detail/66124.html#concept-1828714)，实际节点、规格与镜像须按目标账号核对（[集成示例](https://help.aliyun.com/zh/ens/developer-reference/resource-orchestration-ros-integration-example)）。
- **两块磁盘各自独立**：官方资源页给出 `SystemDiskSize` 为系统盘、取值须是 10 的倍数、最小 20 GiB，且系统盘大小须大于镜像大小；`DataDiskSize` 为数据盘、20–500 GiB。GetResourceType 英文摘要把 `DataDiskSize` 的描述写作 "Disk size of the system disk"（文案错位），不要据此把数据盘范围转挂到 `SystemDiskSize`。两个字段都必填，不能互相替代。
- **时长与数量**：`Period` 单位月，取值 1–9 或 12（不含 10、11），官方默认 1，但它是必填属性，须显式写入。`Quantity` 为创建数量，官方未给出范围，需要时查 schema。

## 计费与续费

- `PaymentType` 只支持 `Subscription`（预付费），按量付费需求无法满足。
- `InternetChargeType`（带宽计费）：官方资源页说明第一次创建实例资源时该参数必须指定，已有实例资源时默认沿用已存在的计费方式，并给出 `BandwidthByDay`（日峰值带宽）、`95BandwidthByMonth`（月 95 峰值带宽）；GetResourceType 摘要另列 `PayByBandwidth4thMonth`。两处取值不一致，这些都只是常见示例，完整定义以官方资源页或 schema 为准，不要写成校验白名单。
- `AutoRenew` 是字符串 `"True"` / `"False"`（默认 `"False"`），不是布尔；官方资源页明确 `AutoRenew` 取 `True` 时必须指定 `AutoRenewPeriod`。`AutoRenewPeriod` 单位月：官方资源页写取值范围 1~12，GetResourceType 摘要描述列举 1、2、3、6、12（默认 1），两处不一致，取值前按目标 schema 核实。`Period` 与 `AutoRenewPeriod` 是不同字段、枚举不同；boolean 的是 `UniqueSuffix`，不是 `AutoRenew`。

## 网络接入与私网 IP

- `VSwitchId` 接入已有交换机；同栈新建交换机用 `ALIYUN::ENS::VSwitch`（必填 `CidrBlock`、`NetworkId`、`EnsRegionId`，输出 `VSwitchId`，三属性均不允许更新）。其 `CidrBlock` 掩码 16–29 位、必须属于所属网络的网段，且不能与当前网络的路由条目目标网段相同（可以是其子网段）；网络本体约束见[绑定网络 ACL 到 ENS 网络](knowledge://clouds/aliyun/products/ens/network-acl-binding.md)（[VSwitch 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-vswitch)）。
- 官方资源页约束：指定 `PrivateIpAddress` 时必须同时指定 `VSwitchId`。官方数据源页的示例说明还提到指定私网 IP 时实例数量只能为 1（API 侧描述），批量创建时不要同时指定私网 IP；精确约束以官方 schema 为准（[数据源官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instance)）。
- `IpType` 常见取值 `ipv4`（官方默认）、`ipv6`、`ipv4Andipv6`，完整定义以官方资源页为准。输入属性是 `PrivateIpAddress`，输出另有 `PrivateIps`、`PublicIps`，不要混淆。

## 登录、初始化与批量命名

- `Password` 长度 8–30 字符，须同时包含大写字母、小写字母、数字、特殊符号中的 3 类（支持的特殊字符集合见官方资源页）；`Password` 不在输出清单，不能用 `Fn::GetAtt` 取回。也可用 `KeyPairName` 指定 SSH 密钥对。
- `UserData`：GetResourceType 摘要给出 1–16KB 字符且要求不做 base64 预编码（后续描述截断），官方资源页该属性约束栏写「无」；需要传 base64 内容或精确长度限制时先查 schema，不要臆断。
- `InstanceName`、`HostName` 配合 boolean 的 `UniqueSuffix` 自动追加有序后缀，官方资源页说明后缀从 001 递增、最大不超过 999；只影响主机名与实例名，不改变 ROS 逻辑 ID。
- 可选能力按需启用，不主动补齐默认值；调用方明确指定或必填的属性即使等于服务默认值也须显式写入。

## 可引用输出与变更边界

`Fn::GetAtt` 可用：AutoRenew、AutoRenewPeriod、DataDiskSize、EnsRegionId、HostName、ImageId、InstanceId、InstanceName、InstanceType、InternetChargeType、IpType、KeyPairName、PaymentType、Period、PrivateIpAddress、PrivateIps、PublicIps、Quantity、SystemDiskSize、UniqueSuffix、UserData、VSwitchId。

- `InstanceId` 可直接传给数据源的 `InstanceId`；`InstanceId`、`PrivateIps`、`PublicIps` 只是输出，不是输入属性。`PrivateIps`、`PublicIps` 的内部结构未展开，引用子字段前先查 schema 确认完整路径，区分 `Properties`、配置对象与列表项。
- `InternetMaxBandwidthOut` 不在本类型的输入或输出清单中，它是数据源输出；输入侧的带宽字段是 `InternetChargeType`。
- `Ref` 本资源的返回值未被官方摘要覆盖，需要当作值使用时先查 schema，不要假定返回 `InstanceId`。
- 官方属性表把 `EnsRegionId`、`ImageId`、`InstanceType`、`Period`、`Quantity`、`SystemDiskSize`、`DataDiskSize`、`Password`、`AutoRenew`、`VSwitchId` 等属性的「允许更新」标为否：改这些配置不能预期原地更新，需按资源替换评估影响；其余属性以官方页为准。

## 最短局部片段

占位符示意，不是完整模板；逻辑 ID 与参数名由调用方指定：

```json
"<实例逻辑ID>": {
  "Type": "ALIYUN::ENS::Instance",
  "Properties": {
    "EnsRegionId": {"Ref": "<节点String参数>"},
    "ImageId": {"Ref": "<镜像String参数>"},
    "InstanceType": {"Ref": "<规格String参数>"},
    "SystemDiskSize": {"Ref": "<系统盘Number参数>"},
    "DataDiskSize": {"Ref": "<数据盘Number参数>"},
    "Period": {"Ref": "<时长Number参数>"},
    "Quantity": {"Ref": "<数量Number参数>"}
  }
}
```

## 容易踩的坑

- `Period` 写成 10、11，或把 `AutoRenewPeriod` 的取值套到 `Period` 上。
- `AutoRenew` 写成布尔、`UniqueSuffix` 写成字符串。
- 只写 `SystemDiskSize` 或只写 `DataDiskSize`，漏掉另一个必填字段；或把数据盘范围当成系统盘范围。
- 指定 `PrivateIpAddress` 却漏掉 `VSwitchId`。
- 期望 `Fn::GetAtt` 取回 `Password` 或 `InternetMaxBandwidthOut`。
