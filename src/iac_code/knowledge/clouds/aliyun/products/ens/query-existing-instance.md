# 查询与复用已有 ENS 实例

本页说明用 `DATASOURCE::ENS::Instance` 读取已有实例时的取舍、依赖与易错点，字段完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instance)；截断描述以该 schema 或 `GetResourceType` 查询结果为准。

## 何时采用

- 实例已在栈外存在，只需要它的镜像、规格、网络或磁盘信息供其他资源或 `Outputs` 使用；数据源只读，不创建、不修改实例，不能用它替代容量供给。
- 同栈刚创建的实例也要读取数据源独有输出时，才在实例资源之外追加数据源；否则直接引用实例资源输出。
- 需要新建算力时用 `ALIYUN::ENS::Instance`，配置约束见[新建 ENS 实例](knowledge://clouds/aliyun/products/ens/create-instance.md)。

## 依赖什么

- 唯一必填输入是 `InstanceId`（string），指向单个已存在实例；来源为已声明参数、字面量，或同栈实例资源的 `InstanceId` 输出。
- 同栈回读刚创建的实例时，最短局部片段（逻辑 ID 由调用方指定）：

```json
"InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
```

- 引用自动建立依赖，无需额外的依赖声明。不要用 `Ref` 指向 `ALIYUN::ENS::Instance` 来取实例 ID：该类型的 `Ref` 返回值未被离线摘要覆盖，不得假定返回 `InstanceId`，确需使用先查[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-instance#concept-1917821)确认。

## 刷新策略

- `RefreshOptions`（可选）：schema AllowedValues 为 `Always`、`Never`，控制栈更新时该数据源的刷新策略。`Never` 表示栈更新时不刷新，适合希望查询结果在更新间保持稳定的场景；需要读取实例变更后的最新状态时不要选 `Never`。摘录对 `Always` 的行为与默认值描述截断，以官方 schema 为准，对更新敏感的场景先核实再选择。

## 条件化复用

- 用条件开关决定是否查询或新建时，条件在 `Conditions` 中定义并挂到资源的 `Condition`；引用该资源输出的 `Outputs` 与下游资源挂同一条件，避免条件不成立时引用悬空。
- 条件名、参数名与比较取值由调用方指定，本页不固定命名。

## 可引用的输出与易错边界

`Fn::GetAtt` 可用属性：DataDisk、EnsRegionId、HostName、ImageId、InstanceId、InstanceName、InstanceType、InternetMaxBandwidthOut、NetworkId、PaymentType、PrivateIpAddress、SecurityId、SystemDisk、VSwitchId。

- `DataDisk`、`SystemDisk` 是复合输出，摘要未给出子字段路径；不得凭字段名或 API/SDK 参数推断 ROS 层级，引用前查官方 schema 确认完整路径，区分 `Properties`、配置对象与列表项。
- 本清单不含 `Status`、`PublicIps`、`PrivateIps`、`Period`、`Quantity`、`UserData`；其中 `PublicIps`、`PrivateIps`、`Period`、`Quantity`、`UserData` 只在 `ALIYUN::ENS::Instance` 的输出清单中，两类清单不得混用，也不要按 API/SDK 返回字段推断数据源输出。
- `InternetMaxBandwidthOut` 是数据源输出，与实例输入属性 `InternetChargeType` 是不同字段，也不在实例资源的输入或输出清单中。
- 数据源输出清单没有 `PrivateIps`/`PublicIps` 地址列表；仅查询模板外实例时无法经数据源取得公网地址列表，需要时查 ENS 官方 API/文档另行获取。
