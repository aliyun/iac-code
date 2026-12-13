# 集群规格、网络与访问配置（ALIYUN::ElasticSearch::Instance）

适用于新建或调整自管节点规格的 Elasticsearch 集群：确定节点形态、专有网络入口、计费方式与访问白名单。产品入口与查证顺序见 [阿里云 Elasticsearch](knowledge://clouds/aliyun/products/elasticsearch/elasticsearch.md)；哪些属性能原地改、哪些会触发重建见 [集群配置迁移与数据保护](knowledge://clouds/aliyun/products/elasticsearch/instance-change-and-data-protection.md)。本页属性含义与约束依据 [官方 Instance 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance)及其[属性与返回值摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance#concept-xsc-jmm-4fb)。

## 资源依赖与必填属性

- 网络：`VSwitchId` 必填，指向已存在的交换机（隶属 VPC）。可由参数传入，或 `Ref` 同栈声明的交换机资源（如 `ALIYUN::ECS::VSwitch`），实例创建依赖交换机及其 VPC 先就绪。
- 数据节点：`DataNode` 必填（map），可由 `Type: Json` 参数经 `Ref` 整体传入。必填子字段 `Amount`（数据节点个数，2~50）、`DiskSize`（单节点存储空间，GB）、`Spec`（节点规格）、`DiskType`（存储类型）；`DiskType=cloud_essd` 时必填 `PerformanceLevel`（ESSD 性能级别），`DiskEncryption` 为云盘加密开关。磁盘类型与性能级别的完整取值以官方 DataNode 属性为准；`DiskEncryption`、`PerformanceLevel` 不允许更新。
- 密码：`Password` 必填，长度 8~32 个字符，须同时包含大写字母、小写字母、数字、特殊字符中的三类，支持的特殊字符为 `!@#$%&*()_+-=`。用 `NoEcho: true` 的 String 参数传入。
- 版本：`Version` 必填。常见示例 `5.5.3_with_X-Pack`、`6.3_with_X-Pack`、`6.7_with_X-Pack`、`7.7_with_X-Pack`、`7.10_with_X-Pack`（资源文档），schema 另列 `6.8`、`7.4` 等；两处均非穷尽，可用版本以目标环境官方 schema 为准。
- 节点：`MasterNode`、`KibanaNode` 指定后才创建对应的专有主节点、专有 Kibana 节点。`MasterNode` 子字段 `Spec`（必填）、`Amount`（默认 3）、`DiskSize`（默认 20）、`DiskType`；`KibanaNode` 子字段 `Spec`（必填）。这些节点及其规格/磁盘子字段多不允许更新，形态应在创建时确定（见迁移专题）。
- 可用区：`ZoneId` 指定可用区；`ZoneCount` 为实例的可用区个数，AllowedValues 1、2、3，不允许更新；与节点/网络配置的耦合以官方 schema 为准。

## 计费与时长

`InstanceChargeType` 规范取值 `PrePaid`（预付费）、`PostPaid`（后付费，默认）；schema 的 AllowedValues 另含 `PayAsYouGo`、`Subscription` 等同义写法，完整枚举以官方 schema 为准。`Period`（常见 1–9、12、24、36）与 `PeriodUnit`（`Month`、`Year`，默认 `Month`）仅在 `PrePaid` 时有效；资源文档按月描述 `Period`，与 `PeriodUnit` 组合后的取值范围以官方 schema 为准。

## 访问与白名单

- `EnablePublic=true` 时分配实例公网地址（默认 `false`）；`PublicWhitelist` 是公网 IP 白名单，以公网访问开启为前提。
- `PrivateWhitelist` 是专有网络内的 IP 白名单，与公网白名单分别配置。
- Kibana：`EnableKibanaPrivate` 控制内网访问，`EnableKibanaPublic` 控制公网访问（默认 `false`），`KibanaWhitelist` 是 Kibana IP 白名单。`EnableKibanaPublic`/`EnableKibanaPrivate`/`KibanaNode` 不允许更新。
- 白名单列表项的书写格式以官方 schema 为准，不要凭控制台输入习惯推断 ROS 结构。

## 形态与元数据

- `InstanceCategory`：AllowedValues `x-pack`、`IS`。`x-pack` 为商业版或内核增强版（未启用 Indexing Service 与 OpenStore）；`IS` 的适用条件用 `GetResourceType` 或官方属性表确认后再用。
- `Description`：长度上限在官方资源文档（0~30 个字符）与资源 schema（最长 128）之间不一致，须以英文字母、数字或汉字开头，可含字母、数字、汉字、下划线与短划线。按更严格上限书写，或先核对当前 schema。
- `ResourceGroupId` 指定资源组；`Tags` 最多 20 个，列表项为含 `Key`、`Value` 的对象，路径 `Properties.Tags[].Key`、`Properties.Tags[].Value`；`YMLConfig` 对应控制台集群配置页的 YML Configuration，可配置项以官方 schema 为准。
- 默认值（`EnablePublic=false`、`InstanceChargeType=PostPaid`、`PeriodUnit=Month`、`EnableKibanaPublic=false`、`DeleteType=protective`）仅是未指定时的行为说明，不主动写入模板；用户明确指定的取值即使等于默认值也显式写入对应属性。

## 返回值与最短传参片段

`Fn::GetAtt` 合法返回值：`Arn`、`Domain`、`InstanceChargeType`、`InstanceId`、`KibanaDomain`、`KibanaPort`、`Port`、`PublicDomain`、`Status`、`VSwitchId`、`Version`。其中 `VSwitchId`、`Version`、`InstanceChargeType` 既是输入属性也是返回值；`Fn::GetAtt` 只能取已声明资源的上述返回属性，不得对参数或伪参数取属性。`PublicDomain` 对应公网地址，返回条件细节以官方文档为准。

资源最短片段（逻辑 ID 与参数名为占位符，实际按用户指定逐字保留；`EsPassword` 为 `NoEcho: true` 的 String 参数，`EsDataNode` 为 Json 参数，map 属性整体经 `Ref` 传入，子字段由调用方按官方 schema 提供，避免臆造嵌套层级）：

```json
"EsInstance": {
  "Type": "ALIYUN::ElasticSearch::Instance",
  "Properties": {
    "Version": { "Ref": "EsVersion" },
    "VSwitchId": { "Ref": "EsVSwitchId" },
    "Password": { "Ref": "EsPassword" },
    "DataNode": { "Ref": "EsDataNode" }
  }
}
```

输出实例 ID 用 `{"Fn::GetAtt": ["EsInstance", "InstanceId"]}`；资源带 `Condition` 时，引用它的输出应设置相同条件，避免条件为假时对未创建资源取属性。
