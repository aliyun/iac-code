# Lindorm 多模能力与引擎选型

本专题用于判断何时采用 Lindorm、各引擎如何映射到 ROS 属性，以及兼容接口的使用边界。产品能力以 [Lindorm 产品指南](https://help.aliyun.com/zh/lindorm/) 为准，实例字段以 [`ALIYUN::Lindorm::Instance` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance#concept-022e1f1) 为准。

## 何时评估 Lindorm

- 宽表、时序、搜索、流、文件、文本、对象、空间等多类数据需要放在同一实例中统一访问或融合处理时，优先评估 Lindorm，而不是为每类数据分别拼装多个独立数据库。
- 业务希望沿用 SQL、HBase/S3、TSDB、HDFS、Solr、Kafka 等标准接口或三方生态工具时，先在产品指南核对具体引擎支持的接口版本与兼容边界。
- 只有单一引擎诉求且没有融合处理需求时，不因“多模”自动选择 Lindorm；仍应对比对应引擎的规格、接口、成本与限制，再决定创建或复用实例。
- 日志、监控、账单、广告、社交、出行、风控等场景适合把多模访问和统一处理作为选型切入点，但最终结论仍取决于数据形态、查询模式和容量要求。

## 引擎规模与 ROS 属性

`ALIYUN::Lindorm::Instance` 通过“节点数量 + 节点规格”控制各引擎规模。创建实例时按业务启用的引擎组合填写，不要为了“补全配置”而写入未启用的引擎或服务默认值：

- 宽表引擎（LindormTable）：`LindormNum`、`LindormSpec`。`LindormNum` 的 schema 范围为 0–400；官方描述另称单可用区实例为 0–90，多可用区或不同部署模式的分档以官方资源文档为准。
- 时序引擎（LindormTSDB）：`TsdbNum`、`TsdbSpec`。`TsdbNum` 的 schema 范围为 0–32，有效取值还受计费方式影响。
- 搜索引擎（LindormSearch）：`SolrNum`、`SolrSpec`。`SolrNum` 的 schema 范围为 0–60。
- 流引擎（LindormStream）：`StreamNum`、`StreamSpec`。`StreamNum` 的 schema 范围为 0–90。
- 文件引擎（LindormDFS）：`FilestoreNum`、`FilestoreSpec`。`FilestoreNum` 的 schema 范围为 0–60，有效取值还受计费方式影响。

规格属性的常见示例包括 `lindorm.g.xlarge`，文件引擎的常见示例包括 `lindorm.c.xlarge`。它们不是完整枚举或校验白名单；完整规格、CPU/内存、地域可用性与购买限制须查询实例资源文档和产品指南。

## 兼容接口与筛选

- 兼容 SQL、HBase/S3、TSDB、HDFS、Solr、Kafka 等接口可以降低接入成本，但兼容不等于与原生态数据库完全等同；迁移前核对语法、协议版本、一致性模型、功能限制与性能差异。
- 需要按已支持的引擎筛选既有实例时，使用 `DATASOURCE::Lindorm::Instances` 的 `SupportEngine`，过滤决策见 [查询 Lindorm 实例：过滤条件与依赖](knowledge://clouds/aliyun/products/lindorm/query-lindorm-instances.md)。
- 需要新建实例并选择网络、存储、本地盘条件或计费时，见 [创建 Lindorm 实例：存储、引擎与计费](knowledge://clouds/aliyun/products/lindorm/create-lindorm-instance.md)。

## 易错边界

- schema 范围包含 0 不代表所有形态都允许 0 个节点，也不代表 0 一定表示关闭该引擎；是否允许 0、最小节点数与部署含义以官方资源文档为准。
- `TsdbNum`、`FilestoreNum` 的有效分档随计费方式变化；ROS 计费属性名是 `InstanceChargeType`，官方描述中的 `PayType` 措辞不能当作 ROS 属性名。
- 节点数量范围与规格示例不等于地域库存；开通前仍需确认目标地域、可用区与购买方式的可用性。
- 兼容接口清单来自产品能力说明，具体接口版本和支持范围随引擎演进，采用前以产品指南为准。

## 官方资料

- [Lindorm 产品指南](https://help.aliyun.com/zh/lindorm/)
- [`ALIYUN::Lindorm::Instance` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance#concept-022e1f1)
- [`DATASOURCE::Lindorm::Instances` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/alibaba-cloud-data-source-resource-lindorm-instances)
