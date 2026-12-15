# 创建前容量配置归位与定稿（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页承接[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)的创建期容量决策：查询与数据节点字段如何按官方定义归位、取值依据如何逐项确认、满足哪些条件才提交创建；参数类型与绑定回读见新建页，建成后调整见[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。复用或盘点已有实例不适用本页，接入前核对见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)。

## 何时采用

首次新建 `ALIYUN::SearchEngine::Instance`、需要同时填写查询与数据节点参数时走本页。[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)把 `QrsNum`、`QrsSpec`、`SearcherNum`、`SearcherSpec`、`SearcherDocSize` 全部标为必填且不允许更新：取值在创建后不能原地调整，未逐项确认前不要提交创建，也不要用「先创建再调整」规避确认。

## 第一步：按官方定义归位字段

官方正文区分查询侧与数据侧两组字段：

- 查询侧（查询节点）：`QrsNum`（查询节点数）、`QrsSpec`（查询节点规格）。
- 数据侧（数据节点）：`SearcherNum`（数据节点数量）、`SearcherSpec`（数据节点规格）、`SearcherDocSize`（数据节点存储空间；已核实 schema 摘要为单个数据节点的存储容量）。

两组职责不同（[召回引擎版架构说明](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）：Qrs 是计算型节点，负责解析、转发查询请求并合并结果，不加载用户数据；Searcher 加载索引并执行检索、过滤、统计、排序，索引可分片。据此判断容量诉求归属：查询并发、延迟与查询计算压力归查询侧；数据量、分片与存储归数据侧。不要把字段互相套用：`QrsNum` 不能复制成 `SearcherNum`，存储需求只归 `SearcherDocSize`（官方未给查询节点存储字段），也不能把总存储需求直接当作节点数量；调用方只给一份「节点数」或「规格」时，先区分查询负载与数据负载，再分别落到对应字段。

## 第二步：逐项确认业务负载与取值来源

先按业务负载确定每字段的取值依据，再核实取值本身：

- 查询侧依据：查询并发、延迟目标，以及查询解析与结果合并的计算量，决定 `QrsNum` 与 `QrsSpec`；查询处理能力达到瓶颈时扩充查询节点数量或规格。
- 数据侧依据：索引/文档规模、分片数与单节点存储需求，决定 `SearcherNum`、`SearcherSpec` 与 `SearcherDocSize`；整体吞吐（QPS）不足时按备份组扩展数据节点——一个备份是承载全部分片的整组 Searcher 节点，而不是只加单个节点。
- 取值核实与查证重试：先按字段名查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)；页面不可达、摘录截断或返回「约束：无」时，用 ROS `GetResourceType` 按 `ALIYUN::SearchEngine::Instance` 精确复核，仍不完整再查 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/)。`QrsSpec`/`SearcherSpec` 的规格枚举、`SearcherDocSize` 的单位与取值范围未在已核实资料中给出，不要虚构规格名，也不要凭其他产品经验补单位或换算；一次失败、截断或缺失不证明全库缺失，重试后仍缺项就标记「未核实」并暂停提交创建。
- 数量与容量取值核实：`QrsNum`、`SearcherNum` 已核实 schema 最小值为 1；`SearcherDocSize` 同为 integer，但已核实资料未给单位、取值范围或最小值，未核实前不要自行按 GB、文档数等赋义。三个数值字段的参数类型映射与绑定回读规则见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 已核实官方资料未给出数值范围、规格枚举，也未给出向量维度、索引大小、文档数到 `SearcherDocSize` 的容量换算；不得编造容量推荐或换算公式（如「推荐节点数」「每单位数据配多少存储」），常见示例值也不能写成校验白名单。

## 第三步：创建前定稿条件

提交创建前逐项核对，全部满足才提交：

1. 字段归位无误：查询侧输入只落在 `QrsNum`/`QrsSpec`，数据侧输入只落在 `SearcherNum`/`SearcherSpec`/`SearcherDocSize`，没有复制值或占位值。
2. 取值可追溯：每个数值能追溯到调用方明确输入、业务负载评估、历史实例经验，或经官方核实的规格/容量信息；不能追溯的先核实再提交。
3. 绑定回读通过：逐项核对资源属性键与 `Ref` 目标一一对应；`Qrs`/`Searcher` 字段名同形易交叉错绑，不要按出现顺序信任绑定。
4. 已接受不可更新后果：这些字段创建后不允许原地调整，后续变化可能需要新建实例、迁移数据并切换 `Endpoint`/`InstanceId` 引用，见[配置迁移](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。
5. 网络与账号口令也满足[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)的创建前提。

## 易错边界

- 把查询节点数直接复制为数据节点数：两类节点职责与容量依据不同，数量应分别按查询负载与数据负载确定。
- 把存储需求误归到查询侧：查询侧只有数量与规格字段，没有存储属性。
- 用扩充查询节点解决数据分片或存储不足：查询处理瓶颈与数据吞吐、存储瓶颈不是同一类问题。
- 规格枚举、容量单位未核实就提交：创建后发现取值不合适只能迁移，不能原地修改。
- 把数据源当容量校验器，或用创建字段做查询过滤；`DATASOURCE::SearchEngine::Instances` 只用于只读查询，过滤与返回字段见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
- 官方未给出数值范围、规格枚举或容量换算时，把自行估算写成已验证约束或推荐值。
- 查证失败或摘录截断后，把「没查到」当「无约束」，或用一次创建成功代替字段核实。
