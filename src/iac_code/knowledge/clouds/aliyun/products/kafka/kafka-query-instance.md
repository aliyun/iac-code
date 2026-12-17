# 查询已有实例与获取接入点

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：需要用 `DATASOURCE::KAFKA::Instance` 读取栈外或同栈实例的属性、网络位置与接入点，或模板更新时判断换查询目标/重读同一目标如何生效（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。若只需资源类型、必填 `InstanceId` 与「网络位置只能从数据源读」的选型结论，入口资源条目已给；`VpcId` 等取值片段与完整输出见下文；判断已有实例是否适合复用见[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)。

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

何时采用：模板更新涉及该数据源时——尤其把下游核对对象从一套既有实例换到另一套——先把「允许更新」细分成「更换查询目标」与「重读同一目标」两类，再决定改哪个字段、输出能承诺到什么程度（[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。

判定顺序：先认更新意图（换目标／重读同一目标）→ 再定改哪个字段 → 最后定输出能承诺到什么程度与核实方式；不要从「允许更新」直接跳到「输出已最新」。

- **更换查询目标**：更新查询标识 `InstanceId`（必填，允许更新）——参数传入时改参数值，引用同栈实例时把 `Fn::GetAtt` 改指新实例输出。目标由 `InstanceId` 选定，`RefreshOptions` 不参与选目标；下游对数据源的 `Fn::GetAtt` 引用仍指向数据源逻辑 ID，不必改写。
- **重读同一目标**：`InstanceId` 不变，仅要求栈更新时重新读取同一实例的当前配置，由 `RefreshOptions` 决定——`Never`（默认）栈更新从不刷新、沿用上次查询快照，`Always` 栈更新始终重读。刷新策略只决定是否重新读取，不修改实例，也不能靠它换目标；`Always` 也只保证每次栈更新时重读，`AllConfig` 等仍是该次读取时刻的快照。
- **刷新的作用时点**：官方把 `RefreshOptions` 的作用时点写为「当资源栈更新时」，有效值只有 `Always`/`Never`，没有定时或按间隔刷新的取值，也不是后台定时同步。不发起栈更新就不会重读；两次更新之间实例在控制台侧的改动不会自动进入输出，要读进栈输出须发起一次带 `Always` 的栈更新，读到什么仍以实际返回值为准。
- **`Always` 是持续设置，不是一次性刷新**：官方有效值只有 `Always`/`Never`，没有「只刷新这一次」的取值。设为 `Always` 后，之后每次栈更新（包括与查询无关的更新）都会重读同一目标，`AllConfig`、接入点与配额等输出可能随实例侧变化而变，下游按这些值配置的资源须能接受变化。换目标并核实完成后，若不需要持续跟踪实例侧变化，可把 `RefreshOptions` 改回 `Never`（该字段允许更新）；改回后的栈更新不再重读，输出沿用该次读取结果。是否回落按下游是否需要跟踪实例侧变化决定，而不是把 `Always` 当成换目标的一次性手段。
- **组合边界（改标识＋保留默认 `Never`，需核实）**：官方属性表只分别给出「`InstanceId` 允许更新」与「`Never` 栈更新不刷新」，未说明二者叠加后是否按新标识重读。此组合不得承诺输出已切换到新目标或为最新配置，也不反向断言必留旧快照。落地前这样核实：
  - 用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览本次更新对该数据源的动作，执行后先看 ROS 栈事件，再比对数据源输出 `InstanceId` 是否等于预期的新标识（数据源返回该字段，是切换最直接的证据），随后用 `VpcId`、`AllConfig` 等 `Fn::GetAtt` 实际返回值与新目标在控制台的配置比对，确认读到的是新目标而非旧快照；`AllConfig` 官方描述为「当前配置」，是否最新仍取决于实际重读结果。
  - 若本次更新必须读到新目标或最新配置，显式设 `RefreshOptions: Always`（官方：栈更新始终刷新）触发重读，不依赖默认 `Never`。`InstanceId` 与 `RefreshOptions` 都标注允许更新，可在同一次栈更新里一并改（标识指向新目标、策略设为 `Always`），避开保留默认 `Never` 的未证实组合；但官方未说明同一次更新中新改的刷新策略是否即刻生效，「已改成 `Always`」也不等于「本次输出必然已切换或最新」，仍按上一条以实际返回值核实，不以「参数已改」代替「输出已切换」。
  - 核实前，该组合只能停在「需核实」：列出待核实项与上述核实方式，不据「字段允许更新」推断叠加结果。
- **换目标后的下游对齐（需核实）**：官方属性表对 `InstanceId` 的约束列为「无」，未给出取值校验；新标识是否指向同地域、同账号且可读的实例须先自行确认，查询失败先核对标识、地域与查询权限（见[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)）。数据源输出来自被查询的那一个实例，换目标后 `VpcId`/`VSwitchId`/`ZoneId`、接入点与配额上限可能整体变化；下游表达式写法不变（仍引同一数据源逻辑 ID），取值来源却已换成另一套实例，能否原地吸收新值按各自资源属性表的「允许更新」逐字段判定，不套用数据源的更新标记；不支持修改更新的属性可能触发替换更新（删除后重建、物理 ID 变化，见[替换更新说明](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)），执行前用更改集预览下游动作，不能只改查询标识就认为下游已对齐。
- 两类变更都只作用于查询本身：数据源不创建、不修改、不接管实例，换目标也不迁移、不释放原实例。

选型结论与资源入口见[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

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
- `ServiceVersion` 为已部署 Kafka 版本，官方返回值说明列 `0.10.2`、`2.2.0`（非完整枚举）；`AllConfig` 为当前实例配置、`MsgRetain` 为消息保留时长（单位小时，见上方 GetInstanceList 文档），用于核对[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)的初始配置是否生效，迁到新建实例时的逐项核对见[迁移既有实例配置到新建栈管实例](knowledge://clouds/aliyun/products/kafka/kafka-config-migration.md)；控制台升降配或定时弹性后也用 `AllConfig` 核对实际预留容量，见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- `VpcId`/`VSwitchId`/`ZoneId` 仅在数据源输出中，对实例资源取这些属性无效，也不是实例顶层创建输入（网络配置在 `DeployOption` 子对象内，见部署专题）。把实例所在网络传给其他资源时这样取值：

  ```json
  {"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}
  ```

- `OrderId`（订单 ID）仅在实例资源输出中，数据源侧没有。

## 易错边界

- 接入点拼写差一个大小写就取不到属性；输出字段须可追溯到上方官方输出列表，先确认属于哪类资源，列表外字段（含 GetInstanceList 的 API 字段）查官方文档或 ROS/GetResourceType，不凭记忆杜撰。
- 数据源输入只有 `InstanceId` 与 `RefreshOptions`：把 `DeployType`、`DiskType`、`PayType` 等实例创建属性写进数据源 `Properties` 属于误用另一资源的输入，不会生效；输入边界见上。
- 取返回值只认 `Fn::GetAtt` 输出名：官方资料只列数据源的 `Fn::GetAtt` 返回值，未给出其 `Ref` 的返回值（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）；下游要 `VpcId`、`AllConfig` 等具体配置时，用 `Fn::GetAtt` 引用数据源逻辑 ID 与输出名，不用 `Ref` 数据源或输入参数值替代。换查询目标后这些表达式不必改写，变的是读到的值，是否已切换按上方「栈更新」一节核实。
- 把 `Always` 当一次性刷新：它对之后的每次栈更新都生效；换目标后是否改回 `Never` 见上方「栈更新」一节。
- 「允许更新」不等于「输出已最新」：`InstanceId`、`RefreshOptions` 允许更新只说明字段可在栈更新中修改；输出是否切换/最新按上方「栈更新」一节判定并核实。
