# 查询已有实例与获取接入点

`DATASOURCE::KAFKA::Instance` 读取单个已有实例的配置、网络位置与接入点。见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)和[复用条件](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)。

## 数据源输入与来源

`InstanceId`（string，必填，允许更新）按实例来源选择接法（占位符替换为实际逻辑 ID 与参数名）：

- 复用栈外实例：只声明数据源，`InstanceId` 由无默认值 String 参数传入（绑定与类型见[外部输入专题](knowledge://clouds/aliyun/products/kafka/kafka-external-input-binding.md)），不依赖模板内的实例资源：

  ```json
  "InstanceId": {"Ref": "<参数名>"}
  ```

- 同栈创建后查询：引用 `ALIYUN::KAFKA::Instance` 的输出，ROS 据此建立“先实例、后查询”的依赖：

  ```json
  "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
  ```

- `RefreshOptions`（String，可选，允许更新）：栈更新时是否重新读取。[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)与 schema AllowedValues 一致，本类型有效值只有 `Always`（栈更新始终刷新）与 `Never`（默认值，栈更新从不刷新）两个，官方 schema 的 `AllowedValues` 即按 `Always`、`Never`（ASCII 升序）排列；参数化沿用这一完整枚举与顺序，不套用其他数据源类型的取值。它只决定是否重新读取，不选择查询目标、不修改实例，换目标与重读的更新判断见下节。

## 栈更新：换查询目标还是重读同一目标

- **更换查询目标**：更新查询标识 `InstanceId`（必填，允许更新）——参数传入时改参数值，引用同栈实例时把 `Fn::GetAtt` 改指新实例输出。目标由 `InstanceId` 选定，`RefreshOptions` 不参与选目标；下游对数据源的 `Fn::GetAtt` 引用仍指向数据源逻辑 ID，不必改写。
- **重读同一目标**：`InstanceId` 不变，仅要求栈更新时重新读取同一实例的当前配置，由 `RefreshOptions` 决定——`Never`（默认）栈更新从不刷新、沿用上次查询快照，`Always` 栈更新始终重读。刷新策略只决定是否重新读取，不修改实例，也不能靠它换目标；`Always` 也只保证每次栈更新时重读，`AllConfig` 等仍是该次读取时刻的快照。
- 控制台改动不会自动同步。需获取最新配置时，发起带 `Always` 的栈更新并核对返回值。
- `Always` 对后续每次栈更新生效。下游须能处理配置、接入点和配额变化。无需持续跟踪时可改回 `Never`，保留上次查询结果。
- **组合边界（改标识＋保留默认 `Never`，需核实）**：官方属性表只分别给出「`InstanceId` 允许更新」与「`Never` 栈更新不刷新」，未说明二者叠加后是否按新标识重读。此组合不得承诺输出已切换到新目标或为最新配置，也不反向断言必留旧快照。落地前这样核实：
  - 用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览本次更新对该数据源的动作，执行后先看 ROS 栈事件，再比对数据源输出 `InstanceId` 是否等于预期的新标识（数据源返回该字段，是切换最直接的证据），随后用 `VpcId`、`AllConfig` 等 `Fn::GetAtt` 实际返回值与新目标在控制台的配置比对，确认读到的是新目标而非旧快照；`AllConfig` 官方描述为「当前配置」，是否最新仍取决于实际重读结果。
  - 若本次更新必须读到新目标或最新配置，显式设 `RefreshOptions: Always`（官方：栈更新始终刷新）触发重读，不依赖默认 `Never`。`InstanceId` 与 `RefreshOptions` 都标注允许更新，可在同一次栈更新里一并改（标识指向新目标、策略设为 `Always`），避开保留默认 `Never` 的未证实组合；但官方未说明同一次更新中新改的刷新策略是否即刻生效，「已改成 `Always`」也不等于「本次输出必然已切换或最新」，仍按上一条以实际返回值核实，不以「参数已改」代替「输出已切换」。

- **下游引用**：检查新实例的账号、地域和查询权限，见[复用条件](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)。网络位置、接入点和配额可能变化。按下游资源各自的更新限制核对更改集，不可更新的属性可能触发[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)，导致物理 ID 变化。
- 两类变更都只作用于查询本身：数据源不创建、不修改、不接管实例，换目标也不迁移、不释放原实例。

## 输出与命名对照

`Fn::GetAtt` 属性名须与所属资源类型的输出列表逐字一致：

- 实例资源输出（[官方返回值表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）：`DomainEndpoint`、`Endpoint`、`InstanceId`、`Name`、`OrderId`、`SaslDomainEndpoint`、`SslDomainEndpoint`、`SslEndpoint`；`Arn` 仅见 GetResourceType 摘要，依赖前以 ROS/GetResourceType 确认。
- 数据源输出（[官方完整定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）：`AllConfig`、`AllowedList`、`CreateTime`、`DeployType`、`DiskSize`、`DiskType`、`DomainEndpoint`、`EipMax`、`EndPoint`、`ExpiredTime`、`InstanceId`、`InstanceName`、`IoMax`、`IoMaxSpec`、`MsgRetain`、`PaymentType`、`ResourceGroupId`、`SaslDomainEndpoint`、`ServiceVersion`、`SpecType`、`SslDomainEndpoint`、`SslEndPoint`、`Tags`、`TopicNumLimit`、`VSwitchId`、`VpcId`、`ZoneId`。
- `DiskSize`/`DiskType`：输出的当前磁盘容量与介质是配置快照，不是当前用量；容量吃紧或介质不符时先读它们分流，见[磁盘排查专题](knowledge://clouds/aliyun/products/kafka/kafka-disk-troubleshooting.md)。

接入点与易错命名差异（按对应资源字段名逐字书写）：

| 含义 | 实例资源 | 数据源 |
| --- | --- | --- |
| 默认接入点 IP | `Endpoint` | `EndPoint`（P 大写） |
| SSL 接入点 IP | `SslEndpoint` | `SslEndPoint`（P 大写） |
| 实例名称 | `Name` | `InstanceName` |
| 付费类型 | 入参 `PayType` | 输出 `PaymentType` |
| Topic 配额 | 入参 `TopicQuota` | 输出 `TopicNumLimit` |

- 域名接入点两类资源同名：默认 `DomainEndpoint`、SASL `SaslDomainEndpoint`、SSL `SslDomainEndpoint`。SASL 的 IP 接入点与 VPC 网络 SASL 接入点不在数据源输出列表内（alikafka [GetInstanceList](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/developer-reference/api-alikafka-2019-09-16-getinstancelist) 有 `SaslEndPoint`、`VpcSaslDomainEndpoint`/`VpcSaslEndPoint`），需要时经 API 或控制台读取，不要对数据源取这些属性。
- `ServiceVersion` 为已部署 Kafka 版本，官方返回值说明列 `0.10.2`、`2.2.0`（非完整枚举）；`AllConfig` 为当前实例配置、`MsgRetain` 为消息保留时长（单位小时，见上方 GetInstanceList 文档），用于核对[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)的初始配置是否生效，迁到新建实例时的逐项核对见[将既有配置迁入新 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-config-migration.md)；控制台升降配或定时弹性后，到实例详情核对实际预留容量，见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- `VpcId`/`VSwitchId`/`ZoneId` 仅在数据源输出中，对实例资源取这些属性无效，也不是实例顶层创建输入（网络配置在 `DeployOption` 子对象内，见部署专题）。把实例所在网络传给其他资源时这样取值：

  ```json
  {"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}
  ```

- `OrderId`（订单 ID）仅在实例资源输出中，数据源侧没有。

## 输入与引用

- 数据源输入只有 `InstanceId` 与 `RefreshOptions`：把 `DeployType`、`DiskType`、`PayType` 等实例创建属性写进数据源 `Properties` 属于误用另一资源的输入，不会生效；输入边界见上。
- 取返回值只认 `Fn::GetAtt` 输出名：官方资料只列数据源的 `Fn::GetAtt` 返回值，未给出其 `Ref` 的返回值（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）；下游要 `VpcId`、`AllConfig` 等具体配置时，用 `Fn::GetAtt` 引用数据源逻辑 ID 与输出名，不用 `Ref` 数据源或输入参数值替代。换查询目标后这些表达式不必改写，变的是读到的值，是否已切换按上方「栈更新」一节核实。
