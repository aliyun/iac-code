# DataHub 项目适用场景与上下游链路适配

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。本页只回答“DataHub 是否适配这条流式链路”；链路确认适配后的新建、复用或仅建项目容器等结构性选择与必填字段、依赖写法见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)，记录形态对下游消费方式的影响见[选择 DataHub Topic 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。本页上下游事实依据[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)，资源边界依据 [Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)与 [Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)；资料未覆盖的能力按待核实标注，不推断。

## 何时采用

- 计划新建 `ALIYUN::DATAHUB::Project` 承接一条流式数据链路（如用 Flume/Logstash/Fluentd 采集日志写入 DataHub，供实时计算 Flink 消费，或分发到 MaxCompute/OSS 落仓归档），需要先在产品层面判断 DataHub 是否适配该链路，再进入项目与主题的结构性选型。
- Project 是组织一组主题的顶层容器，可独立创建、不依赖 Topic，本身不配置上下游对接；判断“项目是否适用”实质是核对其下规划的各条主题链路的上游写入方式与下游消费/分发方式。“能建项目”不等于“链路可行”，上下游适配须按本页逐段核对。
- 链路适配已明确、只剩结构性选择时直接读创建与复用专题；支持地域、命名等硬约束见[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)与创建与复用专题，主题建成后的扩容与属性变更见[DataHub 主题配置变更与扩容排查](knowledge://clouds/aliyun/products/datahub/topic-config-change.md)，本页不重复。

## 官方明确的上下游事实

以下均出自[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)，是产品能力描述，不是 ROS 属性校验约束；使用前以当前官方页面为准。带“等”字的列表均为常见示例、非穷尽列举，既不是完整支持清单，也不是不支持清单：

- **采集来源**：对移动设备、应用软件、网站服务及传感器等多种来源产生的大量流式数据进行持续采集、存储和处理。
- **上游接入方式**：提供包括 Fluentd、Logstash、Flume 等常用客户端插件；提供 C++、Java、Python、Go 等语言的 SDK；通过统一 REST API 对外提供能力，支持按 Restful API 规范自定义实现访问接口写入。
- **实时计算对接（两个方向都是官方明确能力）**：与 StreamCompute（实时计算 Flink）无缝结合，DataHub 可作为其**数据源**（DataHub 中的流式数据供 Flink 消费，流向 DataHub→Flink）和**输出源**（Flink 计算结果写回 DataHub，流向 Flink→DataHub）。核对时按链路实际流向认定方向，不要把“输出源”读成 DataHub 向 Flink 推送；“采集写入 DataHub → Flink 计算 → 结果写回 DataHub → 再订阅或分发”同样是官方明确的链路形态。概述另说明 DataHub 与 MaxCompute、StreamCompute 等云产品或计算引擎无缝连接，支持使用 SQL 进行流数据分析。具体对接方式参见概述指向的实时计算文档。
- **自定义应用消费**：写入 DataHub 的流式数据可由自定义流处理应用程序订阅消费，生成实时图表、报警信息、统计数据等结果。
- **分发目标**：服务提供把流式数据分发到各种云产品的功能，目前支持分发到 MaxCompute（原 ODPS）、OSS 等。
- **记录形态影响下游解析**：结构化与非结构化数据分别对应 `TUPLE`/`BLOB` 记录类型，下游解析与消费方式随之变化；取值与 `RecordSchema` 配套见记录类型专题。

## 链路适配判断：两条路径

对链路的每一段上游与下游分别核对：

1. **官方明确适配**：上游属于官方列出的采集来源，或经官方列出的客户端插件（Fluentd/Logstash/Flume）、SDK、REST API 自定义接入写入；下游为实时计算 Flink 消费（DataHub 作数据源）、Flink 计算结果写回 DataHub（DataHub 作输出源）、自定义应用订阅消费，或属于官方明确列出的分发目标（MaxCompute、OSS）。两端都命中即可选用 DataHub 承接，判定时把上游、下游逐项落到具体官方出处。“产品支持”只说明能力存在，具体对接版本、地域、权限与配置步骤仍按对应官方对接文档确认；链路适配也不放宽两类资源的必填属性、命名与“不允许更新”约束。再按创建与复用专题确定新建/复用结构，按记录类型专题确定 `TUPLE`/`BLOB` 对下游消费方式的影响。
2. **未列出，先核实再选型**：任一端不在官方列出范围内（如其他采集工具、消息队列、数据库、数仓或第三方服务）时，既不因列表带“等”而臆断支持，也不因未列出而直接否定，结论记为“未列出，需核实”。核实起点按缺口所在端选择：下游分发目标未列出，先查[DataHub 产品文档](https://help.aliyun.com/zh/datahub/)下的分发（Connector）与实时计算对接章节；上游采集/写入方式或对端计算引擎的对接未列出，先查该工具或引擎侧的官方对接文档，再回查 DataHub 侧对接说明确认双向前提。两个方向都要确认目标是否在现行支持范围、前提条件与配置方式。文档检索入口、瞬时失败重试与离线退回口径沿用创建与复用专题，不为同一事实换工具重复抓取。核实前不把该分发目标或消费方式写成可行方案；核实到官方现行支持并确认前提后，该段转记为已确认适配（附核实出处）再纳入选型；确实无法核实（如离线环境）时如实标注待核实，把该段链路留作开放项。

**地域与前提核对**：项目只能在官方 Project 资源定义列出的支持地域创建（当前列表见[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)）；链路两端产品与 DataHub 的地域搭配前提（是否要求同地域、跨地域如何对接）未被现有资料覆盖，记为**待核实**，选型前查 DataHub 与对端产品的官方对接文档，不默认跨地域可行，也不默认必须同地域。

消费方式会反向约束主题配置：例如 kafka 方式消费要求主题开启 Shard 水平扩展，前提与待核实项见主题变更排查专题；选型时先确认消费方式，再定记录形态与容量。

漏判后果：跳过逐段核对会把未核实的分发目标或消费方式当作可行方案，项目建成并接入数据后才发现链路不通，被迫重新选型或迁移链路，成本远高于选型期核实；对承载数据的既有项目与主题的变更保护见项目迁移专题。

## 模板层能力边界（待核实）

- 现有资料已核实的两类创建型资源 `ALIYUN::DATAHUB::Project` 与 `ALIYUN::DATAHUB::Topic` 的属性中都没有分发/Connector 配置项（属性细节见创建与复用、记录类型专题）；用这两类资源建栈只完成项目容器与主题的创建，不等于建成完整分发链路，写入、订阅与分发对接不会随项目创建自动完成。
- DataHub 的分发/Connector 能否经其他 ROS 资源类型或模板手段配置，未被现有资料覆盖（**待核实**）；不得由“产品支持分发到某目标”推断“模板可编排分发”，也不得反向断言模板一定不支持，更不在 Project/Topic 属性里臆造分发字段。需要时查官方 ROS 资源目录中 DataHub 相关类型，或按创建与复用专题的 `GetResourceType` 查询入口核实，并查 DataHub 分发/Connector 官方操作文档；确认前，分发链路的建立按模板外渠道另行规划并标注未核实。
- 服务侧 Connector 分发任务与 Shard 生命周期联动：Merge/Split 后任务自动挂起、Shard 回收后任务删除，扩缩容可能中断下游分发；前提与排查见主题变更排查专题，规划分发链路时须计入。
- Flink 对接的具体配置方式、版本要求与完整分发目标列表未在现有摘录中展开，落地前查官方实时计算对接文档与 DataHub 分发文档，不在本页推断。吞吐、可用性等能力数值只用于评估量级是否匹配，不能写成 `ShardCount`、`Lifecycle` 的校验上限。

## 易错边界

- 把“分发支持 MaxCompute、OSS 等”当作完整枚举而否定其他目标，或反向把未列出目标默认当作已支持，把未核实的分发目标或消费方式写进可行选型与模板，部署后才发现对接不存在或前提不满足。
- 只凭“DataHub 是流式处理平台”下选型结论，不按官方列表逐段核对上下游；或只核对上游写入可行、忽略下游消费/分发适配（或相反），链路只有一半成立。
- 把“DataHub 可作 Flink 输出源”误读成 DataHub 向 Flink 输出，漏掉计算结果写回方向；或未核对项目支持地域与两端地域搭配前提，就把链路判为可行。
- 把服务侧分发能力当作 ROS 模板部署能力，假设建栈即完成分发/连接器配置，把待核实的部署能力写进方案。
- 把“项目创建成功”当作链路已打通，忽略主题侧写入、订阅与分发的另行配置与核实。
- 用链路适配判断替代结构性选型与字段校验：项目来源、支持地域、命名约束、`RecordSchema` 配套等仍按对应专题核对。

## 选型结论的记录方式

按上游、下游逐项给出“官方明确适配（附出处）”或“未列出需核实（附核实入口与开放项）”，核实通过后改记为已确认适配并附核实出处，并单列模板层待核实项；避免只写“适合实时分析”这类没有链路依据的结论。
