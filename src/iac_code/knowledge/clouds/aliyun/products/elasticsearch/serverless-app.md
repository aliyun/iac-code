# Serverless 应用配置（ALIYUN::ElasticSearchServerless::App）

适用于不需要自管节点、按应用配额与场景交付检索能力的业务。产品入口、集群实例的选型对比与 schema 查证顺序见 [阿里云 Elasticsearch](knowledge://clouds/aliyun/products/elasticsearch/elasticsearch.md)。本页约束依据 [官方 Serverless App 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearchserverless-app)。

## 用途与资源依赖

- 必填 `AppName`（应用名称）、`Authentication`（认证配置，不可为空，schema 约束 Length Min 1）、`QuotaInfo`（配额配置，子字段以官方 schema 为准）。
- `Scenario` 指定应用场景，AllowedValues：`SEARCH`、`LOG_PRO`、`GENERAL`；`LogProConfiguration` 为日志 Pro 配置，启用条件与子字段用 `GetResourceType` 确认后再写。
- 网络用列表属性 `Network`（公网）与 `PrivateNetwork`（私网）配置，列表项结构与 VPC/VSwitch 的具体依赖路径以官方 schema 为准，不要套用集群实例的 `VSwitchId` 写法。
- `AppVersion` 的 AllowedValues 为 `7.10`、`8.17`（schema）；公开属性表曾只列 `7.10`，使用 `8.17` 前确认目标环境支持。未指定时的默认值以官方 schema 为准。
- `Description` 为应用描述。

## 认证与传参

`Authentication`、`QuotaInfo` 为 map，可由 `Type: Json` 参数经 `Ref` 整体传入；`AppName` 由 `Type: String` 参数传入。初始用户密码路径为 `Authentication.BasicAuth[].Password`：`BasicAuth` 为必填列表，每项 `Password` 必填，通过没有默认值且 `NoEcho: true` 的参数传入。官方子字段表标注 `BasicAuth[].Password` 不允许更新，故初始密码应在创建时妥善规划，不能指望经栈更新直接修改该属性轮换密码。

## 返回值

`Fn::GetAtt` 合法返回值：`InstanceId`、`PrivateESDomain`、`PrivateKibanaDomain`、`PublicESDomain`、`PublicKibanaDomain`、`Username`。

- 与 `ALIYUN::ElasticSearch::Instance` 的差异：本资源没有 `Port`、`Domain`、`Status`、`Arn` 等返回值；实例 ID 同样用 `InstanceId` 获取，输出写法 `{"Fn::GetAtt": ["<AppLogicalId>", "InstanceId"]}`，`<AppLogicalId>` 为已声明的资源逻辑 ID。资源带 `Condition` 时，引用它的输出应设置相同条件。
- 公网/私网域名返回值与 `Network`/`PrivateNetwork` 配置的对应条件以官方文档为准，不要据此宣称未确认的访问能力。

## 易错边界

- 属性集与集群实例不通用：不要把 `Password`、`Version`、`VSwitchId`、`DataNode` 写入本资源，也不要把 `AppName`、`Scenario`、`QuotaInfo` 写入集群实例。
- `Authentication`、`QuotaInfo`、`Network`、`PrivateNetwork`、`LogProConfiguration` 的完整属性路径用 ROS `GetResourceType`（`ResourceType` 传 `ALIYUN::ElasticSearchServerless::App`）或官方资源文档确认；无法确认时标注待核实，不臆造默认值或部署能力。
