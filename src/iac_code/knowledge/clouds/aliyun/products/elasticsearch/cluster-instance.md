# 创建并运维 Elasticsearch 集群实例

本专题面向 `ALIYUN::ElasticSearch::Instance`，整理何时采用、依赖、关键配置、返回值和更新边界。完整属性与枚举以 [官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance#concept-xsc-jmm-4fb) 与目标环境 schema 为准；产品能力见 [阿里云 Elasticsearch 产品文档](https://help.aliyun.com/zh/es/)。

## 何时采用

- 业务需要以集群为交付单元，并显式选择版本、数据节点规格、磁盘、可选专有主节点或 Kibana 节点。
- 需要把实例部署到指定 VPC 交换机，并分别控制 VPC 内网、实例公网、Kibana 公网/私网访问及白名单。
- 如果只需按应用名称、初始认证和配额交付 Serverless 形态，改用 [创建 Elasticsearch Serverless 应用](knowledge://clouds/aliyun/products/elasticsearch/serverless-app.md)。

## 依赖与网络决策

- `VSwitchId` 必填，实例依赖交换机及其所属 VPC 已就绪。复用既有网络时，由调用方提供交换机 ID；同栈交付网络与集群时，先声明交换机资源并引用其 ID。不要为了“补全依赖”额外创建用户未要求的网络资源。
- `EnablePublic` 为 `true` 时分配实例公网地址；`PublicWhitelist` 应在公网访问已开启的前提下规划，不能替代公网开关。公网暴露会扩大攻击面，仅在业务需要时开启。
- `PrivateWhitelist` 作用于 VPC 内网；`EnableKibanaPublic`、`EnableKibanaPrivate` 分别控制 Kibana 公网/私网访问，`KibanaWhitelist` 作用于 Kibana 公网白名单。三个白名单用途不同，不能互相替代。
- `ZoneId` 指定可用区；`ZoneCount` 常见取值为 `1`、`2`、`3`。多可用区与节点、磁盘、版本和网络的耦合以目标 schema 为准，不要仅凭字段名推断高可用能力。

## 关键配置决策

- `Version` 必填。常见示例包括 `5.5.3_with_X-Pack`、`6.3_with_X-Pack`、`6.7_with_X-Pack`、`7.4_with_X-Pack`、`6.8`、`7.4`、`7.7`；官方摘录明示非穷尽，写入前按目标地域和 schema 确认。
- `DataNode` 必填，路径为 `Properties.DataNode.*`。官方页面列出的关键子字段为 `Amount`、`DiskSize`、`Spec`、`DiskType`，并可含 `DiskEncryption`、`PerformanceLevel`；`Amount` 常见范围为 2~50，`DiskSize` 常见范围为 100~50000 GB，`DiskType` 常见值包括 `cloud_ssd`、`cloud_efficiency`、`cloud_essd`。`cloud_essd` 须配置 `PerformanceLevel`，常见值为 `PL1`、`PL2`、`PL3`；完整取值以目标 schema 为准。
- `MasterNode` 可选，指定后才创建专有主节点；官方结构含 `Amount`、`DiskSize`、`Spec`、`DiskType`，其中 `Spec` 必填，`Amount` 常见默认值为 3，`DiskSize` 常见默认值为 20。`KibanaNode` 可选，官方结构要求 `Spec`。不要把 API/SDK 参数名直接平移为 ROS 路径。
- `YMLConfig` 可选，用于集群 YML 配置；官方页面列出的常见键包括 `CreateIndex`、`Watcher`、`DestructiveRequiresName`、`AuditLog`、`OtherConfigs`。取值和版本适用范围以官方定义为准，尤其是会影响删除行为或审计的配置。
- `Password` 必填，长度 8~32 位，须至少包含大写字母、小写字母、数字、特殊字符中的三类；完整特殊字符清单见官方资源定义。该值敏感，应由调用方提供并按需设置 `NoEcho: true`。
- `InstanceChargeType` 常见规范值为 `PrePaid`、`PostPaid`；选择 `PrePaid` 时按需配置 `Period` 与 `PeriodUnit`。公开页面给出 `Period` 1~99，当前 schema 摘要列出 1~9、12、24、36；冲突时以目标 schema 为准，不要使用未确认的付费别名。
- `InstanceCategory` 会改变实例类别；公开页面常见值为 `Standard`、`HighAvailability`，当前 schema 摘要另给出 `x-pack`、`IS`，语义均不完整，采用前以目标 schema 为准。`DeleteType` 摘录列出 `immediate`、`protective`，其中 `protective` 会先冻结实例 24 小时再清除数据；释放行为涉及数据安全，变更前核对当前官方定义。
- `Description`、`ResourceGroupId`、`Tags` 仅在业务要求或治理需要时写入。公开页面给出 `Description` 0~30 个字符，当前 schema 摘要给出 0~128；冲突时以目标 schema 为准；`Tags` 最多 20 个，列表项为含 `Key`、`Value` 的对象。

## 返回值与更新边界

`Fn::GetAtt` 只能作用于已声明的 `ALIYUN::ElasticSearch::Instance`，合法返回值包括 `Arn`、`Domain`、`InstanceChargeType`、`InstanceId`、`KibanaDomain`、`KibanaPort`、`Port`、`PublicDomain`、`Status`、`VSwitchId`、`Version`。

- `InstanceId` 常用于后续引用；`Domain`、`Port` 对应集群访问入口，`KibanaDomain`、`KibanaPort` 对应 Kibana 入口。返回入口不等于公网开关、白名单或运行健康已满足。
- `VSwitchId`、`Version`、`InstanceChargeType` 既是输入属性又是返回属性，但引用语法不同：输入写入 `Properties`，返回使用 `Fn::GetAtt`。
- 官方更新表显示 `VSwitchId`、`ZoneId`、`ZoneCount`、`InstanceChargeType`、`Period`、`PeriodUnit`、`KibanaNode`、`YMLConfig` 不可更新；`DataNode`、`MasterNode`、`Password` 可更新。不要默认所有字段可原地修改，变更前仍核对目标 schema 与授权范围。

## 易错边界

- 可选 map/list 不填即不启用对应能力；填入空对象或不完整子字段不能替代官方必填项。非用户要求或非条件必填的可选属性，不要主动补齐。
- 不要把本资源的 `Password`、`Version`、`VSwitchId`、`DataNode` 写入 Serverless 应用，也不要把 Serverless 的 `AppName`、`Authentication`、`QuotaInfo` 写入本资源。
- 本页不宣称库存、权限、部署或运行时健康已验证；字段不确定时按 [字段核实与冲突处理](knowledge://clouds/aliyun/products/elasticsearch/schema-lookup-and-conflicts.md) 处理。
