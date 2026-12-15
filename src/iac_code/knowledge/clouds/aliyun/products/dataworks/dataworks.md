# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，面向数据仓库、数据湖、湖仓一体与 Data+AI 场景，提供数据集成、大数据与 AI 一体化开发、数据分析以及主动式数据资产治理。官方介绍称其适配 MaxCompute、E-MapReduce、Hologres、Flink、AnalyticDB、StarRocks、PAI 等数十种大数据和 AI 计算服务；以上为常见示例，完整能力见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)与[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)。平台能力与引擎边界见[DataWorks 平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)，其他阿里云产品见[阿里云产品索引](knowledge://clouds/aliyun/products/index.md)。

## 核心选型

- `ALIYUN::DataWorks::Project`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)）用于创建工作空间，不是只读查询，也不等于接管既有空间。官方属性表中唯一标注必填的属性是 `ProjectIdentifier`（其他部署模式的条件必选项按当前资源定义核对，见创建专题）；除 `Tags` 外，官方属性表中的可写配置均不允许更新。字段约束、参数绑定与输出名见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)：目标空间确实不存在时（含未上线草稿改写为交付模板、旧模板已部署但本次新增空间）只是新建路径，读该页即可，无需迁移盘点。只有空间已存在（含既有空间迁入 ROS、已部署旧模板迁新模板）、归属不明或考虑接管与删除保护时，才读[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)：先比对不可更新配置与栈归属，外部管理默认仅引用；已属本栈且仅标签差异时先核对标签更新语义；除标签外配置不一致时不承诺原地改配，优先保留既有资源或经业务确认新建，产品侧可改项与回写边界见该专题；导入支持或保护能力未核实前不纳管。
- `ALIYUN::DataWorks::Route`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)）为 DataWorks 网络资源创建目的路由，不是通用 VPC 路由表资源。官方属性表标注必填 `DestinationCidr`（string）与 `NetworkId`（integer），依赖已确认的 DataWorks 网络资源 ID；`DwResourceGroupId` 可选。新建与首次创建失败见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)；已创建路由的更新失败或改绑归属见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。
- Project 与 Route 的已核对 schema 未显示直接属性关联：不要为 Route 虚构 `ProjectId`，也不要把 Project 输出当作 `NetworkId`。同栈声明两者时各自满足必填属性；只有真实顺序需求且资源引用不足时才考虑显式依赖。
- 本目录未覆盖的 DataWorks ROS 类型先查官方资源定义；字段约束以 ROS schema 为准，不按 DataWorks OpenAPI/SDK 参数名推断 ROS 层级。需要本目录未覆盖的通用参数规则时，见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 操作判断

- 生命周期：由当前栈统一管理时同栈创建；复用外部资源时传入已确认的 ID 或标识，不重复创建。既有 Project 的配置迁移、导入与保护边界见迁移专题。
- 输出标识：先确认下游 ID 语义，再按对应创建资源的已核对返回清单取属性。Project 工作空间 ID 用 `Id`，不照抄官方示例（`Id`/`ProjectId` 文档差异与查询顺序见创建专题）；Route 路由 ID 用 `RouteId`，与 `ResourceId`、`NetworkId` 语义不同，见路由专题。既有模板已指定且属性名在已核对返回清单内的引用表达式直接保留；未覆盖、冲突或版本差异再查目标 schema。
- 条件创建或跳过资源时，资源与读取其属性的输出使用同一条件；通用条件语法见[ROS 原生模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 来源核对：字段约束以官方资源定义与目标环境 `GetResourceType` schema 为准；摘录中的部分取值只作常见示例，不当完整白名单。已核对结论可直接用于编写与比对；仅未覆盖类型/字段、来源真实冲突、版本差异或导入/保护能力未核实时查对应官方资料。未覆盖项核实失败时不继续接管或改配，不把工具失败当作能力不支持。DataWorks 查询接口用于核对现值，不替代 ROS 可写属性与更新标记。
