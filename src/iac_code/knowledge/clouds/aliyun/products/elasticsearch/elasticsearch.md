# 阿里云 Elasticsearch

阿里云 Elasticsearch（检索分析服务 Elasticsearch 版）是基于开源 Elasticsearch 构建的全托管检索分析服务，100% 兼容开源功能，提供 Elasticsearch、Kibana、Logstash、Beats 等 Elastic Stack 组件，并集成 X-Pack 商业插件（安全、SQL、机器学习、告警、监控），常用于实时日志分析、信息检索与多维查询统计；产品同时提供迁移、容灾、备份与监控等配套方案（[什么是阿里云 Elasticsearch](https://help.aliyun.com/zh/es/product-overview/what-is-alibaba-cloud-elasticsearch)）。用 ROS 编排时有两种资源形态：自管节点规格的集群实例，以及按配额与场景交付的 Serverless 应用。

## 核心选型

- **`ALIYUN::ElasticSearch::Instance`（集群实例）**：需要自选内核版本、数据节点/专有主节点/Kibana 节点规格，并把集群部署到指定专有网络时选用。必填 `DataNode`、`Password`、`VSwitchId`、`Version`；`VSwitchId` 指向已存在的交换机（隶属 VPC），可由参数传入或 `Ref` 同栈声明的 `ALIYUN::ECS::VSwitch`，实例创建依赖该交换机及其所属 VPC 先就绪。计费方式、内核版本与网络位置在创建时确定。规格、计费、网络与访问配置见 [集群规格、网络与访问配置](knowledge://clouds/aliyun/products/elasticsearch/instance-spec-and-network.md)。
- **`ALIYUN::ElasticSearchServerless::App`（Serverless 应用）**：不自管节点、按应用配额与场景（检索、日志、通用）交付检索能力时选用。必填 `AppName`、`Authentication`（认证，不可为空）、`QuotaInfo`（配额）；版本用 `AppVersion`，场景用 `Scenario`，网络用 `Network`/`PrivateNetwork` 列表，不套用集群实例的 `VSwitchId` 写法。见 [Serverless 应用配置](knowledge://clouds/aliyun/products/elasticsearch/serverless-app.md)。
- 两者属性集与 `Fn::GetAtt` 返回值集合不同，不能互相套用：Instance 的 `Password`、`Version`、`VSwitchId`、`DataNode` 不属于 App；App 的 `AppName`、`Scenario`、`QuotaInfo` 不属于 Instance。

## 存量集群的变更与释放判断

对已承载业务数据的实例改配置或删栈，先按[官方 Instance 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance)的「允许更新」标注分类，再决定动作：

- 标「是」的属性可经栈更新原地调整，但节点规格升降配仍会触发蓝绿变更（节点 IP 变化、数据迁移），须低峰执行并验证业务读写；父属性标「是」不代表全部子字段可更新。
- 标「否」的属性（内核版本、交换机、计费方式与时长、释放类型、Kibana 公网开关等）不能原地生效，改动必须按实例重建与数据丢失风险评估，先落实备份或数据迁移，并用 ROS 更改集预览本次更新是否替换实例，不能当普通参数改动提交；换内核版本另有产品侧升级路径，并非只有重建一条路。
- 保护存量数据要同时定两层：`DeletionPolicy` 决定删栈或移出资源时是否释放实例，`DeleteType` 决定实例释放后数据何时清除、有无恢复窗口；`DeleteType` 不允许更新，保护取值须在创建时确定，两层都不等于备份。

逐项更新标注（含子字段差异）、`protective`/`immediate` 的数据清除时点与恢复窗口对照、更改集与移出栈的操作步骤、变更前后核对清单，以及复用已有实例与同栈新建实例的取舍，见 [集群配置迁移与数据保护](knowledge://clouds/aliyun/products/elasticsearch/instance-change-and-data-protection.md)。

## 属性细节的查证入口

先使用本页与专题已核对的必填项、约束、更新标注与返回值；仅当字段未覆盖、约束未展开或取值存疑时，再按官方资源文档属性表 → ROS `GetResourceType`（`ResourceType` 传目标资源类型）返回的 schema → 产品操作文档的顺序查证，仍无法确认时如实标注待核实，不臆造默认值，也不要按 API/SDK 参数名推断 ROS 层级。本文所列版本、规格与场景取值为常见示例，不是完整枚举；嵌套 map/list（`DataNode`、`MasterNode`、`KibanaNode`、`YMLConfig`、`Authentication`、`QuotaInfo`、`Network`、`PrivateNetwork`、`LogProConfiguration`）的子字段以官方资源 schema 为准。官方资源文档：[Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance)、[Serverless App](https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearchserverless-app)；ROS 模板通用结构见 [ROS 官方文档](https://help.aliyun.com/zh/ros/)。
