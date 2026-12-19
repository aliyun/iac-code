# 拆分 DataHub 接入、计算与分发环节

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。本页回答“持续接入数据之后，实时结果和下游落地由谁完成、模板范围划到哪里”；字段约束见主入口“会改变设计的关键约束”，本页不重复字段定义。记录类型与存储配置见[选择 DataHub 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)，项目来源、依赖与输出引用写法见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)；加工结果要不要回写主题供下游订阅的判断见[为流计算结果规划 DataHub 订阅主题](knowledge://clouds/aliyun/products/datahub/plan-result-topic.md)。

## 何时采用

- 业务持续产生应用事件、网站日志、设备数据等流式数据，并要求实时统计、实时图表或告警。
- 要求把接入的数据分发到 MaxCompute、OSS 等下游存储，供后续分析或归档。
- 评审模板范围时，需要判断只创建 `ALIYUN::DATAHUB::Project`/`ALIYUN::DATAHUB::Topic` 是否已覆盖业务诉求，避免把创建主题误当端到端交付。

## 何时不适用

- 诉求是一次性批量导入、长期归档或离线查询：Topic 提供的是流式通道与按 `Lifecycle` 的留存，不是落地终点，归档与离线分析交给 MaxCompute、OSS 等下游存储（分发为产品级能力，见[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)）。`Lifecycle` 的单位与到期行为未被现有摘要覆盖（见记录类型专题），不要以调大生命周期替代归档设计。

## 主题承担什么、不承担什么

- Topic 是数据的发布（Publish）与订阅（Subscribe）单元，必须归属于某个项目；写入的数据按 `Lifecycle` 保留，吞吐可动态伸缩（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)给出的量级为单 Shard 每日 1.6 亿级写入、每主题最高 256000 Records/s）。创建 Project/Topic 提供的是接入通道：数据可写入、可被订阅、按生命周期存储，实际写入由生产端完成（见下节）。
- [Topic 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)的属性表覆盖名称（`TopicName`、`ProjectName`）、描述（`Comment`）、记录类型与结构（`RecordType`、`RecordSchema`）、初始分片（`ShardCount`）与生命周期（`Lifecycle`），未列接入源、计算任务、订阅消费端或分发目标；在 Topic 上补写属性不能配置采集写入、实时计算或分发。

## 数据由谁写入（接入环）

- 写入 Topic 的数据由生产端产生：[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)提供多语言 SDK（C++、Java、Python、Go 等）、REST API，以及 Fluentd、Logstash、Flume 等常用客户端插件；应用事件、网站日志等由这些生产端持续写入。
- Topic 属性表未列接入源或生产端配置：创建 Project/Topic 只是建好发布订阅通道，不等于已配置采集或写入；生产端的采集与写入逻辑在通道之外另行实现，不属于 Topic 属性，不要在 Topic 上臆造接入源字段。
- 评审“持续接入”诉求时把生产端写入与 Topic 通道分开：只含 Project/Topic 的模板覆盖通道与按生命周期存储，不覆盖生产端采集，也不覆盖下文的消费计算与分发。

## 实时结果由谁产生

