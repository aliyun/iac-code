# 创建前容量配置归位与定稿（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页只在需要自行决定查询/数据节点数值时读：字段如何归位、取值依据如何确认、满足什么条件才提交创建。调用方已给定取值或要求外部输入时直接绑定即可，不必走本页；建成后调整见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。

## 何时采用

首次新建实例、需要自己填写容量字段时。容量字段应在创建期定稿；建成后调整见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。未逐项确认前不要提交创建，也不要用「先创建再调整」规避确认；创建失败涉及容量/规格取值被拒时按[实例创建失败分诊](knowledge://clouds/aliyun/products/searchengine/create-instance-failure-triage.md)归类处理。

## 第一步：按官方定义归位字段

- 查询侧（查询节点）：`QrsNum`（查询节点数）、`QrsSpec`（查询节点规格）。
- 数据侧（数据节点）：`SearcherNum`（数据节点数量）、`SearcherSpec`（数据节点规格）、`SearcherDocSize`（单个数据节点的存储空间）。

两组职责不同（[召回引擎版架构说明](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）：Qrs 是计算型节点，负责解析、转发查询请求并合并结果，不加载用户数据；Searcher 加载索引并执行检索、过滤、统计、排序，索引可分片。据此归位容量诉求：查询并发、延迟与查询计算压力归查询侧；数据量、分片与存储归数据侧。`QrsNum` 不能复制成 `SearcherNum`；存储需求只归 `SearcherDocSize`（官方未给查询节点存储字段），也不能把总存储需求直接当作节点数量。调用方只给一份「节点数」或「规格」时，先区分查询负载与数据负载，再分别落到对应字段。

## 第二步：确认业务负载与取值来源

- 查询侧依据查询并发、延迟目标以及解析与结果合并的计算量，决定 `QrsNum` 与 `QrsSpec`；查询处理能力达到瓶颈时扩充查询节点数量或规格。
- 数据侧依据索引/文档规模、分片数与单节点存储需求，决定 `SearcherNum`、`SearcherSpec` 与 `SearcherDocSize`；整体吞吐（QPS）不足时按备份组扩展数据节点——一个备份是承载全部分片的整组 Searcher 节点，而不是只加单个节点。
- 已核实约束：`QrsNum`、`SearcherNum` 的 schema 最小值为 1；`SearcherDocSize` 同为 integer，但单位、取值范围与最小值未核实，不要自行按 GB、文档数等赋义；`QrsSpec`/`SearcherSpec` 的规格枚举未核实，不要虚构规格名或凭其他产品经验补单位换算。
- 官方资料未给出向量维度、索引大小或文档数到 `SearcherDocSize` 的容量换算，不得编造容量推荐或换算公式（如「推荐节点数」「每单位数据配多少存储」），常见示例值也不能写成校验白名单。
- 查证顺序：先按字段名查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)；摘录截断或返回「约束：无」时，用 ROS `GetResourceType` 按 `ALIYUN::SearchEngine::Instance` 精确复核，仍不完整再查 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/)。仍缺项就标记「未核实」并暂停提交创建，细则见[资源资料核对与未核实项处理](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)。

## 第三步：提交前定稿

1. 归位无误：查询侧输入只落在 `QrsNum`/`QrsSpec`，数据侧输入只落在 `SearcherNum`/`SearcherSpec`/`SearcherDocSize`，没有复制值或占位值。
2. 取值可追溯：每个数值能追溯到调用方明确输入、业务负载评估、历史实例经验或经官方核实的规格/容量信息；不能追溯的先核实再提交。
3. 绑定回读通过：逐项核对资源属性键与 `Ref` 目标一一对应，`Qrs`/`Searcher` 同形字段不按出现顺序信任绑定。
4. 已接受创建期定稿后果：后续变更不预期原地生效，须走[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)；网络与账号口令也须满足创建前提。

## 易错边界

- 把查询节点数直接复制为数据节点数，或用扩充查询节点解决数据分片、存储不足：查询处理瓶颈与数据吞吐、存储瓶颈不是同一类问题。
- 把存储需求误归到查询侧：查询侧只有数量与规格字段，没有存储属性。
- 规格枚举、容量单位未核实就提交：取值不合适时创建后无法原地补救，只能迁移。
- 把数据源当容量校验器，或用创建字段做查询过滤；`DATASOURCE::SearchEngine::Instances` 只用于只读查询。
- 查证失败或摘录截断后，把「没查到」当「无约束」，或用一次创建成功代替字段核实。
