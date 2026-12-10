# 表格存储（Tablestore / OTS）

表格存储（Tablestore）是面向海量结构化数据的 Serverless 表存储服务，支持宽表（WideColumn）、AI（Agent Memory）、时序（TimeSeries）、消息（Timeline）数据模型，提供多元索引、向量检索与 SQL 查询能力，适合 AI 数据、元数据、账单、IM 消息与时空数据等场景（[什么是表格存储](https://help.aliyun.com/zh/tablestore/product-overview/what-is-tablestore)）。实例（Instance）是使用和管理表格存储的实体，每个实例相当于一个数据库；访问控制与资源计量都在实例级完成，表归属于实例（[基本概念](https://help.aliyun.com/zh/tablestore/table-store-service/product-overview/basic-concepts)）。

## 资源覆盖与专题

本页覆盖两个 ROS 资源类型，二者通过实例名（`InstanceName`）关联：

- `ALIYUN::OTS::Instance`：创建表格存储实例。命名、规格、网络、标签约束与复用决策见[创建与复用表格存储实例](knowledge://clouds/aliyun/products/ots/instance-setup.md)。
- `DATASOURCE::OTS::Tables`：只读数据源，查询指定实例下已创建表的表名与详情，不创建或修改实例和表。实例名来源、刷新策略与输出选择见[查询实例下的表列表](knowledge://clouds/aliyun/products/ots/table-query.md)。

以上不是 OTS 资源全集：新版实例由 [ALIYUN::OTS::InstanceV2](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instancev2) 管理，绑定专有网络由 [ALIYUN::OTS::VpcBinder](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-vpcbinder) 承担，数据表管理等其他资源需另查官方 ROS 资源目录。ROS 通用语法、函数、条件部署（`Conditions` / `Fn::Equals`）与模板组织方式见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；产品归属不明或需查其他产品页时使用[产品导航](knowledge://clouds/aliyun/products/index.md)。

## 核心选型

- **复用已有实例还是同栈新建**：只查询已有实例的表时不声明实例资源，实例名由调用方参数传入；确需新实例时才声明 `ALIYUN::OTS::Instance`。判断依据与配额限制见实例专题。
- **实例规格是创建期一次性决策**：`ClusterType` 在 `SSD`（高性能型，服务默认）与 `HYBRID`（容量型）之间选择，创建后不允许更新。在线延时敏感业务选高性能，离线低成本存储选容量；场景差异与不可逆边界见实例专题。
- **网络暴露按需收紧**：`Network` 默认 `NORMAL`（对请求来源不做限制），可收紧为 `VPC`/`VPC_CONSOLE`；绑定 VPC 由独立资源 `ALIYUN::OTS::VpcBinder` 完成，不是实例的属性。取值语义与绑定依赖见实例专题。
- **表列表是只读查询**：新建实例没有任何数据表，先建表再查询。用法与刷新决策见表查询专题。

## 关键约束

- `InstanceName` 是实例必填标识且创建后不允许更新，须在创建前定稿；命名模式与常见非法值见实例专题。
- `Ref` 对 `ALIYUN::OTS::Instance` 的返回值未在官方资料中核实，不得假设返回实例名；需要实例名时使用已核实的 `Fn::GetAtt` 输出属性 `InstanceName`，同栈引用会形成 ROS 隐式依赖。
- 枚举值区分大小写、须逐字使用：`SSD`/`HYBRID`、`NORMAL`/`VPC`/`VPC_CONSOLE`、`Always`/`Never` 分属不同字段，不得混用。
- 离线 JSON 解析与语法校验不验证云端资源存在性、权限或运行时健康；查询与端点结果以云端实际状态为准。

## 未覆盖字段的查询入口

本页与专题未覆盖的字段、嵌套结构或版本差异，先查对应官方资源文档，或在环境提供云 API 工具时用 ROS `GetResourceType` 查询目标资源 schema；不得凭 API/SDK 参数名推断 ROS 属性名或层级。仍无法确认时如实标注未核实，不虚构属性或取值。
