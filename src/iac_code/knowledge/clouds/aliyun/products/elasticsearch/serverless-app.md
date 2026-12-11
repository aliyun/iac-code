# 创建 Elasticsearch Serverless 应用

本专题面向 `ALIYUN::ElasticSearchServerless::App`，整理应用创建、认证、配额、网络访问、返回值和更新边界。完整定义以 [官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearchserverless-app) 与目标环境 schema 为准；产品能力见 [阿里云 Elasticsearch 产品文档](https://help.aliyun.com/zh/es/)。

## 何时采用

- 业务希望以应用为交付单元，由调用方提供应用名称、初始认证和配额，而不自行规划数据节点、专有主节点或 Kibana 节点。
- 需要用 `Network`、`PrivateNetwork` 分别表达公网/私网访问，并区分 Elasticsearch 与 Kibana 的访问入口和白名单。
- 如果必须显式控制集群版本、节点规格、VPC 交换机或预付费周期，改用 [创建并运维 Elasticsearch 集群实例](knowledge://clouds/aliyun/products/elasticsearch/cluster-instance.md)。

## 创建基线与配额

`Properties.AppName`、`Properties.Authentication`、`Properties.QuotaInfo` 必填。

- `AppName` 是应用名称；官方更新表显示其不可更新，创建前应确定命名。
- `Authentication` 的结构为 `Authentication.BasicAuth[]`，列表项至少包含 `Password`，用于为初始用户设置密码。密码由调用方提供，不在知识页或模板中固化真实值；参数可按用户要求设置 `NoEcho: true`。
- `QuotaInfo` 的结构为 `QuotaInfo.Cu`、`QuotaInfo.Storage`、`QuotaInfo.AppType`。`Cu` 表示计算单元，`Storage` 表示存储空间；具体单位、下限和当前配额限制以官方资源定义与产品配额说明为准。`AppType` 常见值为 `TRIAL`、`STANDARD`。
- 本资源没有 `DataNode`、`Password`、`Version`、`VSwitchId` 等实例属性；容量、认证和网络配置不能从自管集群平移。

## 版本、场景与网络

- `AppVersion` 用于产品版本。公开页面当前列出 `7.10`，当前 schema 摘要另列出 `8.17`；冲突时以目标环境 schema 为准，不要把任一列表当作完整枚举。
- 当前 schema 摘要还列出 `Scenario` 常见值 `SEARCH`、`LOG_PRO`、`GENERAL` 与 `LogProConfiguration`，但公开页面未展开。采用前必须核对目标 schema；`Scenario: LOG_PRO` 不会自动补全日志增强配置。
- `Network` 是公网访问列表，关键路径为 `Network[].Type`、`Network[].Enabled`、`Network[].WhiteIpGroup`。`Type` 常见值为 `PUBLIC_ES`、`PUBLIC_KIBANA`；`Enabled` 为 `true` 时开启对应公网入口。
- `PrivateNetwork` 是私网访问列表，关键路径为 `PrivateNetwork[].PvlEndpointId`、`PrivateNetwork[].Type`、`PrivateNetwork[].VpcId`、`PrivateNetwork[].Enabled`、`PrivateNetwork[].WhiteIpGroup`。`Type` 常见值为 `PRIVATE_ES`、`PRIVATE_KIBANA`；私网接入依赖既有 VPC 与终端节点，不使用实例资源的交换机字段。
- `WhiteIpGroup` 的结构为 `WhiteIpGroup[].GroupName` 与 `WhiteIpGroup[].Ips`。白名单不是访问开关的替代条件：先确定对应入口的 `Enabled`，再规划白名单分组。

## 返回值与更新边界

公开页面列出的 `Fn::GetAtt` 返回值为 `InstanceId`、`PrivateESDomain`、`PrivateKibanaDomain`、`PublicESDomain`、`PublicKibanaDomain`；当前 schema 摘要另列出 `Username`。目标环境未确认前，不要补充未列出的返回属性。

- `InstanceId` 是应用实例 ID；两组 `Private*Domain` 与 `Public*Domain` 分别对应私网、公网 Elasticsearch 和 Kibana 域名。返回属性存在不代表对应访问已开启或网络可达。
- 与 `ALIYUN::ElasticSearch::Instance` 不同，本资源没有 `Port`、`Domain`、`Status`、`Arn` 等返回值；实例 ID 同名但资源类型不同，引用时仍必须指向 Serverless 应用逻辑 ID。
- 官方更新表显示 `AppName`、`QuotaInfo`、`AppVersion` 不可更新；`Authentication`、`Description`、`Network`、`PrivateNetwork` 可更新，其中 `BasicAuth[].Password` 不可更新。变更既有应用前核对目标 schema 和授权范围。

## 易错边界

- 版本字段是 `AppVersion`，不是实例的 `Version`；认证路径是 `Authentication.BasicAuth[].Password`，不是实例的 `Password`。
- 配额由 `QuotaInfo` 表达，不能用 `DataNode`、`MasterNode` 或 `KibanaNode` 替代；`Network`、`PrivateNetwork` 是列表，不是实例的布尔开关或简单白名单字段。
- 不要混用 `EnablePublic`、`PublicWhitelist` 等实例属性；也不要把 `AppType` 或 `Scenario` 的常见值推广为所有版本、地域的完整枚举。
- 本页不宣称库存、权限、部署或运行时健康已验证；字段不确定时按 [字段核实与冲突处理](knowledge://clouds/aliyun/products/elasticsearch/schema-lookup-and-conflicts.md) 处理。