- [产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)把实时图表、报警信息、统计数据等实时结果归于流计算引擎（如 StreamCompute/实时计算 Flink）或自定义应用程序对写入数据的处理；DataHub 可作为流计算引擎的数据源和输出源，并与 MaxCompute、StreamCompute 等云产品或计算引擎无缝连接、支持使用 SQL 进行流数据分析；SQL 作业仍属计算环，不在 Topic 属性内配置。
- 自定义应用通过多语言 SDK 或 REST API 与 DataHub 交互；消费逻辑、聚合计算与告警判定都在应用或计算作业侧实现，主题本身不产生这些结果。
- 结果去向不止实时图表/告警与下游存储：DataHub 作为流计算输出源，结果可写回另一个主题供下游持续订阅或二次处理，也可分发到 MaxCompute、OSS 等落地；何时为结果规划主题、由谁写入见[为流计算结果规划 DataHub 订阅主题](knowledge://clouds/aliyun/products/datahub/plan-result-topic.md)，本页不重复该判断。
- 记录类型决定消费端的解析方式，选择与 `RecordSchema` 配套条件见记录类型专题，本页不重复。

## 分发到下游存储

- 分发流式数据到 MaxCompute（原 ODPS）、OSS 等是 DataHub 的产品级能力；概述所列为“目前支持”的常见目标而非完整清单，实际支持范围、限制与前提以官方文档为准。
- 分发配置不在主题属性表内，消费/分发是否存在可表达的原生 ROS 类型也未被已核实资料覆盖：按下节核实路径确认配置入口、前提与是否有原生类型，不得由产品能力反推资源类型名或属性名，也不得假设 Topic 属性或未经核实的资源类型能承担分发。

## 消费与分发环节的核实路径

只查当前缺口，本页与主入口已给出并附官方链接的结论不重复联网核对：

1. 读[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)的“主要能力”“使用场景”（实时计算场景指向实时计算（流计算）文档），确认该环由谁承担。
2. 在[DataHub 产品文档](https://help.aliyun.com/zh/datahub/)定位该环的操作章节（分发/数据同步、与实时计算对接），确认配置入口在 DataHub 侧还是引擎侧，以及前提条件（项目与主题已存在、目标端表或 Bucket、所需权限）。
3. 章节入口不明确时用 `aliyun_doc_search` 按产品与目标关键词检索（如 DataHub 分发到 MaxCompute/OSS、DataHub 作为实时计算 Flink 的源表/结果表）；产品操作文档不套用 ROS 类目 ID，ROS 资源 schema 才用主入口给出的 ROS 类目。
4. 需要把该环写进原生模板时，再按主入口“查询入口与导航”用 `GetResourceType` 核实是否存在对应资源类型及其必填属性与可用输出；核实不到就把该环留在模板之外。检索或抓取的瞬时失败按主入口的重试与退回规则处理，不把网络失败写成产品结论，也不把计算/分发配置写进 Topic 属性。

该环可写入方案的判据是三点齐全：配置归属（DataHub 侧、引擎侧还是自定义应用）、前提与权限、模板化时是否存在已核实的原生资源类型；缺任一项就标注待核实并另行设计交付，不用主题资源冒充端到端交付。

## 按诉求拆分环节，再定模板范围

1. **只需持续流式发布订阅与存储**：先确认目标地域在 Topic 官方支持范围内（地域清单与核对方式见创建与复用专题），Project（复用或同栈创建的取舍见同一专题）加 Topic 即覆盖诉求；记录类型与存储配置见记录类型专题。交付说明写明本次覆盖到接入通道，生产端采集/写入另行实现。
2. **还要实时统计/告警/图表**：在接入环之外拆出消费计算环，由流计算引擎或自定义应用订阅 Topic 后产生结果，结果不在 Topic 属性中配置。按上文“消费与分发环节的核实路径”确认引擎侧源表/结果表等配置的归属与写法，再决定该环纳入本次模板还是另行设计交付。结果还需被持续订阅或进入下一级处理时，按[结果主题专题](knowledge://clouds/aliyun/products/datahub/plan-result-topic.md)把承接结果的主题一并纳入范围；只需归档分析时走第 3 步的分发环。
3. **还要分发到 MaxCompute、OSS 等**：拆出分发环，按“消费与分发环节的核实路径”核实分发配置入口与是否有原生 ROS 类型；已核实的环节写入模板，未核实的如实标注待确认（判据见上节）。
4. **交付说明按环写清**：本次模板创建/配置了哪些环，哪些环需另行设计与配置。消费与分发都以项目、主题已存在为前提，同栈创建的属性引用与顺序写法见创建与复用专题，跨资源输出引用只用主入口列出的可用输出。只含 Project/Topic 的模板不表示实时结果或下游落地已就绪。

## 易错边界

- 把“创建主题成功”当作“实时统计/告警已配置”或“数据已分发到 MaxCompute/OSS”：主题属性表没有这些环节的配置项，漏配消费或分发环节时，数据只在主题内按生命周期保留，业务拿不到实时结果或下游数据。
- 只规划接入主题、默认计算结果只能分发到 MaxCompute/OSS 落地，漏掉“结果回写主题供下游实时订阅”的通道设计（分流见上文第 2 步）。
- 把“创建主题成功”当作“数据已在持续写入”：Topic 只是发布订阅通道，生产端采集/写入需另行配置（见“数据由谁写入”），通道就绪不代表接入链路已运行。
- 在 Topic 属性里臆造下游目标、计算任务、告警规则等字段，或把产品级分发能力写成 Topic 的属性约束；官方属性表未列这些配置项，写入会导致校验失败或误导选型。
- 把概述列举的分发目标当作完整枚举或许诺全部可配，或据产品能力推断未核实的 ROS 类型与字段。
- 数据留存受 `Lifecycle` 约束：消费与分发时效要对照生命周期设计，单位与到期行为核实前不要假设可无限期回放（见记录类型专题）。
- 离线模板校验通过只说明模板结构与属性合规，不说明云端已配置消费、分发或运行时健康。
