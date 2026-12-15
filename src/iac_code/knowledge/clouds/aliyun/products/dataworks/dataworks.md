# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，面向数据仓库、数据湖、湖仓一体与 Data+AI 场景，提供数据集成、大数据与 AI 一体化开发、数据分析以及主动式数据资产治理。官方介绍称其适配 MaxCompute、E-MapReduce、Hologres、Flink、AnalyticDB、StarRocks、PAI 等数十种大数据和 AI 计算服务；以上为常见示例，完整能力见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)与[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)。平台能力与引擎边界见[DataWorks 平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)，其他阿里云产品见[阿里云产品索引](knowledge://clouds/aliyun/products/index.md)。

## 核心选型

下列类型与专题的对应关系已覆盖本目录整理的 DataWorks ROS 资源，按任务直接打开对应专题即可，不必再对 `knowledge://` 全库检索同一类型名来确认归属。

- 创建或管理工作空间时使用 `ALIYUN::DataWorks::Project`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)）；命名、工作空间模式、权限、资源组与标签判断见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。
- 为 DataWorks 网络资源配置目的路由时使用 `ALIYUN::DataWorks::Route`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)）；它只服务于 DataWorks 网络资源，不是通用 VPC 路由表资源，普通 VPC 路由表或路由条目需求改用对应网络产品的 ROS 类型。新建路由、补齐未解析的草稿字段（资源类型、参数类型、误绑的引用、条件不一致），或首次创建即失败（必填缺失、参数类型不符、绑定或输出取值错误）时，只看[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)：按其「补齐草稿与创建失败的核对顺序」逐项核对，必填属性、参数类型、网络来源、输出语义与条件一致性都在该页闭环。
- 已创建的路由在栈更新时变更失败，或计划创建后补写、改绑网络与资源组归属时，只看[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)：先确认资源选择这一前置条件，再定位本次改动字段并按允许更新标记分流（归属类字段不可更新，目的 CIDR 可更新），不要先调试模板语法或权限。该专题每步自带结论并给出可选的补充小节路径，按序直达适用分支即可；创建类问题与更新类问题各自一页即可，不必两页都读。
- 已核对的 Project 与 Route schema 未显示直接属性关联：不要为 Route 虚构 `ProjectId`，也不要把 Project 的 `Id` 或 `ProjectId` 输出当作 `NetworkId`。同一模板声明两者时，各自满足必填属性即可；只有存在真实顺序需求且资源引用不足以表达时才考虑显式依赖。
- 使用本目录未整理的 DataWorks ROS 类型时，先查询对应官方资源定义；字段约束以资源定义为准，不要按 API/SDK 参数名推断 ROS 层级。

## 操作判断

- 同栈创建适用于希望由当前栈统一管理生命周期的资源；复用已有资源时，把外部已确认的 ID 作为参数传入，不在本栈重建。仅当需要本目录未覆盖的通用参数规则时才打开[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；调用方限定字段清单时，该规范的装饰类建议不适用，不必打开对照。
- 调用方明确给定资源逻辑 ID、参数名、引用表达式或限定字段清单时，以其为外部契约逐项照写；本目录示例与共享 ROS 规范的通用建议（如为输出补充描述类字段）让位于该约束，未被要求的字段不添加。
- 输出标识前先确认当前 schema 与下游 ID 语义；按条件创建或跳过资源时，条件与读取该资源属性的输出保持一致。具体差异与写法见工作空间与路由专题；仅当需要条件的通用语法时才打开[ROS 原生模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 查询与重试顺序：本目录专题的属性名（含大小写）、必填标记、参数类型、更新能力与返回值清单已逐字对照官方资源定义核实，是写入模板的最终依据，直接采用。不要为『保险起见』再用 API 文档工具、文档搜索或抓取官方页面复核同一拼写、必填或类型，这类重复查询只增加耗时、不改变结论；DataWorks OpenAPI 文档不能替代 ROS schema 核对字段，API 文档工具可能因缺少可用 API 版本直接报错，文档搜索也可能因网络受限失败。标准最小创建与草稿补齐在创建专题内闭环，不必为骨架或通用装饰建议打开共享 ROS 规范。仅当任务涉及本目录未覆盖的字段、版本差异或来源冲突时，才补查一次对应官方资源定义；查询失败时不重试同一查询、不换关键词反复搜索，按已核实结论继续。
- 官方摘录只给出部分取值或枚举时，将其视为常见示例，不当作完整白名单；未覆盖字段、版本差异或来源冲突，查询当前官方资源 schema。
