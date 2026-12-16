# 查询已有实例与获取接入点

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：复用栈外已有 Kafka 实例，或创建实例后读取其属性（尤其网络位置）时，声明 `DATASOURCE::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。它按 `InstanceId` 只读查询单个实例，不创建、不修改，也不承担生命周期；随栈新建见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。“查得到”不等于“适合复用”，见下方「复用适配核对」。

## 复用已有实例与同栈创建的选择

`InstanceId`（string，必填，允许更新）按实例来源选择接法（占位符替换为实际逻辑 ID 与参数名）：

- 复用栈外实例：只声明数据源，`InstanceId` 由无默认值 String 参数传入（绑定与类型见入口「关键操作判断」），不依赖模板内的实例资源：

  ```json
  "InstanceId": {"Ref": "<参数名>"}
  ```

- 同栈创建后查询：引用 `ALIYUN::KAFKA::Instance` 的输出，ROS 据此建立“先实例、后查询”的依赖：

  ```json
  "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
  ```

- `RefreshOptions`（可选，允许更新）：栈更新时是否重新读取，[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)列 `Never`（默认值，从不刷新）/`Always`（始终刷新），与 schema AllowedValues 一致；只决定是否重新读取，不修改实例。

## 输出与命名对照

`Fn::GetAtt` 属性名须与所属资源类型的输出列表逐字一致：

- 实例资源输出（[官方返回值表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）：`DomainEndpoint`、`Endpoint`、`InstanceId`、`Name`、`OrderId`、`SaslDomainEndpoint`、`SslDomainEndpoint`、`SslEndpoint`；`Arn` 仅见 GetResourceType 摘要，依赖前以 ROS/GetResourceType 确认。
- 数据源输出（[官方完整定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）：`AllConfig`、`AllowedList`、`CreateTime`、`DeployType`、`DiskSize`、`DiskType`、`DomainEndpoint`、`EipMax`、`EndPoint`、`ExpiredTime`、`InstanceId`、`InstanceName`、`IoMax`、`IoMaxSpec`、`MsgRetain`、`PaymentType`、`ResourceGroupId`、`SaslDomainEndpoint`、`ServiceVersion`、`SpecType`、`SslDomainEndpoint`、`SslEndPoint`、`Tags`、`TopicNumLimit`、`VSwitchId`、`VpcId`、`ZoneId`。

接入点与易错命名差异（按对应资源字段名逐字书写）：

| 含义 | 实例资源 | 数据源 |
| --- | --- | --- |
| 默认接入点 IP | `Endpoint` | `EndPoint`（P 大写） |
| SSL 接入点 IP | `SslEndpoint` | `SslEndPoint`（P 大写） |
| 实例名称 | `Name` | `InstanceName` |
| 付费类型 | 入参 `PayType` | 输出 `PaymentType` |
| Topic 配额 | 入参 `TopicQuota` | 输出 `TopicNumLimit` |

- 域名接入点两类资源同名：默认 `DomainEndpoint`、SASL `SaslDomainEndpoint`、SSL `SslDomainEndpoint`。SASL 的 IP 接入点与 VPC 网络 SASL 接入点不在数据源输出列表内（alikafka GetInstanceList 有 `SaslEndPoint`、`VpcSaslDomainEndpoint`/`VpcSaslEndPoint`），需要时经 API 或控制台读取，不要对数据源取这些属性。
- `ServiceVersion` 为已部署 Kafka 版本，官方返回值说明列 `0.10.2`、`2.2.0`（非完整枚举）；`AllConfig` 为当前实例配置、`MsgRetain` 为消息保留时长（单位小时，见下方 GetInstanceList），用于核对[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)的初始配置是否生效；控制台升降配或定时弹性后也用 `AllConfig` 核对实际预留容量，见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- `VpcId`/`VSwitchId`/`ZoneId` 仅在数据源输出中，对实例资源取这些属性无效，也不是实例顶层创建输入（网络配置在 `DeployOption` 子对象内，见部署专题）。把实例所在网络传给其他资源时这样取值：

  ```json
  {"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}
  ```

- `OrderId`（订单 ID）仅在实例资源输出中，数据源侧没有。

## 复用适配核对（复用 / 转新建 / 需额外核实）

先读实际配置，再逐项对照应用声明的接入、规格配额与生命周期需求；查询成功只说明 `InstanceId` 存在且可读。简表见[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

| 核对项 | 数据源输出 | 对照应用需求与判定 |
| --- | --- | --- |
| 对象与归属 | `InstanceId`、`InstanceName`、`ResourceGroupId`、`Tags` | 确认是目标业务实例与资源组，避免复用同名测试实例；一次只查一个实例，多实例逐个声明 |
| 接入形态 | `DeployType`、`EipMax` | 编码见入口「核心选型」；公网收发还须核对 `EipMax` 与公网接入点，仅内网应用不必要求公网形态 |
| 网络位置 | `VpcId`、`VSwitchId`、`ZoneId` | 与应用声明的 VPC/交换机/可用区逐项比对；一致只是内网直连必要条件，跨 VPC/可用区不等于可达或不可达，先核实打通方案与时延 |
| 规格与版本 | `SpecType`、`IoMaxSpec`/`IoMax`、`ServiceVersion` | `SpecType` 见入口「核心选型」；吞吐按[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)对照，`IoMax`（整数峰值）与 `IoMaxSpec`（字符串规格）不能直接比大小或按名称比较 |
| 配额与存储 | `TopicNumLimit`、`DiskSize`、`DiskType`、`MsgRetain` | `TopicNumLimit` 是 Topic 数量上限，不是分区上限、也不是剩余量；分区/Topic 上限随规格与版本变化，对照创建专题指向的官方规格表；`MsgRetain` 须覆盖声明的回溯窗口，实际留存受磁盘水位影响（见部署专题） |
| 付费与到期 | `PaymentType`、`ExpiredTime`、`CreateTime` | 计费方式与到期时间须覆盖运行周期；预付费临近到期先确认续费责任；输出 `PaymentType` 与创建入参 `PayType` 是两套命名，不自行换算 |
| 接入点与访问控制 | 接入点（见上节）、`AllConfig`、`AllowedList` | 与客户端协议、ACL/传输加密开关、白名单放行范围对照；`AllConfig` 常用键含义见部署专题 |

核对顺序：先定生命周期归属——要求栈新建/配置或删栈即释放实例时用 `ALIYUN::KAFKA::Instance`，复用判定不适用；再比对不可原地修改的硬项（`DeployType`、`DiskType`、付费方式）与网络位置，硬冲突且无可行变更路径即可定转新建；然后比对可升配的规格与配额；最后核实连通、鉴权、容量余量与到期续费。

判定分支：

- **复用**：硬项满足（网络位置一致或互通已核实）、配额达标、生命周期覆盖，且连通/鉴权/余量已另行核实 → 只声明数据源，`InstanceId` 由参数传入，不再声明 `ALIYUN::KAFKA::Instance`；扩容、续费、释放仍由实例所有者负责，删栈不释放栈外实例。
- **转新建**：`DeployType`、`DiskType`、创建入参 `PayType` 栈更新不允许修改（见入口与创建专题），与应用声明硬冲突时改数据源或参数都无效；或规格/配额上限低于声明下限且升配不可行；或到期早于运行周期且无法续费 → 改用 `ALIYUN::KAFKA::Instance` 同栈新建，下游引用改指新实例资源输出，字段名按「输出与命名对照」逐字核对；需读回网络位置时数据源 `InstanceId` 改引用新实例输出。可在线调整项（流量规格、分区数、Serverless 预留容量）先核实系列再评估升配路径（见创建、Serverless 专题）；控制台升配不回写 ROS 模板。
- **需额外核实**：需求未声明、输出未覆盖或语义不确定的项，先核实再落到复用或转新建，不默认复用也不默认新建。

需额外核实项与查询入口：输出未覆盖的项查控制台实例详情、云监控，或 alikafka [GetInstanceList](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/developer-reference/api-alikafka-2019-09-16-getinstancelist)（版本 `2019-09-16`），其余接口查 API 门户（见入口）；下列 API 字段不是数据源输出，不能对数据源 `Fn::GetAtt` 取。

- 容量余量：`UsedTopicCount`/`UsedPartitionCount`/`UsedGroupCount`（已用 Topic/分区/Group 数）对照 `TopicNumLimit` 与规格表分区上限评估余量，读写峰值看 `IoMaxRead`/`IoMaxWrite`（单位 MB/s）；磁盘水位与实时吞吐查云监控（水位触发提前删除消息见部署专题）。
- 运行状态：数据源无状态字段，查询成功不等于「服务中」或已部署；状态用 GetInstanceList 的 `ViewInstanceStatusCode`（新版，与控制台同步；`ServiceStatus` 已过时），状态码含义查该 API 文档，不凭数字断言可用。
- 实例系列：数据源无系列字段；GetInstanceList 的 `Series` 返回 `v2`/`v3`/`confluent`，决定可在线调整项与 `DeployOption` 交换机规则（见创建、部署、Serverless 专题），据此评估升配可行性。
- 生命周期：`ExpiredTime`/`CreateTime` 在 GetInstanceList 为毫秒时间戳，比对运行周期前先确认单位；`ScheduledRetirement`（是否即将下线）不在数据源输出中，长周期应用复用前核实。按量付费 `ExpiredTime` 语义资料未给出，不据此判断「永不过期」或「即将到期」；到期/下线后的续费、停服、释放策略以控制台计费信息或[产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)核实，不推断释放行为。
- 连通与鉴权：白名单 `AllowedList`、ACL/SASL/SSL 开关 `AllConfig` 由数据源给出；安全组经 GetInstanceList 的 `SecurityGroup`；接入点存在不代表能连，VPC 互通、路由与客户端配置须实际连通测试，凭据不由数据源提供。
- 公网形态变更：`DeployType` 栈内不可改；控制台升配的适用系列与前提见创建专题，不回写 ROS 模板；核实前不断言「必须重建」或「可直接改」。
- 版本与规格匹配：`ServiceVersion` 与客户端版本兼容、`SpecType` 高写/高读形态与读写比的匹配无判定表，按官方实例规格表与实例详情核实。

复用结论须列出核对字段与查询值、命中分支、需另行核实项及不可推断项，不能只写「可复用」不列依据。

不可推断项（查询输出的证明边界）：

- 数据源不创建、不修改、不续费，也不把实例纳入栈管理，栈无权修改该实例。
- 输出是查询时刻的快照：栈外升配、扩容或到期释放不会自动反映，默认刷新策略为 `Never`。
- 不能证明连通性：`VpcId`/`VSwitchId` 相同只说明配置面一致，安全组、白名单、路由、ACL/鉴权与客户端配置仍可能阻断，须实际连通测试。
- 不能证明容量充足：`TopicNumLimit`、`IoMaxSpec`、`DiskSize` 是购买上限或规格，不是当前用量与剩余量；余量按上方核实入口另行读取。
- 查询失败不是容量不足的判据；先核对 `InstanceId`、地域与查询权限，错误以 ROS 栈事件/返回信息为准。不要改用 `ALIYUN::KAFKA::Instance` 去“修复”查询失败，那会新建计费实例。
- 数据源输出不能反推创建输入，层级与字段名差异见「输出与命名对照」。

## 易错边界

- 接入点拼写差一个大小写就取不到属性；输出字段须可追溯到上方官方输出列表，先确认属于哪类资源，列表外字段（含 GetInstanceList 的 API 字段）查官方文档或 ROS/GetResourceType，不凭记忆杜撰。
- 数据源输入只有 `InstanceId` 与 `RefreshOptions`：把 `DeployType`、`DiskType`、`PayType` 等实例创建属性写进数据源 `Properties` 属于误用另一资源的输入，不会生效；输入边界见上。
