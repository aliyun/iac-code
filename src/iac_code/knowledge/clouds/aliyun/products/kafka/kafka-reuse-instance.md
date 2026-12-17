# 复用 Kafka 实例还是转新建

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：目标 Kafka 实例已存在，需要判断它是继续作为栈外资源复用，还是改用 `ALIYUN::KAFKA::Instance` 同栈新建。先读取实际配置，再逐项对照应用声明的接入、规格配额与生命周期需求；查询成功只说明 `InstanceId` 存在且可读，不等于适合复用。字段读取与输出命名见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 复用适配核对（复用 / 转新建 / 需额外核实）

| 核对项 | 数据源输出 | 对照应用需求与判定 |
| --- | --- | --- |
| 对象与归属 | `InstanceId`、`InstanceName`、`ResourceGroupId`、`Tags` | 确认是目标业务实例与资源组，避免复用同名测试实例；一次只查一个实例，多实例逐个声明 |
| 接入形态 | `DeployType`、`EipMax` | 编码见入口「核心选型」；公网收发还须核对 `EipMax` 与公网接入点，仅内网应用不必要求公网形态 |
| 网络位置 | `VpcId`、`VSwitchId`、`ZoneId` | 与应用声明的 VPC/交换机/可用区逐项比对；一致只是内网直连必要条件，跨 VPC/可用区不等于可达或不可达，先核实打通方案与时延 |
| 规格与版本 | `SpecType`、`IoMaxSpec`/`IoMax`、`ServiceVersion` | `SpecType` 形态含义见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；吞吐按[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)对照，`IoMax`（整数峰值）与 `IoMaxSpec`（字符串规格）不能直接比大小或按名称比较 |
| 配额与存储 | `TopicNumLimit`、`DiskSize`、`DiskType`、`MsgRetain` | `TopicNumLimit` 是 Topic 数量上限，不是分区上限、也不是剩余量；分区/Topic 上限随规格与版本变化，对照[分区与Topic规格选择](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md)与官方规格表；`MsgRetain` 须覆盖声明的回溯窗口，实际留存受磁盘水位影响（见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)） |
| 付费与到期 | `PaymentType`、`ExpiredTime`、`CreateTime` | 计费方式与到期时间须覆盖运行周期；预付费临近到期先确认续费责任；输出 `PaymentType` 与创建入参 `PayType` 是两套命名，不自行换算 |
| 接入点与访问控制 | 接入点（见查询专题）、`AllConfig`、`AllowedList` | 与客户端协议、ACL/传输加密开关、白名单放行范围对照；`AllConfig` 常用键含义见部署专题 |

核对顺序：先定生命周期归属——要求栈新建/配置或删栈即释放实例时用 `ALIYUN::KAFKA::Instance`，复用判定不适用；再比对不可原地修改的硬项（`DeployType`、`DiskType`、付费方式）与网络位置，硬冲突且无可行变更路径即可定转新建；然后比对可升配的规格与配额；最后核实连通、鉴权、容量余量与到期续费。

判定分支：

- **复用**：硬项满足（网络位置一致或互通已核实）、配额达标、生命周期覆盖，且连通/鉴权/余量已另行核实 → 只声明数据源，`InstanceId` 由参数传入，不再声明 `ALIYUN::KAFKA::Instance`；扩容、续费、释放仍由实例所有者负责，删栈不释放栈外实例。
- **换复用对象（仍属复用）**：把下游核对对象从一套既有实例换到另一套时，生命周期归属不变，只改数据源 `InstanceId`（改参数值或改引用目标），属「更换查询目标」而非「重读同一目标」；`RefreshOptions` 不参与选目标，改标识又保留默认 `Never` 时的输出边界与核实方式见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)「栈更新」一节，新对象仍按上表逐项核对。
- **转新建**：`DeployType`、`DiskType`、创建入参 `PayType` 栈更新不允许修改（见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)），与应用声明硬冲突时改数据源或参数都无效；或规格/配额上限低于声明下限且升配不可行；或到期早于运行周期且无法续费 → 改用 `ALIYUN::KAFKA::Instance` 同栈新建，下游引用改指新实例资源输出，字段名按查询专题「输出与命名对照」逐字核对；把既有配置迁到新实例时，快照与创建属性的逐项核对及原实例只读边界见[配置迁移专题](knowledge://clouds/aliyun/products/kafka/kafka-config-migration.md)；需读回网络位置时数据源 `InstanceId` 改引用新实例输出。可在线调整项（流量规格、分区数、Serverless 预留容量）先核实系列再评估升配路径（见创建、[Serverless 专题](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)）；控制台升配不回写 ROS 模板。
- **需额外核实**：需求未声明、输出未覆盖或语义不确定的项，先核实再落到复用或转新建，不默认复用也不默认新建。

## 需额外核实项与查询入口

输出未覆盖的项查控制台实例详情、云监控，或 alikafka [GetInstanceList](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/developer-reference/api-alikafka-2019-09-16-getinstancelist)（版本 `2019-09-16`），其余接口查[官方 API 门户](https://api.aliyun.com/product/alikafka)。调用 Kafka OpenAPI 时显式指定该版本；缺省版本会报「No valid Alibaba Cloud API version」，这不是实例查询失败，不要改用创建资源修复。下列 API 字段不是数据源输出，不能对数据源 `Fn::GetAtt` 取。

- 容量余量：`UsedTopicCount`/`UsedPartitionCount`/`UsedGroupCount`（已用 Topic/分区/Group 数）对照 `TopicNumLimit` 与规格表分区上限评估余量，读写峰值看 `IoMaxRead`/`IoMaxWrite`（单位 MB/s）；磁盘水位与实时吞吐查云监控（水位触发提前删除消息见部署专题）。确认容量吃紧或介质不符后的处理分流见[排查 Kafka 实例磁盘容量不足与介质不符](knowledge://clouds/aliyun/products/kafka/kafka-disk-troubleshooting.md)。
- 运行状态：数据源无状态字段，查询成功不等于「服务中」或已部署；状态用 GetInstanceList 的 `ViewInstanceStatusCode`（新版，与控制台同步；`ServiceStatus` 已过时），状态码含义查该 API 文档，不凭数字断言可用。
- 实例系列：数据源无系列字段；GetInstanceList 的 `Series` 返回 `v2`/`v3`/`confluent`，决定可在线调整项与 `DeployOption` 交换机规则（见创建、部署、Serverless 专题），据此评估升配可行性。
- 生命周期：`ExpiredTime`/`CreateTime` 在 GetInstanceList 为毫秒时间戳，比对运行周期前先确认单位；`ScheduledRetirement`（是否即将下线）不在数据源输出中，长周期应用复用前核实。按量付费 `ExpiredTime` 语义资料未给出，不据此判断「永不过期」或「即将到期」；到期/下线后的续费、停服、释放策略以控制台计费信息或[产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)核实，不推断释放行为。
- 连通与鉴权：白名单 `AllowedList`、ACL/SASL/SSL 开关 `AllConfig` 由数据源给出；安全组经 GetInstanceList 的 `SecurityGroup`；接入点存在不代表能连，VPC 互通、路由与客户端配置须实际连通测试，凭据不由数据源提供。
- 公网形态变更：`DeployType` 栈内不可改；控制台升配的适用系列与前提见创建专题，不回写 ROS 模板；核实前不断言「必须重建」或「可直接改」。
- 版本与规格匹配：`ServiceVersion` 与客户端版本兼容、`SpecType` 高写/高读形态与读写比的匹配无判定表，按官方实例规格表与实例详情核实。

复用结论须列出核对字段与查询值、命中分支、需另行核实项及不可推断项，不能只写「可复用」不列依据。

## 不可推断项（查询输出的证明边界）

- 数据源不创建、不修改、不续费，也不把实例纳入栈管理，栈无权修改该实例。
- 输出是查询时刻的快照：栈外升配、扩容或到期释放不会自动反映，默认刷新策略为 `Never`；要把实际改动读进输出，按[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)「栈更新」一节发起带 `Always` 的栈更新，并以实际返回值核实。
- 不能证明连通性：`VpcId`/`VSwitchId` 相同只说明配置面一致，安全组、白名单、路由、ACL/鉴权与客户端配置仍可能阻断，须实际连通测试。
- 不能证明容量充足：`TopicNumLimit`、`IoMaxSpec`、`DiskSize` 是购买上限或规格，不是当前用量与剩余量；余量按上方核实入口另行读取。
- 查询失败不是容量不足的判据；先核对 `InstanceId`、地域与查询权限，错误以 ROS 栈事件/返回信息为准。不要改用 `ALIYUN::KAFKA::Instance` 去“修复”查询失败，那会新建计费实例。
- 数据源输出不能反推创建输入，层级与字段名差异见查询专题「输出与命名对照」。
